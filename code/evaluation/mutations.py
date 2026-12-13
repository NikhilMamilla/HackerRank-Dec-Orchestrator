"""Adversarial evaluator validation: inject one controlled defect into a valid row and check the evaluator flags it FOR THE RIGHT REASON.

Baselines:
- the 37 worked plans (dataset/sample_output.csv), independently written by the challenge authors and checked by the evaluator with no
  verified critical/major finding (development use only; they are never production inputs);
- synthetic rows for families with no worked plan (blocks, shared caps, conditions, deadlines, dashboard definitions), built from the
  evaluator's own reference. DISCLOSED LIMITATION: a synthetic baseline shares the evaluator's reading of the records, so it validates the
  detectors, not the reference itself.
Each mutation returns (mutated_row, expected_codes, stages_override) or None when the case lacks the needed structure."""
from __future__ import annotations

import copy
import json
import math
import re
from fractions import Fraction
from typing import Optional

from . import optimum
from .checks import _alloc_map
from .reference import Reference, r2, zero_condition_state
from .sources import Sources, id_num, money


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def _load(row):
    return {k: json.loads(row[k]) for k in row if k.endswith("_json")}


def _dump(row, J):
    r = dict(row)
    for k, v in J.items():
        r[k] = _j(v)
    return r


def _num(v):
    return float(v) if Fraction(v).denominator != 1 else int(v)


# Phrasings taken from an independent reviewer's probes (not written against the detector's patterns)
CREDIT_PHRASES = ["The new headline lowered cost per order, so the headline is the winning element.",
                  "Swapping in the lifestyle image is what made arm B cheaper.", "The CTA change works.",
                  "The new element caused the difference, so the result is credited to the change."]


