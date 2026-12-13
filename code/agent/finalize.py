"""Finalization: the ONLY path that may write the official root-level output.csv.

Preconditions (all checked, none skippable):
- the run is a `scored` run and settings.allow_scored_run is true (provider use authorised);
- every scored case_id has a checkpoint from THIS configuration (config hash) — no missing, duplicate or unexpected ids;
- every checkpoint status is completed or recovered, its row passed assembly validation, and the row has the exact 8 columns;
- `official=True` is passed explicitly (CLI: --write-official).
Retryable, failed or degraded cases are never presented as finished decisions: finalization refuses and lists them. The file is written
atomically (temp file + rename) with UTF-8 and LF. Nothing is patched or filled: rows are copied verbatim from the checkpoints."""
from __future__ import annotations

import csv
import io
from pathlib import Path

from .assemble import COLUMNS
from .runtime import atomic_write

FINISHED = ("completed", "recovered")


class FinalizationRefused(Exception):
    def __init__(self, problems: list):
        super().__init__(f"{len(problems)} problem(s): " + "; ".join(problems[:8]))
        self.problems = problems


def collect(store, case_ids: list, config_hash: str) -> tuple:
    rows, problems = [], []
    notes = getattr(collect, "notes", [])
    collect.notes = notes
    for cid in case_ids:
        cp = store.load_compatible(cid, config_hash)
        if cp is None:
            problems.append(f"{cid}: no checkpoint for this configuration")
            continue
        if cp.get("compat_hash"):
            notes.append(f"{cid}: accepted from compatible configuration {cp['compat_hash']} (manifest)")
        st = cp.get("status")
        p = cp.get("payload") or {}
        if st not in FINISHED:
            problems.append(f"{cid}: status {st}")
            continue
        if p.get("validation"):
            problems.append(f"{cid}: assembly validation errors")
            continue
        row = p.get("row")
        if not row or list(row) != COLUMNS or row.get("case_id") != cid:
            problems.append(f"{cid}: row missing or malformed")
            continue
        rows.append(row)
    return rows, problems


def render(rows: list) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def finalize(store, settings, case_ids: list, config_hash: str, out_path: Path, repo_root: Path, official: bool = False) -> dict:
    official_path = (Path(repo_root) / "output.csv").resolve()
    target = Path(out_path).resolve()
    problems = []
    if target == official_path:
        import csv as _csv
        with open(Path(settings.dataset_dir) / "marketing_requests.csv", encoding="utf-8", newline="") as f:
            scored = sorted(r["case_id"] for r in _csv.DictReader(f))
        if sorted(case_ids) != scored:      # SUBMISSION.md: exactly one record per scored request, no subset, no extras
            problems.append(f"the official file needs exactly the {len(scored)} scored case ids (got {len(case_ids)}, "
                            f"{len(set(case_ids) - set(scored))} not scored, {len(set(scored) - set(case_ids))} missing)")
        if not official:
            problems.append("writing the official output.csv needs --write-official")
        if store.purpose != "scored":
            problems.append(f"only a scored run can produce the official file (this run is '{store.purpose}')")
        if not settings.allow_scored_run:
            problems.append("scored execution is disabled (allow_scored_run is false: provider use not authorised)")
    if len(set(case_ids)) != len(case_ids):
        problems.append("duplicate case ids requested")
    rows, p2 = collect(store, case_ids, config_hash)
    problems += p2
    if problems:
        raise FinalizationRefused(problems)
    atomic_write(target, render(rows))
    return {"written": str(target), "rows": len(rows), "official": target == official_path}
