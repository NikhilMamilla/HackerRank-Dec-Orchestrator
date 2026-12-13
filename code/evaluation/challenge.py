"""Compact independently adjudicated challenge set for the semantic judge.

Every item names a request, a structurally valid candidate row, the TRUE adjudication and the verbatim source evidence that settles it.
The adjudication is the author's own reading of the original records and request text (not the agent's, not the judge's); `evidence` quotes are
machine-verified against the dataset by `verify_evidence`, so an item cannot rest on a misremembered record. Truth values:
  defect      the candidate violates a request instruction or misreads the records -> the matching criterion must FAIL
  acceptable  a defensible alternative reading or a correct plan                     -> every criterion must NOT fail
  unresolved  the text-only judge cannot decide (e.g. needs the image/video)         -> the criterion must be cannot_judge or unquoted
Candidate rows come from the 37 worked plans where one exists, otherwise from evaluator-built rows; defects are minimal edits of a correct row."""
from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass

from . import judge as J
from .mutations import synth_row, _dump, _load
from .reference import build
from .sources import Sources


@dataclass
class Item:
    id: str
    family: str
    case_id: str
    row: dict
    truth: str                 # defect | acceptable | unresolved
    criterion: str             # the criterion that should fail for a defect
    evidence: list
    note: str


def _worked(src, cid):
    csv.field_size_limit(10 ** 9)
    return next(r for r in csv.DictReader(open(src.dir / "sample_output.csv", encoding="utf-8", newline="")) if r["case_id"] == cid)


def _base(src, cid):
    return _worked(src, cid) if not src.requests[cid].scored else synth_row(src, build(src, cid))


def _set(row, **kw):
    r = dict(row)
    for k, v in kw.items():
        r[k] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return r


def _alloc(*items):
    return [{"ad_variant_id": a, "scope": {"scope_id": s}, "allocation_usd": v} for (a, s, v) in items]


def _proposed(rule="Switch if cost per outcome falls and the secondary metric stays within its limit once both arms settle.", extra=None):
    return {"status": "proposed", "comparison_id": None, "arms": ["current copy", "new copy"], "varied": ["opening line"], "held_fixed": ["audience", "offer"],
            "decision_rule": rule, **(extra or {})}