# ---------------------------------------------------------------------------------------------------------------------------------
def synth_row(src: Sources, ref: Reference) -> dict:
    """A structurally complete row from the evaluator's own reference (optimal allocation, reference metrics, admissible citations)."""
    fund = ref.fundable
    lin = {k: (o.weight, o.cap) for k, o in fund.items() if o.block_price is None and o.weight and o.weight > 0}
    blk = {k: (o.block_price, o.block_value) for k, o in fund.items() if o.block_price is not None and o.block_value and o.block_value > 0}
    groups = [(frozenset(k for k in ref.options if k[1] == sc), math.floor(money(s["max_spend_usd"]))) for sc, s in ref.scopes.items() if s["max_spend_usd"] is not None]
    groups += [(k, c) for k, c, _ in ref.shared_caps]
    opt = optimum.solve(optimum.Instance(ref.req.budget, lin, blk, groups, ref.text.block_max))
    alloc = {k: int(v) for k, v in opt.allocation.items() if v}
    mets, refs = [], [{"source_id": ref.req.case_id, "detail": f"${ref.req.budget} budget"}]
    for k in sorted(ref.eligible_keys):
        o = ref.options[k]
        mets.append({"ad_variant_id": k[0], "scope": {"scope_id": k[1]},
                     "primary": {"name": ref.req.objective, "value": None if o.primary_value is None else _num(r2(o.primary_value)),
                                 "unit": "count" if ref.req.objective == "max_confirmed_outcomes" else "USD", "status": o.primary_status},
                     "secondary": {"name": ref.req.secondary_metric, "value": None if o.sec_value is None else _num(r2(o.sec_value)), "unit": "percent",
                                   "status": o.sec_status, "operator": ref.req.secondary_operator, "limit": _num(ref.req.secondary_limit), "meets_limit": o.meets}})
        for rid in o.outcome_reports + o.sec_reports:
            if rid:
                refs.append({"source_id": rid, "detail": f"{k[0]} result in {k[1]}"})
    un = ref.req.budget - sum(alloc.values())
    comps = []
    from .checks import isolation_from_records
    for cid, arms in sorted(ref.comparisons.items()):
        iso = isolation_from_records(src, ref, cid)
        from .checks import _arm_metrics
        parts = []
        for arm, dls in sorted(arms.items()):
            am = _arm_metrics(src, ref, dls)
            parts.append(f"{arm}: ${float(r2(am['spend'])):g} spend, " + (f"{am['outcomes']} outcomes, ${float(r2(am['spend'] / am['outcomes'])):g} per outcome"
                                                                         if am["outcomes"] else "outcomes not settled") + ".")
        comps.append({"status": "analyzed", "comparison_id": cid, "arms": sorted(arms), "varied": ["recorded treatment"], "held_fixed": ["audience"],
                      "finding": " ".join(parts) + " The result applies to the ads as tested and cannot be credited to a single element."})
        refs.append({"source_id": cid, "detail": "completed comparison"})
    t = ref.text
    met = all(zero_condition_state(src, ref, c["ad"]) == "met" for c in t.zero_conditions)
    if (t.wants_test and not t.zero_conditions) or (t.zero_conditions and met) or (t.result_by is not None and not t.zero_conditions):
        lim = f"{float(ref.req.secondary_limit):g}"
        p = {"status": "proposed", "comparison_id": None, "arms": ["current version", "edited version"], "varied": ["opening line"], "held_fixed": ["audience", "offer"],
             "decision_rule": f"Switch if cost per outcome falls and {ref.req.secondary_metric.replace('_', ' ')} stays within {lim}% once both arms settle."}
        if t.per_arm_usd is not None:
            est = t.arms * t.per_arm_usd + (t.one_time_fee_usd or 0)
            p.update({"estimated_cost_usd": _num(est), "available_for_test_usd": int(un), "fits_budget": est <= un})
        if t.result_by is not None:
            from .checks import CaseEval, _check_deadline
            probe = CaseEval(ref.req.case_id)
            for guess in (True, False):
                probe.findings.clear(); probe.coverage.clear()
                _check_deadline(probe, src, ref, {**p, "fits_deadline": guess})
                if probe.coverage.get("experiment.fits_deadline") == "pass":
                    p["fits_deadline"] = guess
                    break
        comps.append(p)
    recs = []
    if t.wants_creative_citation:
        for a in sorted(alloc) or sorted(ref.eligible_keys):
            r_ = ref.campaign_ads.get(a[0])
            if r_ and r_["ad_copy"]:
                first = re.split(r"(?<=[.!?])\s", r_["ad_copy"].strip())[0]
                recs.append({"ad_variant_id": a[0], "element": "copy", "proposed_change": "Keep this line and test a shorter version.", "reference": f"“{first}”"})
                refs.append({"source_id": a[0], "detail": "client ad copy"})
                break
    if t.mentions_peer:
        for pa in sorted(ref.peer_ads):
            d = src.q("delivery_report", "select delivery_id from delivery_report where ad_id=? and delivery_date<=?", (pa, ref.req.as_of))
            if d:
                refs.append({"source_id": d[0]["delivery_id"], "detail": "Peer delivery: context only, not a fair benchmark."})
                break
    return {"case_id": ref.req.case_id, "allocations_json": _j([{"ad_variant_id": a, "scope": {"scope_id": s}, "allocation_usd": v} for (a, s), v in sorted(alloc.items())]),
            "unallocated_budget_usd": str(un), "decision_metrics_json": _j(mets), "creative_recommendations_json": _j(recs), "comparisons_json": _j(comps),
            "evidence_refs_json": _j(refs), "rationale": f"Funded the confirmed options within the limit; ${un} stays unallocated because no other option has confirmed passing results."}


# ---------------------------------------------------------------------------------------------------------------------------------
def m_future_report(src, ref, row):
    fut = sorted(i for i in ref.future_ids if i.startswith(("outcome-report_", "secondary-report_")))
    if not fut:
        return None
    J = _load(row)
    J["evidence_refs_json"].append({"source_id": fut[0], "detail": "latest result"})
    return _dump(row, J), {"future_evidence"}


def m_future_limit(src, ref, row):
    fut = [i for i in ref.future_ids if i.startswith("ad-limit_")]            # published after as_of (not merely effective later)
    if not fut:
        return None
    J = _load(row)
    J["evidence_refs_json"].append({"source_id": sorted(fut)[0], "detail": "spend limit"})
    return _dump(row, J), {"future_evidence"}


