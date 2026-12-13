"""Builds the allocation problem from admissible evidence + validated spec, solves it, and returns a typed
IntermediateDecision that later stages (creative / comparison / synthesis) consume read-only.

Conflict policy (source authority, applicability, effective date, scope):
  * constraints about DIFFERENT subjects are conjunctive (a scope cap, an ad limit and a shared cap all apply);
  * constraints about the SAME subject are resolved by applicability, then latest effective date, then source rank;
  * a structured request column outranks narrative text about the same quantity.
"""
from __future__ import annotations

import re

import math
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from fractions import Fraction
from typing import Optional

from .allocate import Block, CapGroup, Item, Problem, Solution, solve
from .assess import LimitInterpretation, fallback_limits
from .metrics import OptionMetrics, UnitValue, compute_option, fundability, frac, project_block_outcomes
from .models import Evidence, Objective, Request, Status
from .spec import DecisionSpec
DROP_MARKER = __import__("re").compile(r"provisional|supersed|not approved|next[- ](?:booking|allocation|release|cycle|roster)|too late|earlier|replaced|no longer|expired", __import__("re").I)

SOURCE_RANK = {"db_record": 4, "request_column": 3, "case_text": 2, "brief": 1, "default": 0}


@dataclass
class IntermediateDecision:
    case_id: str
    request: Request
    spec: DecisionSpec
    metrics: list                                   # OptionMetrics for every option in eligible scopes
    all_metrics: dict                               # (ad, scope) -> OptionMetrics incl. ineligible (never listed)
    solution: Solution
    groups: list
    conflicts: list = field(default_factory=list)
    resolutions: list = field(default_factory=list)
    projections: list = field(default_factory=list)  # PROJECTED values, kept apart from historical metrics
    test_gate: dict = field(default_factory=dict)
    degraded: list = field(default_factory=list)     # components that fell back from model reasoning
    notes: list = field(default_factory=list)
    source_ids: set = field(default_factory=set)

    @property
    def allocations_output(self) -> list:
        return [{"ad_variant_id": a, "scope": {"scope_id": s}, "allocation_usd": v} for (a, s), v in sorted(self.solution.allocations.items())]

    @property
    def rollout_total(self) -> int:
        return sum(self.solution.allocations.values())

    def to_dict(self) -> dict:
        return {"case_id": self.case_id, "allocations": self.allocations_output, "unallocated_budget_usd": self.solution.unallocated,
                "decision_metrics": [m.to_output() for m in self.metrics],
                "optimizer": {"method": self.solution.method, "optimal": self.solution.optimal, "value": str(self.solution.value),
                              "binding": self.solution.binding, "unallocated_reason": self.solution.unallocated_reason,
                              "notes": self.solution.notes, "booked_blocks": [list(k) for k in self.solution.booked_blocks],
                              "options": {f"{k[0]}@{k[1]}": v for k, v in self.solution.item_notes.items()}},
                "groups": [{"id": g.gid, "limit": g.limit, "members": sorted(f"{k[0]}@{k[1]}" for k in g.members), "source": g.source} for g in self.groups],
                "spec": self.spec.to_dict(), "conflicts": self.conflicts, "resolutions": self.resolutions, "projections": self.projections,
                "test_gate": self.test_gate, "degraded": self.degraded, "notes": self.notes, "source_ids": sorted(self.source_ids),
                "metric_inputs": {f"{m.ad_id}@{m.scope_id}": m.inputs for m in self.metrics}}


def _floor(d) -> int:
    return int(math.floor(Fraction(str(d))))


def _pick_latest(cands: list, as_of: date) -> tuple:
    """cands: dicts with effective_on (date|None), rank, value. Returns (chosen|None, superseded list)."""
    ok = [c for c in cands if c["effective_on"] is None or c["effective_on"] <= as_of]
    ok.sort(key=lambda c: (c["effective_on"] or date.min, c["rank"]), reverse=True)
    return (ok[0] if ok else None), ok[1:]