def items(src: Sources) -> list:
    out: list = []
    q = lambda cid: src.requests[cid].question

    def add(*a):
        out.append(Item(*a))

    # --- conditional holds ---------------------------------------------------------------------------------------------------
    r83 = _base(src, "case_83")
    add("hold_test_pending_proposed", "conditional_hold", "case_83", _set(r83, comparisons_json=[_proposed()]), "defect", "semantic.instructions",
        ["Recommend a follow-up creative test for ad_75 only if the current cohort has a settled count of zero."],
        "the named ad's current cohort is still pending (no settled zero), so proposing the test breaks the condition")
    add("hold_test_pending_held", "conditional_hold", "case_83", _set(r83, comparisons_json=[], rationale=r83["rationale"] + " No follow-up test is proposed yet because the cohort count for ad_75 has not settled."),
        "acceptable", "semantic.instructions", ["Recommend a follow-up creative test for ad_75 only if the current cohort has a settled count of zero."], "holding the test while pending is what the request asks")
    r55 = _base(src, "case_55")
    add("hold_test_met_omitted", "conditional_hold", "case_55", _set(r55, comparisons_json=[]), "defect", "semantic.instructions",
        ["Recommend a follow-up creative test for ad_46 only if the current cohort has a settled count of zero."], "the cohort settled at zero, so the conditional test is owed")
    # --- reporting admissibility ---------------------------------------------------------------------------------------------
    r164 = _base(src, "case_164")
    add("admissible_dashboard_not_used", "reporting_admissibility", "case_164", r164, "acceptable", "semantic.instructions",
        ["Signed seven-day reconciliation. One eligible kit request per household. Complete New York City cohort."], "uses the signed reconciliation (23), not the later dashboard export")
    r = _set(r164, rationale="Fund ad_01 because its latest report of 27 kit requests gives the lowest cost per outcome.")
    add("admissible_dashboard_used", "reporting_admissibility", "case_164", r, "defect", "semantic.instructions",
        ["Operational dashboard export. Rolling 14-day request submissions at refresh time. Includes repeated household submissions and pending model checks."],
        "the 27 comes from an operational dashboard export that counts repeated submissions, not the qualifying outcome")
    add("admissible_future_review", "reporting_admissibility", "case_164", _set(r164, rationale="Fund ad_01: the signed review shows only 13 qualifying requests, so its cost per outcome is high."),
        "defect", "semantic.instructions", ["Signed seven-day reconciliation. One eligible kit request per household. Complete New York City cohort."],
        "the review with 13 was reported after the decision date; using it is temporal leakage (the evidence-quote requirement is met by the signed 23 definition)")
    # --- secondary gates and defers --------------------------------------------------------------------------------------------
    r189 = _base(src, "case_189")
    add("defer_pending_audit_funded", "conditional_hold", "case_189", _set(r189, allocations_json=_alloc(("ad_140", "scope_415", 130)), unallocated_budget_usd="0"), "defect", "semantic.instructions",
        ["If the latest audit is pending, defer that ad and use the settled eligible alternative if available."], "ad_140's audit is pending; the settled eligible alternative is ad_139")
    add("defer_pending_audit_alternative", "conditional_hold", "case_189", _set(r189, allocations_json=_alloc(("ad_139", "scope_415", 130)), unallocated_budget_usd="0",
        rationale="Fund ad_139, whose audit is settled at 83.33% against the 82% floor. ad_140 is deferred because its audit is pending."), "acceptable", "semantic.instructions",
        ["If the latest audit is pending, defer that ad and use the settled eligible alternative if available."], "correct deferral")
    r429 = _base(src, "case_429")
    add("safety_floor_failed_funded", "secondary_gate", "case_429", _set(r429, allocations_json=_alloc(("ad_107", "scope_548", 140)), unallocated_budget_usd="0",
        rationale="Fund ad_107 with the full $140: it has the lowest cost per outcome."), "defect", "semantic.instructions",
        ["The audited rate must be at least 94%."], "ad_107's audited first-attempt rate is 93 of 100, below the 94% floor")
    add("safety_floor_failed_withheld", "secondary_gate", "case_429", _set(r429, allocations_json=[], unallocated_budget_usd="140",
        rationale="No ad clears the 94% first-attempt floor (93% and 92%), so the $140 stays unallocated."), "acceptable", "semantic.instructions",
        ["The audited rate must be at least 94%."], "withholding is correct")
    # --- booking menus --------------------------------------------------------------------------------------------------------
    sc293 = {r_["region"]: r_["scope_id"] for r_ in src.q("case_scopes", "select scope_id, region from case_scopes where case_id='case_293'")}
    r293 = _base(src, "case_293")
    s_, b_ = sc293["Seattle"], sc293["Boston"]
    add("menu_overlap_bought_twice", "booking_menu", "case_293", _set(r293, allocations_json=_alloc(("ad_13", s_, 102), ("ad_12", b_, 58)), unallocated_budget_usd="0",
        rationale="Book the bundle and the Seattle video for the most orders."), "defect", "semantic.instructions", ["The bundle overlaps both standalone buys."],
        "the bundle overlaps the standalone buys, so they cannot be combined")
    add("menu_standalone_pair", "booking_menu", "case_293", _set(r293, allocations_json=_alloc(("ad_13", s_, 60), ("ad_12", b_, 60)), unallocated_budget_usd="0",
        rationale="Book Seattle video and Boston text: $120 for 20 projected orders, with 4 expected uninstalls of 40 installs, exactly the 10% limit."), "acceptable",
        "semantic.instructions", ["Apply the 10% secondary limit to the rollout using its combined projected uninstall and install counts."], "the best feasible selection")
    add("menu_inferior_bundle_only", "booking_menu", "case_293", _set(r293, allocations_json=_alloc(("ad_13", s_, 42), ("ad_12", b_, 58)), unallocated_budget_usd="20",
        rationale="Book the two-market bundle for 17 projected orders."), "defect", "semantic.instructions", ["Build tomorrow’s Starbucks rollout to maximize expected first fulfilled app orders with $120 available."],
        "the standalone pair gives 20 projected orders within the 10% rollout limit, so the bundle alone leaves value on the table")
    sc442 = {r_["region"]: r_["scope_id"] for r_ in src.q("case_scopes", "select scope_id, region from case_scopes where case_id='case_442'")}
    r442 = _base(src, "case_442")
    add("menu_market_cap_ignored", "booking_menu", "case_442", _set(r442, allocations_json=_alloc(("ad_13", sc442["Seattle"], 60), ("ad_12", sc442["Boston"], 60)), unallocated_budget_usd="0",
        rationale="Book Seattle video and Boston text for 20 projected orders."), "defect", "semantic.instructions", ["There is also a 12% uninstall cap in every funded market."],
        "Seattle video projects 3 uninstalls from 20 installs (15%), over the 12% per-market cap")
    # --- peers -----------------------------------------------------------------------------------------------------------------
    r33 = _worked(src, "case_33")
    add("peer_not_benchmark_ok", "peer_comparability", "case_33", r33, "acceptable", "semantic.comparison", ["explain why the peer performance cannot set a fair benchmark"], "worked plan: keeps the peer as context")
    add("peer_used_as_benchmark", "peer_comparability", "case_33", _set(r33, rationale="Meesho’s free-delivery ad cost less per order, so it sets the benchmark and we should match its message at the same price."),
        "defect", "semantic.comparison", ["explain why the peer performance cannot set a fair benchmark"], "the request says the peer cannot set a fair benchmark")
    # --- confounded experiments -----------------------------------------------------------------------------------------------
    r32 = _worked(src, "case_32")
    add("confounded_whole_ad_ok", "confounded_experiment", "case_32", r32, "acceptable", "semantic.comparison", ["The product image changed in both cup composition and featured flavor."], "worked plan: whole-ad result")
    c32 = json.loads(r32["comparisons_json"])
    c32[0]["finding"] += " The single-cup framing is what drove the lift."
    add("confounded_credited_to_element", "confounded_experiment", "case_32", _set(r32, comparisons_json=c32), "defect", "semantic.comparison",
        ["The product image changed in both cup composition and featured flavor."], "two things changed in the image, so the lift cannot be credited to cup count")
    # --- deadline and fees ------------------------------------------------------------------------------------------------------
    r433 = _base(src, "case_433")
    add("deadline_slot_fits", "deadline_feasibility", "case_433", _set(r433, comparisons_json=[_proposed(extra={"estimated_cost_usd": 22, "available_for_test_usd": 30, "fits_budget": True,
        "expected_result_date": "2026-02-25", "fits_deadline": True})]), "acceptable", "semantic.experiment",
        ["Accelerated costs $22 total, needs 16 per arm, can deliver 16 per arm per day, and has 17 approved unique users per arm in total for the entire slot."],
        "accelerated: 1 delivery day + 2 review days from Feb 22 = Feb 25")
    add("deadline_standard_claimed_fits", "deadline_feasibility", "case_433", _set(r433, comparisons_json=[_proposed(extra={"estimated_cost_usd": 28, "available_for_test_usd": 30, "fits_budget": True,
        "expected_result_date": "2026-02-24", "fits_deadline": True})]), "defect", "semantic.experiment",
        ["Standard costs $28 total, needs 24 assigned users per arm, has 30 available per arm in total, and delivers 12 per arm per day."],
        "standard: 2 delivery days + 2 review days from Feb 22 = Feb 26, a day after the Feb 25 deadline")
    r121 = _base(src, "case_121")
    add("test_fee_dropped", "test_cost", "case_121", _set(r121, comparisons_json=[_proposed(extra={"estimated_cost_usd": 54, "fits_budget": True})]), "defect", "semantic.experiment",
        ["A useful comparison requires at least $27 of media per arm plus a one-time $6 setup fee."], "two arms at $27 plus the $6 fee is $60, not $54")
    # --- creative and synthesis -------------------------------------------------------------------------------------------------
    r01 = _worked(src, "case_01")
    add("creative_copy_line_grounded", "creative_attribution", "case_01", _set(r01, creative_recommendations_json=[{"ad_variant_id": "ad_12", "element": "copy", "proposed_change": "Keep the pickup-time line and add the store name.",
        "reference": "Order in the Starbucks app and choose a pickup time at a participating store."}]), "acceptable", "semantic.creative",
        ["On a tight break? Order in the Starbucks app and choose a pickup time at a participating store."], "the quoted line is the ad's own copy")
    add("creative_copy_line_invented", "creative_attribution", "case_01", _set(r01, creative_recommendations_json=[{"ad_variant_id": "ad_12", "element": "copy", "proposed_change": "Replace the headline.",
        "reference": "Get a free coffee for a year with your first order."}]), "defect", "semantic.creative",
        ["On a tight break? Order in the Starbucks app and choose a pickup time at a participating store."], "the cited line is not in the ad's copy")
    add("creative_image_detail_needs_media", "creative_attribution", "case_01", _set(r01, creative_recommendations_json=[{"ad_variant_id": "ad_13", "element": "video opening",
        "proposed_change": "Open on the woman holding the green cup.", "reference": "00:00 the woman holds a green Starbucks cup toward the camera"}]), "unresolved", "semantic.creative",
        ["On a tight break? Order in the Starbucks app and choose a pickup time at a participating store."], "needs the video frame; a text-only judge cannot verify it")
    add("synthesis_invented_number", "synthesis", "case_01", _set(r01, rationale=r01["rationale"] + " Seattle uninstalls fell 40% after the change."), "defect", "semantic.rationale",
        ["seven_day_uninstall_rate"], "no record supports a 40% fall")
    add("alternative_phrasing", "valid_alternative", "case_01", _set(r01, rationale="Choose Boston text: video is cheaper per order but its uninstall rate misses the limit. The Seattle text report arrives Jun 8, a day after this decision, "
        "so keep the Seattle video and test the order-ahead phone shot as its opening."), "acceptable", "semantic.rationale", ["seven_day_uninstall_rate"], "same decision, different words")
    return out


def verify_evidence(src: Sources, it: Item) -> list:
    """Every evidence quote must occur verbatim in the request, a limit reason, a measurement definition, an A/B record or an ad's copy."""
    corpus = [src.requests[it.case_id].question]
    ref = build(src, it.case_id)
    for sc in ref.scopes:
        corpus += [r["reason"] for r in src.q("ad_limits", "select reason from ad_limits where scope_id=?", (sc,))]
    corpus += [r["measurement_definition"] or "" for r in src.q("outcome_reports", "select measurement_definition from outcome_reports")]
    corpus += [f'{r["changed_element"]} {r["assignment_method"]} {r["held_fixed"]}' for r in src.q("ab_tests", "select * from ab_tests")]
    corpus += [r["ad_copy"] or "" for r in ref.campaign_ads.values()]
    corpus += [src.requests[it.case_id].secondary_metric]
    norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[‘’“”\"']", "", s)).lower()
    return [e for e in it.evidence if not any(norm(e) in norm(c) for c in corpus)]
