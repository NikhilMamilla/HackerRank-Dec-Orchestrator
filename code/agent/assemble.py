"""Output assembler and contract validator.

`build_row` produces the exact 8-column row from stage outputs; `validate_row` re-checks the finished row against the published contract
(`dataset/output_json.md`) and against cross-field consistency using only the row and a `ValidationContext` of retrieved identifiers.
Structural validity is NOT substantive correctness: these checks catch contradictions and unresolvable references, not wrong decisions.
Writers refuse the official output path; the official file is only ever produced by an authorised scored run (not implemented here)."""
from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Optional

COLUMNS = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json", "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]
STATUSES = {"confirmed", "pending", "unavailable", "partial_window", "projected"}
PRIMARY_NAMES = {"cost_per_outcome", "net_value", "max_confirmed_outcomes"}
ID = re.compile(r"\b(?:ad|scope|delivery|ab-test|outcome-report|secondary-report|ad-limit|video-segment|case)_\d+\b")


@dataclass
class ValidationContext:
    case_id: str
    budget: int
    eligible_keys: set                       # {(ad_id, scope_id)} options in eligible scopes
    known_ids: set                           # every identifier retrieved for the case
    case_ads: set
    comparison_arms: dict                    # comparison_id -> {arm ids}
    inspected_ads: set
    allowance: Optional[int] = None
    result_deadline: Optional[date] = None
    pending_ads: set = field(default_factory=set)
    isolating: bool = False                  # any comparison isolates one element


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def clean_metrics(m: dict) -> dict:
    s = m["secondary"]
    return {"ad_variant_id": m["ad_variant_id"], "scope": m["scope"], "primary": m["primary"],
            "secondary": {k: s[k] for k in ("name", "value", "unit", "status", "operator", "limit", "meets_limit")}}


def build_row(case_id: str, dec, comps: list, proposed: Optional[dict], recs: list, evidence: list, rationale: str) -> dict:
    comparisons = [c.output() for c in comps] + ([proposed] if proposed else [])
    creative = [{k: v for k, v in r.items() if not k.startswith("_")} for r in recs]
    return {"case_id": case_id, "allocations_json": _j(dec.allocations_output), "unallocated_budget_usd": str(dec.solution.unallocated),
            "decision_metrics_json": _j([clean_metrics(m.to_output()) for m in dec.metrics]), "creative_recommendations_json": _j(creative),
            "comparisons_json": _j(comparisons), "evidence_refs_json": _j(evidence), "rationale": rationale}


def _arr(row: dict, col: str, errs: list) -> list:
    try:
        v = json.loads(row[col])
    except (ValueError, KeyError, TypeError):
        errs.append(f"{col}: not valid JSON"); return []
    if not isinstance(v, list) or not all(isinstance(x, dict) for x in v):
        errs.append(f"{col}: must be an array of objects"); return []
    return v