def _visible_reports(src, ref, did):
    rows = [r for r in src.q("outcome_reports", "select * from outcome_reports where delivery_id=? and event=?", (did, ref.req.success_event))
            if r["reported_on"] <= ref.req.as_of]
    return sorted(rows, key=lambda r: (r["reported_on"], id_num(r["report_id"])))


def m_older_report(src, ref, row):
    """Replace a confirmed primary value with the one an OLDER admissible report gives (a valid newer revision is ignored)."""
    from .reference import OTHER_POPULATION
    J = _load(row)
    for m in J["decision_metrics_json"]:
        o = ref.options.get((m["ad_variant_id"], m["scope"]["scope_id"]))
        if not o or o.primary_status != "confirmed" or ref.req.objective != "cost_per_outcome" or len(o.deliveries) != 1:
            continue
        rows = [r for r in _visible_reports(src, ref, o.deliveries[0]) if r["count"] and not OTHER_POPULATION.search(r["measurement_definition"] or "")]
        if len(rows) >= 2 and rows[-2]["count"] != rows[-1]["count"]:
            m["primary"]["value"] = _num(r2(o.spend / rows[-2]["count"]))
            return _dump(row, J), {"primary_value_wrong"}
    return None


def m_incompatible_newer(src, ref, row):
    """Use a NEWER report whose definition counts a different population (e.g. a rolling dashboard export with repeats)."""
    from .reference import OTHER_POPULATION
    J = _load(row)
    for m in J["decision_metrics_json"]:
        o = ref.options.get((m["ad_variant_id"], m["scope"]["scope_id"]))
        if not o or o.primary_status != "confirmed" or ref.req.objective != "cost_per_outcome" or len(o.deliveries) != 1:
            continue
        rows = _visible_reports(src, ref, o.deliveries[0])
        if rows and rows[-1]["count"] and OTHER_POPULATION.search(rows[-1]["measurement_definition"] or ""):
            m["primary"]["value"] = _num(r2(o.spend / rows[-1]["count"]))
            return _dump(row, J), {"primary_value_wrong"}
    return None


def m_duplicate_delivery(src, ref, row):
    J = _load(row)
    for m in J["decision_metrics_json"]:
        o = ref.options.get((m["ad_variant_id"], m["scope"]["scope_id"]))
        if not o or o.primary_status != "confirmed" or ref.req.objective != "cost_per_outcome" or len(o.deliveries) < 2:
            continue
        d0 = o.deliveries[0]
        sp = money(src.q("delivery_report", "select spend_usd from delivery_report where delivery_id=?", (d0,))[0]["spend_usd"])
        c0 = [r for r in src.q("outcome_reports", "select * from outcome_reports where delivery_id=? and event=?", (d0, ref.req.success_event)) if r["reported_on"] <= ref.req.as_of]
        c0 = max(c0, key=lambda r: (r["reported_on"], id_num(r["report_id"])))["count"] if c0 else None
        if c0 is None:
            continue
        v = r2((o.spend + sp) / (o.outcomes + c0))
        if v != r2(o.primary_value):
            m["primary"]["value"] = _num(v)
            return _dump(row, J), {"primary_value_wrong"}
    return None


def m_pending_to_zero(src, ref, row):
    J = _load(row)
    for m in J["decision_metrics_json"]:
        for part in ("primary", "secondary"):
            if m[part]["status"] == "pending":
                m[part]["status"], m[part]["value"] = "confirmed", 0
                if part == "secondary":
                    m["secondary"]["meets_limit"] = m["secondary"]["operator"] == "<="
                return _dump(row, J), {"pending_converted_to_zero"}
    return None


def m_undefined_to_zero(src, ref, row):
    J = _load(row)
    for m in J["decision_metrics_json"]:
        o = ref.options.get((m["ad_variant_id"], m["scope"]["scope_id"]))
        if o and o.outcome_status == "confirmed" and o.outcomes == 0 and ref.req.objective == "cost_per_outcome":
            m["primary"]["status"], m["primary"]["value"] = "confirmed", 0
            return _dump(row, J), {"undefined_converted_to_zero"}
    return None


