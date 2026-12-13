"""Deterministic submission packaging (read SUBMISSION.md again before use). Nothing is uploaded; nothing is generated that did not come from a real run.

  python code/tools/package_submission.py check                  # dry run: what would be packaged, exclusions, secret scan, sizes
  python code/tools/package_submission.py build --run-dir runtime/runs/scored/<run_id> [--agent-trace agent-trace.zip]

Outputs at the repository root (only after every check passes): code.zip, chat_transcript.zip. output.csv must already exist (written by
`python -m agent finalize --write-official`); it is validated, never edited.

code.zip: the contents of code/ at the archive root, excluding caches, virtual environments, credentials, bytecode, the dataset and nested archives,
plus `scored_traces/` (the scored run's per-case traces and stage records, unmodified) and the evaluation reports at evaluation/. Entries are sorted and
carry a fixed timestamp so the archive is byte-reproducible from the same inputs.
chat_transcript.zip: log.txt and agent-trace.zip at the root (agent-trace.zip is exported by the participant; see agent_trace_instructions.md)."""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CODE = REPO / "code"
LIMIT = 50 * 1024 * 1024
FIXED = (2026, 12, 13, 0, 0, 0)
EXCLUDE_DIRS = {"__pycache__", ".venv", "venv", "node_modules", ".git", ".idea", ".vscode", ".pytest_cache", ".mypy_cache", "dataset", "runtime", "traces", "dev_notes", "agent-trace", "submission-stage"}
EXCLUDE_NAMES = {".env", "output.csv", "log.txt", "sample_output.csv", "sample_marketing_requests.csv", "marketing_requests.csv"}
EXCLUDE_SUFFIX = {".pyc", ".pyo", ".zip", ".tar", ".gz", ".7z", ".sqlite", ".db", ".log", ".tmp", ".swp", ".bak"}
SECRET_PATTERNS = [re.compile(r"nvapi-[A-Za-z0-9_\-]{20,}"), re.compile(r"sk-[A-Za-z0-9]{32,}"), re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
                   re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{24,}")]
TEXT_SUFFIX = {".py", ".md", ".json", ".jsonl", ".txt", ".toml", ".csv", ".yml", ".yaml", ".cfg", ".example"}


def _env_secrets() -> list:
    out = []
    p = REPO / ".env"
    if p.is_file():
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                v = v.strip().strip("\"'")
                if len(v) >= 12 and re.search(r"KEY|TOKEN|SECRET|PASSWORD|AUTH", k, re.I):      # only credentials; a base URL is configuration
                    out.append(v)
    return out


def code_files() -> list:
    """[(archive path, source path)] for code/ (excluded dirs/names/suffixes removed), sorted."""
    out = []
    for root, dirs, files in os.walk(CODE):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
        for f in sorted(files):
            p = Path(root) / f
            if f in EXCLUDE_NAMES or p.suffix in EXCLUDE_SUFFIX or (f.startswith(".env") and f != ".env.example"):
                continue
            out.append((p.relative_to(CODE).as_posix(), p))
    return out


def trace_files(run_dir: Path) -> list:
    out = []
    for sub in ("traces", "outputs/stages", "checkpoints"):
        d = run_dir / sub
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file() and "history" not in p.parts:
                    out.append((f"scored_traces/{sub}/{p.relative_to(d).as_posix()}", p))
    for extra in ("usage.jsonl",):
        if (run_dir / extra).is_file():
            out.append((f"scored_traces/{extra}", run_dir / extra))
    return out


def scan(entries: list) -> list:
    secrets, hits = _env_secrets(), []
    for arc, p in entries:
        if p.suffix in TEXT_SUFFIX or p.name.endswith(".example"):
            t = p.read_text(encoding="utf-8", errors="replace")
            if any(s in t for s in secrets):
                hits.append((arc, "value from .env"))
            for pat in SECRET_PATTERNS:
                m = pat.search(t)
                if m and "example" not in arc.lower() and "YOUR_" not in m.group(0) and "FAKE" not in m.group(0).upper():
                    hits.append((arc, pat.pattern[:30]))
    return hits


def write_zip(path: Path, entries: list):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arc, p in sorted(entries, key=lambda e: e[0]):
            zi = zipfile.ZipInfo(arc, FIXED)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, p.read_bytes() if isinstance(p, Path) else p)
    os.replace(tmp, path)


