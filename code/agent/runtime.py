"""Execution infrastructure: atomic writes, content-addressed cache, usage ledger, budgets, checkpoints, traces."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Optional

from .errors import BudgetExceeded, CacheIntegrityError


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_hex(s: str | bytes) -> str:
    return hashlib.sha256(s.encode("utf-8") if isinstance(s, str) else s).hexdigest()


def atomic_write(path: Path, text: str):
    """Write via temp file + fsync + rename so a crash can never leave a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(8):                            # Windows: a concurrent reader can briefly deny the rename
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if attempt == 7:
                    raise
                time.sleep(0.01 * (attempt + 1))
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class ContentCache:
    """key -> JSON record with an integrity checksum. A corrupt entry is quarantined and reported as a miss."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.corrupt = 0

    def _path(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.json"

    def get(self, key: str) -> Optional[dict]:
        p = self._path(key)
        if not p.is_file():
            return None
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
            if rec.get("key") != key or rec.get("checksum") != sha256_hex(canonical(rec["value"])):
                raise CacheIntegrityError("checksum mismatch", key=key)
            return rec
        except PermissionError:
            return None                                      # being replaced by a concurrent writer: treat as a miss, never as corruption
        except (ValueError, KeyError, CacheIntegrityError):
            self.corrupt += 1
            try:
                os.replace(p, p.with_suffix(".corrupt"))
            except OSError:
                pass
            return None

    def discard(self, key: str):
        try:
            self._path(key).unlink()
        except (FileNotFoundError, PermissionError):
            pass

    def put(self, key: str, value: dict, meta: dict):
        atomic_write(self._path(key), json.dumps({"key": key, "checksum": sha256_hex(canonical(value)), "value": value, "meta": meta},
                                                 ensure_ascii=False, indent=None))


class Ledger:
    """Append-only usage ledger: one line per provider attempt or cache hit. Never estimates tokens."""

    def __init__(self, path: Path, run_id: str):
        self.path, self.run_id = Path(path), run_id
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, entry: dict):
        entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": self.run_id, **entry}
        line = json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n"
        with self._lock, open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.write(line)
            f.flush()

    def reconcile(self, entry: dict):
        """Add a provider call that happened outside the client (e.g. an early diagnostic script). Only values that were actually observed
        may be supplied; an unobserved usage is passed as usage_reported=False and is then counted as UNKNOWN, never as zero."""
        self.record({"kind": "real_call", "reconciled": True, "is_retry": False, **entry})

    def read(self) -> list:
        if not self.path.is_file():
            return []
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def summary(self) -> dict:
        s: dict = {}
        for e in self.read():
            if e["kind"] not in ("real_call", "cache_hit"):          # rejections and provider cooldowns are events, not calls
                continue
            m = s.setdefault(e.get("model", "?"), {"real_calls": 0, "cache_hits": 0, "retries": 0, "failed_calls": 0,
                                                    "prompt_tokens": 0, "completion_tokens": 0, "calls_without_usage": 0, "reconciled_calls": 0})
            m["reconciled_calls"] += bool(e.get("reconciled"))
            if e["kind"] == "cache_hit":
                m["cache_hits"] += 1
                continue
            m["real_calls"] += 1
            m["retries"] += bool(e.get("is_retry"))
            m["failed_calls"] += not e.get("ok")
            if e.get("usage_reported"):
                m["prompt_tokens"] += e.get("prompt_tokens") or 0
                m["completion_tokens"] += e.get("completion_tokens") or 0
            else:
                m["calls_without_usage"] += 1
        return s


class BudgetTracker:
    def __init__(self, max_calls: int, max_tokens: int, max_seconds: float, max_calls_per_case: int):
        self.max_calls, self.max_tokens, self.max_seconds, self.per_case = max_calls, max_tokens, max_seconds, max_calls_per_case
        self.calls = 0
        self.tokens = 0
        self.case_calls: dict = {}
        self.t0 = time.monotonic()
        self._lock = threading.Lock()

    def before_call(self, case_id: Optional[str], reserve_tokens: int):
        with self._lock:
            if time.monotonic() - self.t0 > self.max_seconds:
                raise BudgetExceeded("elapsed-time budget exhausted", limit=self.max_seconds)
            if self.calls >= self.max_calls:
                raise BudgetExceeded("call budget exhausted", limit=self.max_calls)
            if self.tokens + reserve_tokens > self.max_tokens:
                raise BudgetExceeded("token budget would be exceeded", limit=self.max_tokens)
            if case_id is not None and self.case_calls.get(case_id, 0) >= self.per_case:
                raise BudgetExceeded("per-case call budget exhausted", case=case_id, limit=self.per_case)
            self.calls += 1
            if case_id is not None:
                self.case_calls[case_id] = self.case_calls.get(case_id, 0) + 1

    def after_call(self, total_tokens: Optional[int]):
        with self._lock:
            self.tokens += total_tokens or 0


class Tracer:
    """Live per-case event log (JSONL, appended as events happen; never reconstructed afterwards)."""

    def __init__(self, path: Path, case_id: str):
        self.path, self.case_id = Path(path), case_id
        self.seq = 0
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def event(self, type_: str, **data):
        with self._lock:
            self.seq += 1
            line = json.dumps({"seq": self.seq, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "case_id": self.case_id, "type": type_, **data},
                              ensure_ascii=False, separators=(",", ":"), default=str) + "\n"
            with open(self.path, "a", encoding="utf-8", newline="\n") as f:
                f.write(line)
                f.flush()

    def stage(self, name: str, status: str, **data):
        self.event("stage", name=name, status=status, **data)

    def tool(self, name: str, args: dict, source_ids: list, summary: dict):
        self.event("tool", name=name, args=args, source_ids=source_ids, summary=summary)


class NullTracer(Tracer):
    def __init__(self):
        self.seq = 0

    def event(self, type_, **data):
        pass


PURPOSES = ("dev", "pilot", "scored")


class RunStore:
    """runtime/<purpose>/<run_id>/{checkpoints,traces,usage.jsonl,outputs}. Purpose: 'dev' or 'scored' (never mixed)."""

    def __init__(self, runtime_dir: Path, run_id: str, purpose: str = "dev"):
        assert purpose in PURPOSES
        self.root = Path(runtime_dir) / "runs" / purpose / run_id
        self.run_id, self.purpose = run_id, purpose
        for d in ("checkpoints", "traces", "outputs"):
            (self.root / d).mkdir(parents=True, exist_ok=True)
        self.ledger = Ledger(self.root / "usage.jsonl", run_id)

    def tracer(self, case_id: str) -> Tracer:
        return Tracer(self.root / "traces" / f"{case_id}.jsonl", case_id)

    def checkpoint_path(self, case_id: str) -> Path:
        return self.root / "checkpoints" / f"{case_id}.json"

    def save_checkpoint(self, case_id: str, config_hash: str, status: str, payload: dict, reason: str = ""):
        """A revision never erases history: the previous checkpoint is kept under checkpoints/history/ with a sequence number."""
        cur = self.checkpoint_path(case_id)
        if cur.is_file():
            hist = cur.parent / "history"
            hist.mkdir(exist_ok=True)
            n = len(list(hist.glob(f"{case_id}.*.json"))) + 1
            atomic_write(hist / f"{case_id}.{n:03d}.json", cur.read_text(encoding="utf-8"))
        atomic_write(cur, json.dumps({"case_id": case_id, "config_hash": config_hash, "status": status, "payload": payload,
                                      "saved": time.strftime("%Y-%m-%dT%H:%M:%S"), "revision_reason": reason}, ensure_ascii=False, default=str))

    def compat_hashes(self) -> dict:
        """Provenance manifest of earlier production configurations whose COMPLETED/RECOVERED checkpoints remain valid for this run
        (runs/<purpose>/<run_id>/compat_manifest.json: {hash: {code, prompts, reason, accepted_on}}). A checkpoint is only accepted if its own recorded hash is listed."""
        p = self.root / "compat_manifest.json"
        try:
            return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
        except ValueError:
            return {}

    def load_compatible(self, case_id: str, config_hash: str) -> Optional[dict]:
        cp = self.load_checkpoint(case_id, config_hash)
        if cp is not None:
            return cp
        for h in self.compat_hashes():
            cp = self.load_checkpoint(case_id, h)
            if cp is not None and cp.get("status") in ("completed", "recovered"):
                cp["compat_hash"] = h
                return cp
        return None

    def load_checkpoint(self, case_id: str, config_hash: str) -> Optional[dict]:
        p = self.checkpoint_path(case_id)
        if not p.is_file():
            return None
        try:
            c = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            return None                                          # torn/corrupt checkpoint: redo the case
        return c if c.get("config_hash") == config_hash else None