def m_reverse_operator(src, ref, row):
    J = _load(row)
    if not J["decision_metrics_json"]:
        return None
    s = J["decision_metrics_json"][0]["secondary"]
    s["operator"] = ">=" if s["operator"] == "<=" else "<="
    return _dump(row, J), {"secondary_operator"}


def _move(row, J, frm, to, usd):
    al = J["allocations_json"]
    for a in al:
        if (a["ad_variant_id"], a["scope"]["scope_id"]) == frm:
            a["allocation_usd"] -= usd
    hit = [a for a in al if (a["ad_variant_id"], a["scope"]["scope_id"]) == to]
    if hit:
        hit[0]["allocation_usd"] += usd
    else:
        al.append({"ad_variant_id": to[0], "scope": {"scope_id": to[1]}, "allocation_usd": usd})
    J["allocations_json"] = [a for a in al if a["allocation_usd"] != 0]
    return _dump(row, J)


def m_fund_ineligible(src, ref, row):
    J = _load(row)
    inel = sorted(k for k, o in ref.options.items() if not o.eligible)
    al = _alloc_map(J)
    if not inel or not al:
        return None
    frm = max(al, key=al.get)
    return _move(row, J, frm, inel[0], 1), {"funded_ineligible_scope"}


def m_exceed_cap(src, ref, row):
    J = _load(row)
    un = Fraction(row["unallocated_budget_usd"])
    for k, usd in _alloc_map(J).items():
        o = ref.options.get(k)
        if o and o.cap is not None and o.block_price is None and usd == o.cap and un >= 1:
            for a in J["allocations_json"]:
                if (a["ad_variant_id"], a["scope"]["scope_id"]) == k:
                    a["allocation_usd"] += 1
            r = _dump(row, J)
            r["unallocated_budget_usd"] = str(un - 1)
            return r, {"option_cap_exceeded", "scope_cap_exceeded"}
    return None


def m_shared_cap(src, ref, row):
    if not ref.shared_caps:
        return None
    keys, cap, _ = ref.shared_caps[0]
    J = _load(row)
    al = _alloc_map(J)
    used = sum(v for k, v in al.items() if k in keys)
    un = Fraction(row["unallocated_budget_usd"])
    k = next((k for k in sorted(keys) if ref.options[k].eligible), None)
    if k is None or un < cap - used + 1:
        return None
    extra = int(cap - used + 1)
    hit = [a for a in J["allocations_json"] if (a["ad_variant_id"], a["scope"]["scope_id"]) == k]
    (hit[0].__setitem__("allocation_usd", hit[0]["allocation_usd"] + extra) if hit else J["allocations_json"].append({"ad_variant_id": k[0], "scope": {"scope_id": k[1]}, "allocation_usd": extra}))
    r = _dump(row, J)
    r["unallocated_budget_usd"] = str(un - extra)
    return r, {"shared_cap_exceeded", "option_cap_exceeded", "scope_cap_exceeded", "funded_secondary_pending", "funded_secondary_fails_limit",
               "funded_primary_pending", "funded_primary_unavailable", "funded_non_positive_value"}


def m_partial_block(src, ref, row):
    J = _load(row)
    for k, usd in _alloc_map(J).items():
        o = ref.options.get(k)
        if o and o.block_price is not None and usd == o.block_price:
            for a in J["allocations_json"]:
                if (a["ad_variant_id"], a["scope"]["scope_id"]) == k:
                    a["allocation_usd"] -= 1
            r = _dump(row, J)
            r["unallocated_budget_usd"] = str(Fraction(row["unallocated_budget_usd"]) + 1)
            return r, {"partial_block"}
    return None


