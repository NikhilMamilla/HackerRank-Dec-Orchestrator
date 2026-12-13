"""evaluation.md (one verdict per case, with its reason and the evidence -> reasoning -> decision steps) and machine-readable results.

The severity scheme, verdicts and coverage statistics are OUR diagnostic framework, not the official HackerRank scoring formula."""
from __future__ import annotations

import collections
import json
import time
from pathlib import Path

from .checks import CaseEval
from .reference import build
from .sources import Sources, id_num

STEP = {"Evidence": ("evidence.", "trace.evidence", "comparison.temporal", "comparison.identifiers"),
        "Reasoning": ("metrics.", "comparison.", "experiment.", "creative.", "semantic.comparison", "semantic.creative", "semantic.experiment", "alloc.optimality"),
        "Decision": ("alloc.", "instruction.", "rationale.", "contract.", "semantic.instructions", "semantic.rationale", "trace.status")}
PASSING = ("pass", "pass_semantic")


def families(src: Sources, cid: str) -> list:
    ref = build(src, cid)
    t = ref.text
    f = ["allocation", f"objective:{ref.req.objective}"]
    if ref.comparisons:
        f.append("completed_comparison")
    if t.wants_test or t.zero_conditions:
        f.append("test_proposal")
    if t.per_arm_usd is not None or t.uses_signed_test_terms:
        f.append("test_cost")
    if t.result_by or t.result_by_unresolved:
        f.append("test_deadline")
    if t.zero_conditions:
        f.append("conditional_test")
    if t.wants_creative_citation or t.wants_new_creative:
        f.append("creative_citation")
    if t.mentions_peer:
        f.append("peer_benchmark")
    if t.shared_caps:
        f.append("shared_cap")
    if t.min_confirmed is not None:
        f.append("min_evidence")
    if any(o.block_price is not None for o in ref.options.values()):
        f.append("indivisible_blocks")
    if t.extra_gates:
        f.append("extra_gate")
    if t.fixed_booking_options:
        f.append("text_booking_options")
    return f


def _step_line(ev: CaseEval, step: str) -> str:
    keys = [k for k in ev.coverage if k.startswith(STEP[step])]
    st = collections.Counter(ev.coverage[k] for k in keys)
    fails = [f for f in ev.findings if f.requirement.startswith(STEP[step])]
    worst = sorted(fails, key=lambda f: ("critical", "major", "minor", "uncertain").index(f.severity))[:2]
    s = ", ".join(f"{n} {k}" for k, n in sorted(st.items()))
    return f"- **{step}:** {s or 'no checks'}" + ("".join(f"; {f.severity}: {f.detail}" for f in worst) if worst else "")


def reason(ev: CaseEval) -> str:
    ver = [f for f in ev.findings if f.verified and f.severity in ("critical", "major")]
    if ver:
        top = sorted(ver, key=lambda f: ("critical", "major").index(f.severity))[0]
        return f"{top.severity} — {top.detail}" + (f" (+{len(ver) - 1} more)" if len(ver) > 1 else "")
    minor = [f for f in ev.findings if f.verified]
    unc = [f for f in ev.findings if not f.verified]
    if minor or unc:
        return "no verified critical/major finding; " + (f"{len(minor)} minor" if minor else "") + (" and " if minor and unc else "") + \
               (f"{len(unc)} uncertain judgement(s) needing review" if unc else "")
    mat = [k for k, v in ev.coverage.items() if v == "not_evaluated" and k.startswith(CaseEval.MATERIAL)]
    if mat:
        return "no verified failure, but material requirement(s) could not be checked: " + ", ".join(sorted(mat))
    ne = sum(1 for v in ev.coverage.values() if v == "not_evaluated")
    return "every evaluated requirement passed" + (f"; {ne} requirement(s) not evaluated" if ne else "")


