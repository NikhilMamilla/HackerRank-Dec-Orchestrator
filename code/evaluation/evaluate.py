"""Evaluate generated rows (and, when present, the run's traces) case by case.

Inputs are files only: an 8-column rows CSV, optionally the run directory with `outputs/stages/<case>.json` and `traces/<case>.jsonl`.
Production code is never imported as an oracle."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from . import checks as C
from . import reference as R
from .sources import Sources, id_num


def trace_source_ids(run_dir: Optional[Path], case_id: str) -> Optional[set]:
    if run_dir is None:
        return None
    p = Path(run_dir) / "traces" / f"{case_id}.jsonl"
    if not p.is_file():
        return None
    ids = set()
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "tool":
            ids.update(e.get("source_ids") or [])
    return ids


def stage_record(run_dir: Optional[Path], case_id: str) -> Optional[dict]:
    if run_dir is None:
        return None
    p = Path(run_dir) / "outputs" / "stages" / f"{case_id}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def evaluate_row(src: Sources, row: dict, run_dir: Optional[Path] = None, judge=None) -> C.CaseEval:
    cid = row["case_id"]
    ev = C.CaseEval(cid)
    if cid not in src.requests:
        ev.fail("contract.coverage", "unexpected_case", "critical", f"{cid} is not a requested case")
        return ev
    ref = R.build(src, cid)
    J = C._parse_cols(row, ev)
    if J is None:
        return ev
    C._shape(ev, J, row)
    alloc = C.check_allocations(ev, ref, J, row)
    C.check_optimality(ev, ref, alloc)
    C.check_metrics(ev, ref, J, alloc)
    stages = stage_record(run_dir, cid)
    C.check_evidence(ev, src, ref, J, trace_source_ids(run_dir, cid))
    C.check_comparisons(ev, src, ref, J, alloc, row)
    C.check_creative(ev, src, ref, J, stages)
    C.check_peers(ev, src, ref, J, row)
    C.check_rationale(ev, ref, J, row, alloc)
    C.check_trace(ev, stages, ref.text.wants_test)
    if ref.assumptions:
        ev.notes += [f"evaluator assumption: {a}" for a in ref.assumptions]
    if judge is not None:
        judge.assess(ev, src, ref, row, J)
    else:
        for r in ("semantic.instructions", "semantic.comparison", "semantic.creative", "semantic.experiment", "semantic.rationale"):
            ev.ne(r, "semantic judge not run")
    return ev


def evaluate_file(src: Sources, rows_csv: Path, expected_ids: list, run_dir: Optional[Path] = None, judge=None) -> dict:
    f = C.check_file(rows_csv, expected_ids)
    cases = {}
    for cid in sorted(set(f["rows"]) & set(expected_ids), key=id_num):      # rows outside the requested set are file-level findings only
        cases[cid] = evaluate_row(src, f["rows"][cid], run_dir, judge)
    for cid in expected_ids:
        if cid not in cases:
            ev = C.CaseEval(cid)
            ev.fail("contract.coverage", "missing_case", "critical", f"{cid} has no row")
            cases[cid] = ev
    return {"file_findings": f["findings"], "cases": cases}
