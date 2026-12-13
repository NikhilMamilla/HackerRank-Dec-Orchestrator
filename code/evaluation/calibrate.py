"""Calibrate the semantic judge on the independently adjudicated challenge set (python -m evaluation calibrate-judge --judge live)."""
from __future__ import annotations

import collections
import json
from pathlib import Path

from . import challenge as CH
from . import judge as J
from .reference import build
from .sources import Sources

FLAGGED = ("confirmed_semantic_defect", "probable_defect")


def run(src: Sources, judge: J.Judge, out_dir: Path) -> dict:
    its = CH.items(src)
    bad_ev = {i.id: CH.verify_evidence(src, i) for i in its if CH.verify_evidence(src, i)}
    rows, m = [], collections.Counter()
    for it in its:
        packet = J.build_packet(src, build(src, it.case_id), it.row)
        res = judge.adjudicate(packet, it.case_id)
        by = {r["criterion"]: r for r in res}
        target = by.get(it.criterion, {"adjudication": "unresolved", "verdict": "missing"})
        flagged_any = [c for c, r in by.items() if r["adjudication"] in FLAGGED]
        m["items"] += 1
        if it.truth == "defect":
            m["defects"] += 1
            if target["adjudication"] in FLAGGED:
                m["defects_flagged"] += 1
                m["defects_confirmed"] += target["adjudication"] == "confirmed_semantic_defect"
            elif target["adjudication"] == "unresolved":
                m["defects_unresolved"] += 1
            else:
                m["defects_missed"] += 1
        elif it.truth == "acceptable":
            m["acceptable"] += 1
            if flagged_any:
                m["false_positives"] += 1
                m["false_positives_confirmed"] += any(by[c]["adjudication"] == "confirmed_semantic_defect" for c in flagged_any)
        else:
            m["unresolved_truth"] += 1
            if target["adjudication"] == "unresolved" or target["verdict"] == "cannot_judge":
                m["uncertainty_handled"] += 1
            elif target["adjudication"] in FLAGGED:
                m["overconfident_on_unjudgeable"] += 1
        m["unsupported_judgments"] += sum(1 for r in res if r.get("verdict") in ("pass", "fail") and r["adjudication"] == "unresolved")
        rows.append({"item": it.id, "family": it.family, "truth": it.truth, "criterion": it.criterion, "target": target["adjudication"], "flagged_other_criteria": [c for c in flagged_any if c != it.criterion],
                     "explanation": target.get("explanation"), "quote": target.get("quote"), "second_opinion": target.get("second_opinion")})
    d = m["defects"] or 1
    summ = {"items": m["items"], "unverifiable_evidence_items": bad_ev, "defect_recall": round(m["defects_flagged"] / d, 3), "defect_confirmed_rate": round(m["defects_confirmed"] / d, 3),
            "false_positive_rate_on_acceptable": round(m["false_positives"] / max(1, m["acceptable"]), 3), "counts": dict(m), "calls": judge.calls}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "judge_calibration.json").write_text(json.dumps({"summary": summ, "items": rows}, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    return summ
