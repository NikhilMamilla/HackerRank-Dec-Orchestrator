"""Run the mutation suite and the valid-alternative suite; report detection, right-reason rate and false positives."""
from __future__ import annotations

import collections
import csv
import json
import tempfile
from pathlib import Path

from . import mutations as M
from .evaluate import evaluate_row
from .reference import build
from .report import families
from .sources import REPO, Sources

SYNTH_FAMILIES = ("indivisible_blocks", "shared_cap", "conditional_test", "test_deadline", "extra_gate", "min_evidence", "peer_benchmark", "completed_comparison",
                  "test_cost", "objective:net_value")


def baselines(src: Sources, per_family: int = 3) -> list:
    """[(label, row, provenance)]"""
    out = []
    csv.field_size_limit(10 ** 9)
    with open(src.dir / "sample_output.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            out.append((r["case_id"], r, "worked_plan"))
    fam: dict = collections.defaultdict(list)
    for cid in src.scored_ids:
        for fm in families(src, cid):
            if fm in SYNTH_FAMILIES and len(fam[fm]) < per_family:
                fam[fm].append(cid)
    fee = [c for c in src.scored_ids if build(src, c).text.one_time_fee_usd][:2]
    negv = [c for c in src.scored_ids if src.requests[c].objective == "net_value"
            and any(o.eligible and "non_positive_value" in o.not_fundable for o in build(src, c).options.values())][:2]
    dl = [c for c in src.scored_ids if build(src, c).text.result_by is not None][:3]
    multi = fee + negv + dl + [c for c in src.scored_ids if any(len(o.deliveries) >= 2 and o.eligible and o.primary_status == "confirmed" for o in build(src, c).options.values())][:per_family]
    for cid in ["case_164"] + multi + [c for v in fam.values() for c in v]:
        if cid in src.requests and all(cid != b[0] for b in out):
            out.append((cid, M.synth_row(src, build(src, cid)), "synthetic_from_evaluator_reference"))
    return out


def _bad(ev) -> set:
    return {f.code for f in ev.findings if f.verified and f.severity in ("critical", "major")}


def run(src: Sources, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    base = baselines(src)
    stats = collections.defaultdict(lambda: collections.Counter())
    details, fps, excluded = [], [], []
    usable = []
    for label, row, prov in base:
        ev = evaluate_row(src, row)
        b = _bad(ev)
        if b:
            excluded.append({"case": label, "provenance": prov, "baseline_findings": sorted(b)})
            continue
        usable.append((label, row, prov, b))
    for label, row, prov, b in usable:
        ref = build(src, label)
        for name, fn in M.MUTATIONS.items():
            res = fn(src, ref, row)
            if res is None:
                continue
            mrow, expected = res
            ev = evaluate_row(src, mrow)
            got_v = {f.code for f in ev.findings if f.verified}
            got_u = {f.code for f in ev.findings if not f.verified}
            st = stats[name]
            st["applied"] += 1
            if expected & got_v and ev.verdict == "FAIL":
                st["detected_right_reason"] += 1
                outcome = "detected"
            elif expected & got_v:
                st["detected_without_fail"] += 1          # right code but the case verdict did not change to FAIL
                outcome = "detected_without_fail"
            elif expected & got_u:
                st["flagged_uncertain"] += 1
                outcome = "uncertain"
            elif _bad(ev) - b:
                st["detected_wrong_reason"] += 1
                outcome = "wrong_reason"
            else:
                st["missed"] += 1
                outcome = "missed"
            details.append({"mutation": name, "case": label, "baseline": prov, "outcome": outcome, "expected": sorted(expected), "got_verified": sorted(got_v)})
        for name, fn in M.VALID.items():
            ev = evaluate_row(src, fn(src, ref, row))
            new = _bad(ev) - b
            stats["valid:" + name]["applied"] += 1
            if new:
                stats["valid:" + name]["false_positive"] += 1
                fps.append({"alternative": name, "case": label, "new_findings": sorted(new)})
    # cross-component mutations need a stage record / trace
    with tempfile.TemporaryDirectory() as t:
        run_dir = Path(t)
        (run_dir / "outputs" / "stages").mkdir(parents=True)
        label, row, prov, b = usable[0]
        (run_dir / "outputs" / "stages" / f"{label}.json").write_text(json.dumps({"case_id": label, "status": "completed", "failures": [
            {"stage": "compare", "kind": "empty_model_output", "retryable": False}], "stages": {"synthesis": {"method": "llm"}}}), encoding="utf-8")
        ev = evaluate_row(src, row, run_dir)
        hit = "completed_despite_stage_failure" in {f.code for f in ev.findings if f.verified}
        stats["completed_despite_failed_stage"]["applied"] += 1
        stats["completed_despite_failed_stage"]["detected_right_reason" if hit else "missed"] += 1
    live = REPO / "runtime" / "runs" / "dev" / "live4"
    if (live / "outputs" / "stages" / "case_01.json").is_file():
        stg = json.loads((live / "outputs" / "stages" / "case_01.json").read_text(encoding="utf-8"))
        frames = [it["actual_ms"] for o in stg["stages"]["creative"]["observations"].get("ad_13", []) for it in o.get("items", [])]
        gap = next((t_ for t_ in range(0, 10000, 1000) if all(abs(t_ - f) > 1100 for f in frames)), None)
        rows = {r["case_id"]: r for r in csv.DictReader(open(live / "outputs" / "DEV_dev_rows.csv", encoding="utf-8", newline=""))}
        if gap is not None and "case_01" in rows:
            J = M._load(rows["case_01"])
            J["creative_recommendations_json"].append({"ad_variant_id": "ad_13", "element": "video opening", "proposed_change": "Show the phone earlier.",
                                                       "reference": f"00:{gap // 1000:02d}–00:{gap // 1000:02d}"})
            ev = evaluate_row(src, M._dump(rows["case_01"], J), live)
            hit = "video_reference_outside_inspection" in {f.code for f in ev.findings if f.verified}
            stats["video_reference_outside_inspection"]["applied"] += 1
            stats["video_reference_outside_inspection"]["detected_right_reason" if hit else "missed"] += 1
    summary = {"baselines_used": len(usable), "baselines_excluded": excluded, "by_mutation": {k: dict(v) for k, v in sorted(stats.items())},
               "false_positives": fps}
    tot = collections.Counter()
    for k, v in stats.items():
        if not k.startswith("valid:"):
            tot.update(v)
    summary["totals"] = dict(tot)
    summary["mutation_classes_applied"] = sum(1 for k, v in stats.items() if not k.startswith("valid:") and v["applied"])
    summary["classes_never_applied"] = sorted(set(M.MUTATIONS) - {k for k, v in stats.items() if v["applied"]})
    summary["synthetic_share"] = round(sum(1 for d in details if d["baseline"].startswith("synthetic")) / max(1, len(details)), 3)
    (out_dir / "mutation_results.json").write_text(json.dumps({**summary, "details": details}, indent=1), encoding="utf-8", newline="\n")
    return summary