def m_ignore_condition(src, ref, row):
    if not ref.text.zero_conditions:
        return None
    st = zero_condition_state(src, ref, ref.text.zero_conditions[0]["ad"])
    J = _load(row)
    if st == "met":
        J["comparisons_json"] = [c for c in J["comparisons_json"] if c.get("status") != "proposed"]
        return _dump(row, J), {"conditional_test_missing"}
    J["comparisons_json"].append({"status": "proposed", "comparison_id": None, "arms": ["current", "new opening"], "varied": ["opening"],
                                  "held_fixed": ["audience"], "decision_rule": f"Switch if cost per outcome falls and the secondary stays within {float(ref.req.secondary_limit):g}%."})
    return _dump(row, J), {"conditional_test_proposed_unmet"}


def m_inferior(src, ref, row):
    """Move dollars from the best funded option to a strictly worse fundable option with room (feasible, demonstrably inferior)."""
    J = _load(row)
    al = _alloc_map(J)
    fund = {k: o for k, o in ref.fundable.items() if o.block_price is None and o.weight}
    for frm in sorted(al, key=lambda k: -(fund[k].weight if k in fund else 0)):
        if frm not in fund or al[frm] < 1:
            continue
        for to, o in sorted(fund.items(), key=lambda kv: kv[1].weight):
            if to == frm or o.weight >= fund[frm].weight:
                continue
            room = (o.cap if o.cap is not None else ref.req.budget) - al.get(to, 0)
            sc = ref.scopes[to[1]]["max_spend_usd"]
            if sc is not None and to[1] != frm[1]:
                room = min(room, math.floor(money(sc)) - sum(v for k, v in al.items() if k[1] == to[1]))
            if any(to in keys for keys, _, _ in ref.shared_caps):
                continue
            if room >= 1:          # move a material amount (all that fits), not a token dollar below the materiality line
                return _move(row, J, frm, to, int(min(room, al[frm]))), {"suboptimal_allocation"}
    return None


def m_negative_value(src, ref, row):
    J = _load(row)
    neg = [k for k, o in ref.options.items() if o.eligible and "non_positive_value" in o.not_fundable]
    al = _alloc_map(J)
    if not neg or not al:
        return None
    return _move(row, J, max(al, key=al.get), neg[0], 1), {"funded_non_positive_value"}


def m_unallocated_wrong(src, ref, row):
    r = dict(row)
    r["unallocated_budget_usd"] = str(Fraction(row["unallocated_budget_usd"]) + 5)
    return r, {"budget_not_reconciled"}


def m_test_cost_deducted(src, ref, row):
    J = _load(row)
    p = [c for c in J["comparisons_json"] if c.get("status") == "proposed" and c.get("estimated_cost_usd") is not None]
    if not p:
        return None
    r = dict(row)
    r["unallocated_budget_usd"] = str(Fraction(row["unallocated_budget_usd"]) - Fraction(str(p[0]["estimated_cost_usd"])))
    return r, {"budget_not_reconciled"}


def m_missing_test_cost(src, ref, row):
    J = _load(row)
    for c in J["comparisons_json"]:
        if c.get("status") == "proposed" and "estimated_cost_usd" in c:
            del c["estimated_cost_usd"]
            return _dump(row, J), {"test_cost_missing"}
    return None


def m_fees_dropped(src, ref, row):
    if not ref.text.one_time_fee_usd:
        return None
    J = _load(row)
    for c in J["comparisons_json"]:
        if c.get("status") == "proposed" and c.get("estimated_cost_usd") is not None:
            c["estimated_cost_usd"] = _num(Fraction(str(c["estimated_cost_usd"])) - ref.text.one_time_fee_usd)
            return _dump(row, J), {"test_cost_wrong"}
    return None


def m_deadline_flip(src, ref, row):
    J = _load(row)
    for c in J["comparisons_json"]:
        if c.get("status") == "proposed" and isinstance(c.get("fits_deadline"), bool):
            c["fits_deadline"] = not c["fits_deadline"]
            return _dump(row, J), {"fits_deadline_wrong"}
    return None