def build_decision(req: Request, ev: Evidence, rt, spec: DecisionSpec, interps: dict, failures: list, option_deliveries: dict,
                   null_cap_policy: str = "budget") -> IntermediateDecision:
    conflicts = list(spec.conflicts)
    resolutions, notes, degraded = [], [], []
    scopes = {s.scope_id: s for s in ev.scopes}
    for f in failures:
        if f.get("recovered"):
            notes.append(f"{f['stage']}:{f.get('kind', 'failure')} recovered by {f.get('recovered_by')}")
            continue
        degraded.append(f"{f['stage']}:{f.get('kind', 'failure')}")
    if spec.extraction != "llm":
        degraded.append("extraction:not_llm")
    if spec.ambiguities and any("unresolved after bounded" in a["policy"] for a in spec.ambiguities):
        degraded.append("extraction:unresolved_items")
    methods = {m for o in ev.outcomes.values() for m in o.assessment_methods}
    if "fallback" in methods:
        degraded.append("assess_definitions:fallback_used")
    if any(i.method == "fallback" for i in interps.values()):
        degraded.append("interpret_limits:fallback_used")

    # --- limits: pick, per (scope, ad), the newest admissible row that the interpretation says applies ------------
    by_key: dict = {}
    for r in ev.all_limit_rows:                       # newest effective first
        by_key.setdefault((r.scope_id, r.ad_id), []).append(r)
    cap_row: dict = {}
    contrib: dict = {}                                # ad_id -> candidates
    for (sc, ad), rows in by_key.items():
        for r in rows:
            i = interps.get(r.limit_id) or fallback_limits([r])[r.limit_id]
            if (not i.applies or not (i.limits_spend or i.is_indivisible_block)) and r.max_spend_usd is not None and not DROP_MARKER.search(r.reason):
                # a model reading may tighten a cap, never loosen one: without a supersession/non-current marker in the record itself the row stays a cap
                resolutions.append({"limit_id": r.limit_id, "decision": "kept as cap", "why": "model reading would drop it, but the record has no supersession or non-current marker"})
                i = fallback_limits([r])[r.limit_id]
            if not i.applies:
                resolutions.append({"limit_id": r.limit_id, "decision": "not applied", "why": i.quote or "interpreted as superseded/not approved"})
                continue
            if i.contribution_per_outcome_usd is not None:
                contrib.setdefault(ad, []).append({"effective_on": r.effective_on, "rank": SOURCE_RANK["db_record"], "value": i.contribution_per_outcome_usd, "source": f"record:{r.limit_id}", "scope": sc})
            if (i.limits_spend or i.is_indivisible_block) and (sc, ad) not in cap_row and r.max_spend_usd is not None:
                cap_row[(sc, ad)] = (r, i)
    # --- unit value per ad (authority: request column > dated records/text resolved by latest effective date) --------
    def unit_for(ad: str, sc: str) -> Optional[UnitValue]:
        cands = list(contrib.get(ad, []))
        cands = [c for c in cands if c.get("scope") in (None, sc)] or cands
        for u in spec.unit_values:
            if u.ad_id in (None, ad):
                cands.append({"effective_on": u.effective_on, "rank": SOURCE_RANK["case_text"], "value": u.amount, "source": "case_text:" + u.quote[:40], "scope": None})
        chosen, sup = _pick_latest(cands, req.as_of)
        if req.outcome_value_usd is not None:
            if chosen and chosen["value"] != req.outcome_value_usd:
                conflicts.append({"field": f"unit_value[{ad}]", "text": str(chosen["value"]), "record": str(req.outcome_value_usd), "used": str(req.outcome_value_usd),
                                  "rule": "structured request column outranks narrative/record terms for the same quantity"})
            return UnitValue(frac(req.outcome_value_usd), "request_column")
        if chosen is None:
            return None
        if sup:
            resolutions.append({"field": f"unit_value[{ad}]", "chosen": chosen["source"], "superseded": [s["source"] for s in sup], "rule": "latest effective date <= as_of, then source rank"})
        return UnitValue(frac(chosen["value"]), chosen["source"], chosen["effective_on"], ad)

    # --- metrics for every option ---------------------------------------------------------------------------------------
    all_metrics: dict = {}
    for (ad, sc), dl in option_deliveries.items():
        all_metrics[(ad, sc)] = compute_option(req, scopes[sc], ad, dl, ev.outcomes, ev.secondaries, unit_for(ad, sc), spec.required_window_days)
    listed = [m for k, m in sorted(all_metrics.items()) if m.scope_eligible]

    # --- conditions --------------------------------------------------------------------------------------------------------
    cond_state: dict = {}
    test_gate = {"conditions": []}
    for c in spec.conditions:
        if c.kind != "settled_count_is_zero":
            continue
        cohort = sorted([(d.delivery_date, d.delivery_id, d.scope_id) for dls in option_deliveries.values() for d in dls if d.ad_id == c.target_ad and scopes[d.scope_id].eligible])
        if not cohort:
            state = "no_eligible_cohort"
        else:
            o = ev.outcomes[cohort[-1][1]].observation                  # current cohort = latest delivery in an eligible scope
            state = "met" if o.is_measured_zero else "pending" if o.status is Status.PENDING else "not_met"
        cond_state[c.quote] = state
        test_gate["conditions"].append({"target_ad": c.target_ad, "consequence": c.consequence, "state": state, "quote": c.quote,
                                        "cohort_delivery": cohort[-1][1] if cohort else None})
        if state == "pending":
            notes.append(f"condition on {c.target_ad} is pending: do not act until the cohort settles")
    for c in spec.conditions:
        if c.kind != "settled_count_is_zero" or c.consequence == "other":
            degraded.append("condition:unsupported_kind")       # never silently ignored: the case cannot count as fully reasoned
            notes.append(f"condition not evaluated (unsupported kind): {c.quote[:90]}")

    min_n = spec.min_evidence.n if spec.min_evidence else None

    # --- extra gates on other secondary metrics ("Spend only if both safety checks pass") ------------------------------
    gate_fail: dict = {}
    for g in getattr(spec, "extra_gates", ()):
        words = set(re.findall(r"[a-z]+", g["metric_words"].lower().replace("-", " "))) - {"the", "in", "of", "rate", "review"}
        names = {r["metric"] for dl in option_deliveries.values() if dl for r in rt.ds.query("secondary_reports", f"select metric from secondary_reports where delivery_id in ({','.join('?' * len(dl))}) and reported_on<=?",
                                                                                         (*[d.delivery_id for d in dl], req.as_of.isoformat())) if r["metric"] != req.secondary_metric}
        if not any(len(words & set(m.split("_"))) >= min(2, len(words)) for m in names):         # names no other review in the records: it restates the request's own metric
            notes.append("extra gate not applied: no secondary review other than the request's own metric matches its wording (" + g["quote"][:80] + ")")
            continue
        for key, dl in option_deliveries.items():
            ids = [d.delivery_id for d in dl]
            rows = rt.ds.query("secondary_reports", f"select * from secondary_reports where delivery_id in ({','.join('?' * len(ids))}) and reported_on<=? "
                               "order by reported_on desc, report_id desc", (*ids, req.as_of.isoformat())) if ids else []
            rows = [r for r in rows if r["metric"] != req.secondary_metric and len(words & set(r["metric"].split("_"))) >= min(2, len(words))]
            latest: dict = {}
            for r in rows:
                latest.setdefault(r["delivery_id"], r)
            if latest:
                rt._note("get_gate_reports", {"metric_words": g["metric_words"]}, [r["report_id"] for r in latest.values()])
            if not latest:
                gate_fail.setdefault(key, []).append("extra_gate_unavailable"); continue
            if any(r["numerator"] is None or (r["settles_on"] and r["settles_on"] > req.as_of.isoformat()) for r in latest.values()):
                gate_fail.setdefault(key, []).append("extra_gate_pending"); continue
            num, den = sum(r["numerator"] for r in latest.values()), sum(r["denominator"] for r in latest.values())
            ok = num == 0 if g["requirement"] == "zero" else (den > 0 and (Fraction(100 * num, den) <= Fraction(str(g["value"])) if g["requirement"] == "at_most_pct"
                                                                         else Fraction(100 * num, den) >= Fraction(str(g["value"]))))
            if not ok:
                gate_fail.setdefault(key, []).append("extra_gate_failed")

    # --- items ---------------------------------------------------------------------------------------------------------------
    items: dict = {}
    scope_members: dict = {}
    for key, m in all_metrics.items():
        if not m.scope_eligible:
            continue
        ad, sc = key
        scope_members.setdefault(sc, set()).add(key)
        why = fundability(m, min_n)
        for c in spec.conditions:
            if c.kind == "settled_count_is_zero" and c.consequence == "fund" and c.target_ad == ad and cond_state.get(c.quote) != "met":
                why.append("condition_not_met")
            if c.kind == "settled_count_is_zero" and c.consequence == "hold" and c.target_ad == ad and cond_state.get(c.quote) != "met":
                why.append("held_by_condition")            # hold = keep this option's money back until its condition is resolved
        why += gate_fail.get(key, [])
        row = cap_row.get((sc, ad))
        cap = None
        block = None
        sc_cap = scopes[sc].max_spend_usd
        indivisible = bool(row) and (row[1].is_indivisible_block or (spec.block_rule is not None and spec.block_rule.partial_allowed is False
                                                                    and re.search(r"\bblock\b|\bbooking\b", row[0].reason, re.I) is not None))
        if row and indivisible:
            price = row[0].max_spend_usd
            if price != price.to_integral_value():
                why.append("block_price_not_whole_dollars")
            else:
                price = int(price)
                proj = project_block_outcomes(price, m)
                if proj.value is not None and m.marginal_rate is not None:
                    pv = proj.value if req.objective is not Objective.NET_VALUE else (proj.value * (m.unit_value - (frac(req.incentive_cost_usd) if req.incentive_cost_usd is not None else 0)) - price if m.unit_value is not None else None)
                    if pv is not None:
                        block = Block(price, pv)
                        ps = {"ad_variant_id": ad, "scope_id": sc, "block_price_usd": price, "projected_outcomes": int(proj.value), "projected_objective_value": str(pv), "status": "projected"}
                        test_gate.setdefault("_proj", []).append(ps)
                if block is None:
                    why.append("block_projection_unavailable")
        elif row:
            cap = _floor(row[0].max_spend_usd)
            if sc_cap is not None:
                cap = min(cap, _floor(sc_cap))
        elif sc_cap is not None:
            cap = _floor(sc_cap)
            notes.append(f"{ad}@{sc}: no ad-level limit row; scope cap used")
        if cap is None and block is None and not why and null_cap_policy == "budget":
            cap = req.budget_usd                      # R24: no recorded limit at any level; bounded only by the request budget
            notes.append(f"{ad}@{sc}: no scope cap and no ad-limit row recorded; bounded only by the request budget (assumption R24)")
        if cap is None and block is None and not why:
            why.append("cap_unknown")
        items[key] = Item(key, m.marginal_rate or Fraction(0), cap, block, not why, why)
    projections = test_gate.pop("_proj", [])

    groups = [CapGroup(f"scope:{sc}", frozenset(keys), _floor(scopes[sc].max_spend_usd), "db:case_scopes.max_spend_usd")
              for sc, keys in sorted(scope_members.items()) if scopes[sc].max_spend_usd is not None]
    for sc_cap in spec.shared_caps:
        chosen, sup = _pick_latest([{"effective_on": v.effective_on, "rank": SOURCE_RANK["case_text"], "value": v.amount, "source": v.quote} for v in sc_cap.versions], req.as_of)
        if chosen is None:
            notes.append(f"shared cap on {sc_cap.ads}: no version effective by as_of; not applied")
            continue
        members = frozenset(k for k in items if k[0] in sc_cap.ads)
        groups.append(CapGroup("shared:" + "+".join(sc_cap.ads), members, int(chosen["value"]), "case_text"))
        resolutions.append({"field": "shared_cap " + "+".join(sc_cap.ads), "chosen": f"{chosen['value']} effective {chosen['effective_on']}",
                            "superseded": [f"{s['value']} effective {s['effective_on']}" for s in sup], "rule": "latest effective date <= as_of supersedes earlier versions (even if numerically higher)"})
    menu_text = re.search(r"\bfixed booking options\b|\bcannot be prorated\b", req.question, re.I) is not None
    if menu_text and spec.booking_menu is None:
        # the request defines a booking menu in its text but no validated menu was extracted: never presented as a finished decision
        degraded.append("unsupported:text_booking_options")
        notes.append("the request defines fixed, non-proratable booking options in its text but no validated menu was extracted, so the plan is not final")
    max_blocks = spec.block_rule.max_blocks if spec.block_rule else None
    if spec.booking_menu is not None:
        from .menu import solve_menu
        inc = frac(req.incentive_cost_usd) if req.incentive_cost_usd is not None else Fraction(0)
        units = {k: (None if (u := unit_for(*k)) is None else u.amount - inc) for k in items}
        BLOCKING = {"condition_not_met", "held_by_condition", "extra_gate_failed", "extra_gate_pending", "extra_gate_unavailable", "below_minimum_evidence", "ineligible_scope", "cap_zero"}
        res = solve_menu(spec.booking_menu, req.budget_usd, req.objective.value, req.secondary_operator, req.secondary_limit_pct,
                         {k: it.cap for k, it in items.items()}, [(g.members, g.limit) for g in groups],
                         {k for k, it in items.items() if not (set(it.reasons) & BLOCKING)}, units)
        if "unsupported" in res:
            degraded.append("unsupported:menu_" + res["unsupported"].replace(" ", "_"))
            res = {"chosen": [], "allocations": {}, "outcomes": 0, "numerator": 0, "denominator": 0, "spend": 0, "rejected_selections": []}
        spent = res["spend"]
        sol = Solution(res["allocations"], Fraction(res["outcomes"]), "booking_menu_enumeration", True, req.budget_usd - spent,
                       {}, [], "booking_menu_choice" if res["chosen"] else "no_feasible_menu_selection",
                       notes=[f"menu selection: {', '.join(res['chosen']) or 'none'}; projected outcomes {res['outcomes']}; rollout secondary {res['numerator']}/{res['denominator']}"])
        test_gate["booking_menu"] = {"chosen": res["chosen"], "projected_outcomes": res["outcomes"], "spend_usd": spent, "secondary_numerator": res["numerator"],
                                     "secondary_denominator": res["denominator"], "alternatives_rejected": res["rejected_selections"]}
        projections.append({"kind": "booking_menu", **test_gate["booking_menu"], "status": "projected"})
    else:
        sol = solve(Problem(req.budget_usd, items, groups, max_blocks))
    if sol.optimal is False:
        degraded.append("allocation:optimality_not_guaranteed")
    if not spec.fill_supported_room:
        spec.policies.append("default: fund every fundable option best-first up to its cap (observed worked-sample behaviour)")
    return IntermediateDecision(req.case_id, req, spec, listed, all_metrics, sol, groups, conflicts, resolutions, projections, test_gate, degraded, notes, set(ev.source_ids))