def validate_row(row: dict, ctx: ValidationContext) -> list:
    """Returns a list of error strings (empty = consistent)."""
    errs: list = []
    if list(row.keys()) != COLUMNS:
        return [f"columns must be exactly {COLUMNS}"]
    if row["case_id"] != ctx.case_id:
        errs.append("case_id mismatch")
    allocs = _arr(row, "allocations_json", errs)
    total = 0
    seen = set()
    for a in allocs:
        if set(a) != {"ad_variant_id", "scope", "allocation_usd"} or set(a.get("scope", {})) != {"scope_id"}:
            errs.append(f"allocation keys: {sorted(a)}"); continue
        k = (a["ad_variant_id"], a["scope"]["scope_id"])
        if k not in ctx.eligible_keys:
            errs.append(f"allocation to ineligible or unknown option {k}")
        if k in seen:
            errs.append(f"duplicate allocation {k}")
        seen.add(k)
        if not isinstance(a["allocation_usd"], int) or isinstance(a["allocation_usd"], bool) or a["allocation_usd"] < 0:
            errs.append(f"allocation_usd must be a non-negative integer for {k}")
        else:
            total += a["allocation_usd"]
    try:
        un = int(row["unallocated_budget_usd"])
    except ValueError:
        errs.append("unallocated_budget_usd is not an integer"); un = None
    if un is not None and total + un != ctx.budget:
        errs.append(f"allocations {total} + unallocated {un} != budget {ctx.budget}")
    # metrics
    for m in _arr(row, "decision_metrics_json", errs):
        p, s = m.get("primary", {}), m.get("secondary", {})
        if p.get("name") not in PRIMARY_NAMES or p.get("status") not in STATUSES or s.get("status") not in STATUSES:
            errs.append(f"metric names/status invalid for {m.get('ad_variant_id')}")
        for part in (p, s):
            if part.get("value") is None and part.get("status") == "confirmed" and part is p and p.get("name") != "cost_per_outcome":
                errs.append("confirmed primary without a value")
            if part.get("value") is not None and part.get("status") in ("pending", "unavailable"):
                errs.append("value reported for a pending/unavailable result")
        if s.get("meets_limit") not in (True, False, None) or (s.get("status") != "confirmed" and s.get("meets_limit") is not None):
            errs.append(f"meets_limit inconsistent for {m.get('ad_variant_id')}")
        if (m.get("ad_variant_id"), m.get("scope", {}).get("scope_id")) not in ctx.eligible_keys:
            errs.append("metric listed for an ineligible option")
    # comparisons
    avail = ctx.budget - total
    for c in _arr(row, "comparisons_json", errs):
        if c.get("status") == "analyzed":
            if set(c) != {"status", "comparison_id", "arms", "varied", "held_fixed", "finding"}:
                errs.append(f"analyzed comparison keys: {sorted(c)}")
            arms = ctx.comparison_arms.get(c.get("comparison_id"))
            if arms is None or not set(c.get("arms", [])) <= arms or len(c.get("arms", [])) < 2:
                errs.append(f"comparison/arm ids do not resolve: {c.get('comparison_id')} {c.get('arms')}")
            f = c.get("finding", "")
            if not f or (not ctx.isolating and re.search(r"\b(caused|(?<!cannot be )(?<!not be )credited to|thanks to)\b", f, re.I)):
                errs.append("finding empty or makes a causal claim without an isolating comparison")
        elif c.get("status") == "proposed":
            if c.get("comparison_id") is not None:
                errs.append("proposed comparison must have comparison_id null")
            if not c.get("decision_rule") or not c.get("varied") or not c.get("held_fixed") or len(c.get("arms", [])) < 2:
                errs.append("proposed comparison incomplete")
            if "estimated_cost_usd" in c:
                if c.get("available_for_test_usd") != avail:
                    errs.append(f"available_for_test_usd {c.get('available_for_test_usd')} != budget - rollout {avail}")
                exp = c["estimated_cost_usd"] <= avail and (ctx.allowance is None or c["estimated_cost_usd"] <= ctx.allowance)
                if c.get("fits_budget") is not exp:
                    errs.append("fits_budget disagrees with estimated cost and available balance")
            elif "fits_budget" in c:
                errs.append("fits_budget without a cost estimate")
            if "fits_deadline" in c:
                d = c.get("expected_result_date")
                if not d or ctx.result_deadline is None or c["fits_deadline"] is not (date.fromisoformat(d) <= ctx.result_deadline):
                    errs.append("fits_deadline disagrees with expected_result_date and deadline")
        else:
            errs.append(f"comparison status invalid: {c.get('status')}")
    # creative
    for r in _arr(row, "creative_recommendations_json", errs):
        for k in ("element", "proposed_change"):
            if not r.get(k):
                errs.append(f"creative recommendation missing {k}")
        if r.get("ad_variant_id") is not None and r["ad_variant_id"] not in ctx.case_ads:
            errs.append(f"creative ad not in case: {r['ad_variant_id']}")
        if r.get("ad_variant_id") is not None and r["ad_variant_id"] not in ctx.inspected_ads:
            errs.append(f"creative recommendation for an ad that was not inspected: {r['ad_variant_id']}")
        if r.get("ad_variant_id") is not None and not r.get("reference"):
            errs.append("creative recommendation without a reference")
        if r.get("source_id") and r["source_id"] not in ctx.known_ids:
            errs.append(f"creative source_id does not resolve: {r['source_id']}")
    # evidence + rationale
    ev = _arr(row, "evidence_refs_json", errs)
    ids = [e.get("source_id") for e in ev]
    if len(ids) != len(set(ids)):
        errs.append("duplicate evidence source_id")
    for e in ev:
        if set(e) != {"source_id", "detail"} or e["source_id"] not in ctx.known_ids or not e["detail"]:
            errs.append(f"evidence ref invalid or unresolved: {e.get('source_id')}")
    if not row["rationale"].strip():
        errs.append("rationale empty")
    for i in ID.findall(row["rationale"]):
        if i not in ctx.known_ids:
            errs.append(f"rationale cites unknown id {i}")
    from .synthesis import pending_as_confirmed
    errs += [e.replace("described", "presented") for e in pending_as_confirmed(row["rationale"], sorted(ctx.pending_ads))]
    return errs


def assert_not_official(path: Path, repo_root: Path):
    if Path(path).resolve() == (Path(repo_root) / "output.csv").resolve():
        raise PermissionError("refusing to write the official output.csv from a development/pilot path")


def write_csv(rows: list, path: Path, repo_root: Path):
    assert_not_official(path, repo_root)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)