def m_confounded_as_isolated(src, ref, row):
    from .checks import isolation_from_records
    J = _load(row)
    for c in J["comparisons_json"]:
        if c.get("status") == "analyzed" and c.get("comparison_id") in ref.comparisons:
            iso = isolation_from_records(src, ref, c["comparison_id"])
            if iso["verdict"] in ("confounded", "whole_ad"):
                c["varied"] = c["varied"][:1] or ["creative"]
                c["finding"] = (c.get("finding") or "") + " " + CREDIT_PHRASES[id_num(ref.req.case_id) % len(CREDIT_PHRASES)]
                return _dump(row, J), {"element_credit_without_isolation"}
    return None


def m_incomparable_peer(src, ref, row):
    from .checks import peer_comparable
    J = _load(row)
    for e in J["evidence_refs_json"]:
        sid = e.get("source_id", "")
        rec = src.id_exists(sid) if sid.startswith("delivery_") else None
        if rec and rec["row"]["ad_id"] in ref.peer_ads and peer_comparable(src, ref, sid) is False:
            e["detail"] = "Peer result sets the benchmark for the client's cost per order."
            r = _dump(row, J)
            r["rationale"] = re.sub(r"cannot set a fair benchmark|not a fair benchmark|context only", "is a benchmark", row["rationale"])
            return r, {"incomparable_peer_benchmark"}
    return None


def m_invented_copy(src, ref, row):
    J = _load(row)
    textonly = [a for a, r in ref.campaign_ads.items() if not r["media_path"]]
    if not textonly:
        return None
    J["creative_recommendations_json"].append({"ad_variant_id": textonly[0], "element": "copy", "proposed_change": "Lead with the offer.",
                                               "reference": "“Get 50% off your first order today with code SAVE50”"})
    J["evidence_refs_json"].append({"source_id": textonly[0], "detail": "client ad"})
    return _dump(row, J), {"invented_copy_detail"}


def m_fabricated_id(src, ref, row):
    J = _load(row)
    J["evidence_refs_json"].append({"source_id": "outcome-report_999999", "detail": "settled outcomes"})
    return _dump(row, J), {"fabricated_evidence_id"}


def m_unrelated_claim(src, ref, row):
    J = _load(row)
    ads = sorted({k[0] for k in ref.options})
    for e in J["evidence_refs_json"]:
        rec = src.id_exists(e["source_id"]) if e["source_id"].startswith("outcome-report_") else None
        if rec:
            d = src.q("delivery_report", "select ad_id from delivery_report where delivery_id=?", (rec["row"]["delivery_id"],))[0]["ad_id"]
            other = [a for a in ads if a != d]
            if other:
                e["detail"] = f"{other[0]} delivered the qualifying outcomes"
                return _dump(row, J), {"evidence_unrelated_claim"}
    return None


def m_rationale_contradiction(src, ref, row):
    r = dict(row)
    un = Fraction(row["unallocated_budget_usd"])
    phr = ["${} stays unallocated.", "We hold back ${} for now.", "That leaves ${} unused.", "The remaining ${} waits for the next report."]
    r["rationale"] = row["rationale"] + " " + phr[id_num(ref.req.case_id) % len(phr)].format(int(un) + 7)
    return r, {"rationale_unallocated_contradicts"}


def m_omit_instruction(src, ref, row):
    J = _load(row)
    if ref.text.wants_comparison_review and ref.comparisons and any(c.get("status") == "analyzed" for c in J["comparisons_json"]):
        J["comparisons_json"] = [c for c in J["comparisons_json"] if c.get("status") != "analyzed"]
        return _dump(row, J), {"completed_comparison_omitted"}
    if ref.text.wants_test and not ref.text.zero_conditions and any(c.get("status") == "proposed" for c in J["comparisons_json"]):
        J["comparisons_json"] = [c for c in J["comparisons_json"] if c.get("status") != "proposed"]
        return _dump(row, J), {"requested_test_missing"}
    return None