def validate_output(path: Path) -> list:
    sys.path.insert(0, str(CODE))
    from evaluation.checks import check_file
    from evaluation.sources import Sources
    src = Sources()
    r = check_file(path, src.scored_ids)
    return [f"{f.severity} {f.code}: {f.detail}" for f in r["findings"]] + ([] if len(r["rows"]) == 500 else [f"{len(r['rows'])} rows parsed"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "build"])
    ap.add_argument("--run-dir", help="scored run directory (runtime/runs/scored/<run_id>)")
    ap.add_argument("--agent-trace", default=str(REPO / "agent-trace.zip"))
    a = ap.parse_args(argv)
    problems, notes = [], []
    entries = code_files()
    if not (CODE / "README.md").is_file():
        problems.append("code/README.md is missing (setup, one command to reproduce output.csv, comparisons, evaluator, nondeterminism and cost)")
    for need in ("pyproject.toml", "main.py", "evaluation/evaluation.md", "evaluation/usage_report.md"):
        if not any(arc == need for arc, _ in entries):
            problems.append(f"required file missing from code/: {need}")
    for rep in ("evaluation/evaluation.md", "evaluation/usage_report.md"):
        p = CODE / rep
        if p.is_file() and "not yet generated" in p.read_text(encoding="utf-8")[:200]:
            problems.append(f"{rep} is still the placeholder: it must be generated from the scored run")
    if a.run_dir:
        rd = Path(a.run_dir).resolve()
        if rd.parent.name != "scored":
            problems.append(f"{rd} is not a scored run directory (the archive must carry the scored run's traces)")
        te = trace_files(rd)
        if not te:
            problems.append("the scored run has no traces to package")
        entries += te
    else:
        notes.append("no --run-dir: scored traces are not included (check only)")
    hits = scan(entries)
    problems += [f"secret scan: {arc}: {why}" for arc, why in hits]
    bad = [arc for arc, _ in entries if any(arc.endswith(s) for s in EXCLUDE_SUFFIX if s in (".zip", ".sqlite", ".db"))]
    problems += [f"prohibited entry: {b}" for b in bad]
    raw = sum(p.stat().st_size for _, p in entries)
    notes.append(f"{len(entries)} files, {raw / 1e6:.2f} MB uncompressed")
    out_csv = REPO / "output.csv"
    if a.cmd == "build":
        if not out_csv.is_file():
            problems.append("output.csv does not exist (produce it with `python -m agent finalize --write-official` after approval)")
        else:
            problems += ["output.csv: " + x for x in validate_output(out_csv)]
        trace = Path(a.agent_trace)
        if not trace.is_file():
            problems.append(f"agent-trace.zip not found at {trace}: export your coding-agent sessions first (agent_trace_instructions.md)")
        elif not zipfile.is_zipfile(trace) or zipfile.ZipFile(trace).testzip() is not None:
            problems.append("agent-trace.zip is not a valid archive")
        log = REPO / "log.txt"
        if not log.is_file() or b"\r\n" in log.read_bytes():
            problems.append("log.txt is missing or has CRLF line endings")
        elif any(s in log.read_text(encoding="utf-8", errors="replace") for s in _env_secrets()):
            problems.append("log.txt contains a value from .env")
    print(json.dumps({"notes": notes, "problems": problems}, indent=1))
    if a.cmd == "check" or problems:
        return 1 if problems else 0
    code_zip, chat_zip = REPO / "code.zip", REPO / "chat_transcript.zip"
    for z in (code_zip, chat_zip):
        if z.exists():
            z.replace(z.with_name(z.stem + ".previous" + z.suffix))             # move an earlier archive aside, never overwrite silently
    write_zip(code_zip, [(arc, p) for arc, p in entries])
    write_zip(chat_zip, [("log.txt", REPO / "log.txt"), ("agent-trace.zip", Path(a.agent_trace))])
    sizes = {z.name: z.stat().st_size for z in (code_zip, chat_zip, out_csv)}
    over = [n for n, s in sizes.items() if s > LIMIT]
    print(json.dumps({"written": sizes, "over_50MB": over}))
    for z in (code_zip, chat_zip):
        with zipfile.ZipFile(z) as zf:
            assert zf.testzip() is None
            assert not any(n.endswith(".zip") for n in zf.namelist() if z == code_zip), "nested archive in code.zip"
    return 1 if over else 0


if __name__ == "__main__":
    raise SystemExit(main())