def write(src: Sources, results: dict, out_dir: Path, run_label: str, inputs: dict, file_findings: list) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = results
    fam_of = {cid: families(src, cid) for cid in cases}
    with open(out_dir / "results.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for cid in sorted(cases, key=id_num):
            f.write(json.dumps({**cases[cid].to_dict(), "families": fam_of[cid]}, ensure_ascii=False, default=str) + "\n")
    verdicts = collections.Counter(e.verdict for e in cases.values())
    sev = collections.Counter(f.severity for e in cases.values() for f in e.findings if f.verified)
    unc = sum(1 for e in cases.values() for f in e.findings if not f.verified)
    codes = collections.Counter((f.severity, f.code) for e in cases.values() for f in e.findings)
    cov: dict = collections.defaultdict(collections.Counter)
    for e in cases.values():
        for r, s in e.coverage.items():
            cov[r][s] += 1
    famc: dict = collections.defaultdict(collections.Counter)
    for cid, e in cases.items():
        for fm in fam_of[cid]:
            famc[fm][e.verdict] += 1
    aq = collections.Counter(e.alloc_quality for e in cases.values())
    L = [f"# Evaluation report — {run_label}", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M:%S')} by `python -m evaluation` from execution artifacts only (rows, stage records, traces) and the raw dataset.",
         "", "Inputs: " + ", ".join(f"`{k}`={v}" for k, v in inputs.items()), "",
         "> Severity levels, verdicts and coverage are this project's **diagnostic framework**, not the official HackerRank scoring formula. "
         "A case with any verified critical or major finding is FAIL; WARN means only minor or uncertain findings; PASS means every evaluated "
         "requirement passed. Requirements marked *not evaluated* are not counted as passes.", "",
         "## Summary", "",
         f"- Cases: {len(cases)} — " + ", ".join(f"{k} {v}" for k, v in sorted(verdicts.items())),
         f"- Verified findings by severity: " + (", ".join(f"{k} {v}" for k, v in sorted(sev.items())) or "none") + f"; uncertain (unadjudicated) findings: {unc}",
         f"- Allocation quality (independent LP): " + ", ".join(f"{k} {v}" for k, v in sorted(aq.items())),
         f"- File-level findings: " + ("; ".join(f"{f.severity} {f.code}: {f.detail}" for f in file_findings) or "none"), "",
         "## Most frequent findings", "", "| severity | code | cases |", "|---|---|---|"]
    L += [f"| {s} | {c} | {n} |" for (s, c), n in codes.most_common(25)]
    L += ["", "## Coverage by requirement", "", "| requirement | pass | fail | uncertain | not evaluated | n/a |", "|---|---|---|---|---|---|"]
    for r in sorted(cov):
        c = cov[r]
        L.append(f"| {r} | {c['pass'] + c['pass_semantic']} | {c['fail']} | {c['uncertain']} | {c['not_evaluated']} | {c['not_applicable']} |")
    L += ["", "## Verdicts by task family", "", "| family | cases | PASS | WARN | FAIL |", "|---|---|---|---|---|"]
    for fm in sorted(famc):
        c = famc[fm]
        L.append(f"| {fm} | {sum(c.values())} | {c['PASS']} | {c['WARN']} | {c['FAIL']} |")
    L += ["", "## Per-case verdicts", ""]
    for cid in sorted(cases, key=id_num):
        e = cases[cid]
        L += [f"### {cid} — {e.verdict}", "", f"Reason: {reason(e)}", "", f"Families: {', '.join(fam_of[cid])}. Allocation quality: {e.alloc_quality}.", ""]
        L += [_step_line(e, s) for s in ("Evidence", "Reasoning", "Decision")]
        L.append("")
    (out_dir / "evaluation.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    summary = {"cases": len(cases), "verdicts": dict(verdicts), "verified_by_severity": dict(sev), "uncertain": unc, "alloc_quality": dict(aq),
               "coverage": {r: dict(c) for r, c in cov.items()}, "families": {f: dict(c) for f, c in famc.items()}}
    # targeted recovery input: which reasoning stage a verified finding points at (consumed by a human-approved `python -m agent recover`)
    STAGE = {"metrics.": "decision", "alloc.": "decision", "instruction.condition": "interpret", "instruction.test": "experiment", "experiment.": "experiment",
             "comparison.": "compare", "instruction.comparison_review": "compare", "creative.": "creative", "instruction.creative_citation": "creative",
             "rationale.": "synthesis", "evidence.": "synthesis", "trace.": "pipeline", "contract.": "assembly"}
    plan = {}
    for cid, e in cases.items():
        st = sorted({next((v for k, v in STAGE.items() if f.requirement.startswith(k)), "unknown") for f in e.findings if f.verified and f.severity in ("critical", "major")})
        probable = sorted({f.code for f in e.findings if f.adjudication == "probable_defect"})
        if st or probable:
            plan[cid] = {"stages": st, "codes": sorted({f.code for f in e.findings if f.verified and f.severity in ("critical", "major")}),
                         "investigate_probable_semantic_defects": probable}
    (out_dir / "recovery_plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8", newline="\n")
    summary["recovery_candidates"] = len(plan)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8", newline="\n")
    return summary