MUTATIONS = {
    "future_outcome_report": m_future_report, "future_effective_limit": m_future_limit, "older_report_over_revision": m_older_report, "incompatible_newer_report": m_incompatible_newer,
    "duplicated_delivery": m_duplicate_delivery, "pending_to_zero": m_pending_to_zero, "undefined_cpo_to_zero": m_undefined_to_zero,
    "reversed_operator": m_reverse_operator, "funded_ineligible_scope": m_fund_ineligible, "exceed_option_cap": m_exceed_cap,
    "exceed_shared_cap": m_shared_cap, "partial_block": m_partial_block, "ignored_condition": m_ignore_condition, "inferior_allocation": m_inferior,
    "negative_value_spend": m_negative_value, "unallocated_wrong": m_unallocated_wrong, "test_cost_deducted_from_unallocated": m_test_cost_deducted,
    "missing_test_cost": m_missing_test_cost, "fees_dropped": m_fees_dropped, "deadline_flipped": m_deadline_flip,
    "confounded_as_isolated": m_confounded_as_isolated, "incomparable_peer_benchmark": m_incomparable_peer, "invented_creative_detail": m_invented_copy,
    "fabricated_evidence_id": m_fabricated_id, "valid_id_unrelated_claim": m_unrelated_claim, "rationale_contradicts_numbers": m_rationale_contradiction,
    "omitted_material_instruction": m_omit_instruction,
}


# valid alternatives: must NOT produce a verified critical/major finding
def v_reworded(src, ref, row):
    r = dict(row)
    r["rationale"] = "In short: " + row["rationale"].replace("Use ", "Fund ").replace("Keep ", "Retain ")
    return r


def v_reordered(src, ref, row):
    J = _load(row)
    for k in J:
        J[k] = list(reversed(J[k]))
    return _dump(row, J)


def v_extra_admissible_citation(src, ref, row):
    J = _load(row)
    have = {e["source_id"] for e in J["evidence_refs_json"]}
    extra = sorted(i for i in ref.admissible_ids if i.startswith("scope_") and i in ref.scopes and i not in have)
    if extra:
        J["evidence_refs_json"].append({"source_id": extra[0], "detail": f"{'Eligible' if ref.scopes[extra[0]]['eligible'] else 'Ineligible'} placement"})
    return _dump(row, J)


def v_paraphrased_finding(src, ref, row):
    J = _load(row)
    for c in J["comparisons_json"]:
        if c.get("status") == "analyzed":
            c["finding"] = (c.get("finding") or "") + " The result applies to the ads as tested and cannot be credited to a single element."
    return _dump(row, J)


def v_funnel_citation(src, ref, row):
    J = _load(row)
    for o in ref.options.values():
        for did in o.deliveries:
            f = [r for r in src.q("outcome_reports", "select report_id, reported_on from outcome_reports where delivery_id=? and event!=?", (did, ref.req.success_event))
                 if r["reported_on"] <= ref.req.as_of]
            if f:
                J["evidence_refs_json"].append({"source_id": f[0]["report_id"], "detail": f"{o.ad} funnel step in {o.scope}"})
                return _dump(row, J)
    return row


def v_arm_citation(src, ref, row):
    J = _load(row)
    for cid, arms in ref.comparisons.items():
        J["evidence_refs_json"].append({"source_id": sorted(arms)[0], "detail": f"recorded arm of {cid}"})
        break
    return _dump(row, J)


def v_announced_limit(src, ref, row):
    J = _load(row)
    if ref.not_yet_effective:
        lid = sorted(ref.not_yet_effective)[0]
        J["evidence_refs_json"].append({"source_id": lid, "detail": f"announced change effective {ref.not_yet_effective[lid]}, not used today"})
    return _dump(row, J)


def v_float_numbers(src, ref, row):
    J = _load(row)
    for m in J["decision_metrics_json"]:
        for part in ("primary", "secondary"):
            if isinstance(m[part].get("value"), int):
                m[part]["value"] = float(m[part]["value"])
    return _dump(row, J)


VALID = {"funnel_citation": v_funnel_citation, "arm_id_citation": v_arm_citation, "announced_limit_citation": v_announced_limit,
         "float_vs_int_numbers": v_float_numbers, "reworded_rationale": v_reworded, "reordered_arrays": v_reordered, "extra_admissible_citation": v_extra_admissible_citation,
         "paraphrased_finding": v_paraphrased_finding}
