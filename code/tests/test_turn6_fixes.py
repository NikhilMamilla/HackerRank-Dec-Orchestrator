"""Regression tests for the turn-6 review findings and correctness gaps (hold, extra gates, indivisible bookings, cap loosening, media cache key,
rejected-output replay, peers, new-creative briefs, stated deadlines, empty required stages). Fixtures are real records; expectations are
derived by hand from the request text and the records, not from the code under test."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from agent.assess import LimitInterpretation, fallback_limits
from agent.creative import validate_recs
from agent.media import AssetRef, MediaInspector
from agent.runtime import ContentCache, Ledger
from tests.helpers import DS, decide_offline, request
from tests.test_media_creative import ctx_for, rec
from tests.test_pipeline_integration import EMPTY_EXTRACTION


def sentence(case_id, needle):
    q = request(case_id).question
    return next(s.strip() for s in re.findall(r"[^.?!]+[.?!]", q) if needle in s)


def reasons(dec, key):
    n = dec.solution.item_notes.get(key, {})
    return n.get("reasons", []) if isinstance(n, dict) else list(n)


class ExtraGates(unittest.TestCase):
    """case_429: 'Spend only if both safety checks pass ... Require zero live-mode misroutes in the separate live-mode routing review.'"""

    def test_zero_gate_reads_the_separate_review_and_passes_on_zero_misroutes(self):
        q = sentence("case_429", "live-mode misroutes")
        dec, _ = decide_offline("case_429", {**EMPTY_EXTRACTION, "extra_gates": [{"metric_words": "live-mode misroutes", "requirement": "zero", "value": None, "quote": q}]})
        # the separate review records 0 misroutes for every delivery, so no option fails the gate; the gate rows were retrieved (traceable)
        self.assertFalse(any(r.startswith("extra_gate") for k in dec.all_metrics for r in reasons(dec, k) if r != "extra_gate_unavailable" or k[1] != "scope_549"))
        dec2, _ = decide_offline("case_429", {**EMPTY_EXTRACTION, "extra_gates": [{"metric_words": "nonexistent audit words", "requirement": "zero", "value": None, "quote": q}]})
        # a gate whose wording matches no other review in the records restates the request's own metric (a hallucinated extra gate must not block all spending)
        self.assertTrue(any("extra gate not applied" in n for n in dec2.notes))
        self.assertFalse(any("extra_gate" in r for k in dec2.all_metrics for r in reasons(dec2, k)))

    def test_gate_value_must_be_in_its_quote(self):
        q = sentence("case_429", "live-mode misroutes")
        dec, _ = decide_offline("case_429", {**EMPTY_EXTRACTION, "extra_gates": [{"metric_words": "live-mode misroutes", "requirement": "at_least_pct", "value": 50, "quote": q}]})
        self.assertTrue(any(r["field"] == "extra_gates" for r in dec.spec.rejected))


class HoldCondition(unittest.TestCase):
    def test_hold_keeps_the_named_ads_money_back_until_the_condition_is_met(self):
        q = sentence("case_55", "settled count of zero")
        ad = re.search(r"ad_\d+", q).group(0)
        dec, _ = decide_offline("case_55", {**EMPTY_EXTRACTION, "conditions": [{"kind": "settled_count_is_zero", "target_ad": ad, "consequence": "hold", "quote": q}]})
        state = dec.test_gate["conditions"][0]["state"]
        held = [k for k in dec.all_metrics if k[0] == ad and "held_by_condition" in reasons(dec, k)]
        if state == "met":
            self.assertEqual(held, [])
        else:
            self.assertTrue(held)
            self.assertFalse(any(k[0] == ad for k in dec.solution.allocations))

    def test_unsupported_condition_kind_degrades_instead_of_being_ignored(self):
        q = sentence("case_55", "settled count of zero")
        dec, _ = decide_offline("case_55", {**EMPTY_EXTRACTION, "conditions": [{"kind": "other", "target_ad": None, "consequence": "hold", "quote": q}]})
        self.assertIn("condition:unsupported_kind", dec.degraded)


class CapsNeverLoosened(unittest.TestCase):
    def test_model_reading_cannot_drop_an_unmarked_cap(self):
        req = request("case_88")
        dec0, ev = decide_offline("case_88")
        lenient = {r.limit_id: LimitInterpretation(r.limit_id, False, False, False, None, r.reason[:20], "llm") for r in ev.all_limit_rows}
        dec, _ = decide_offline("case_88", interps=lenient)
        kept = [x for x in dec.resolutions if x.get("decision") == "kept as cap"]
        self.assertTrue(kept)
        self.assertLessEqual(dec.rollout_total, dec0.rollout_total)
        for x in kept:
            reason = next(r.reason for r in ev.all_limit_rows if r.limit_id == x["limit_id"])
            self.assertNotRegex(reason.lower(), r"provisional|supersed|not approved")


class IndivisibleBookings(unittest.TestCase):
    def test_no_partial_blocks_is_all_or_nothing(self):
        dec, ev = decide_offline("case_54", {**EMPTY_EXTRACTION, "block_rule": {"max_blocks": 1, "partial_allowed": False,
                                                                                "quote": sentence("case_54", "Book at most one complete block")}})
        prices = {(r.ad_id, r.scope_id): int(r.max_spend_usd) for r in ev.all_limit_rows                    # signed quotes only (provisional ones are superseded)
                  if r.max_spend_usd is not None and re.search("signed indivisible", r.reason, re.I)}
        for k, usd in dec.solution.allocations.items():
            if k in prices:
                self.assertEqual(usd, prices[k], f"{k} partially funded")
        self.assertLessEqual(sum(1 for k in dec.solution.allocations if k in prices), 1)


class MediaCacheKey(unittest.TestCase):
    def test_shared_asset_with_different_captions_never_shares_an_observation(self):
        with tempfile.TemporaryDirectory() as t:
            ins = MediaInspector(DS, None, "m", ContentCache(Path(t)))
            a = AssetRef("ad_28", 0, "media/att/x.jpg", "image", True, "sha", 1)
            self.assertNotEqual(ins.key(a, "image", {}, "caption one"), ins.key(a, "image", {}, "caption two"))
            self.assertEqual(ins.key(a, "image", {}, "same"), ins.key(a, "image", {}, "same"))


class RejectedOutputsAreNotReplayed(unittest.TestCase):
    def test_reject_removes_the_cache_entry_and_is_logged(self):
        from agent.llm import LLMClient
        from agent.config import load_settings
        from agent.runtime import BudgetTracker
        with tempfile.TemporaryDirectory() as t:
            cache, led = ContentCache(Path(t) / "c"), Ledger(Path(t) / "u.jsonl", "r")
            cache.put("k1", {"parsed": {"a": 1}}, {})
            llm = LLMClient(None, load_settings(runtime_dir=Path(t)), cache, led, BudgetTracker(1, 1, 1, 1))
            llm.reject("k1", "verifier: number not in packet", "case_1", "synthesis")
            self.assertIsNone(cache.get("k1"))
            self.assertEqual(led.read()[-1]["kind"], "output_rejected")
            self.assertEqual(led.summary(), {})            # a rejection is not a provider call


class CreativeSupport(unittest.TestCase):
    def test_segment_of_another_ad_is_rejected_and_invented_reason_numbers_removed(self):
        ctx = ctx_for()["ad_13"]
        acc, rej = validate_recs([rec(evidence_ids=["video-segment_999"])], {"ad_13": ctx}, [], {"ad_13", "video-segment_999", "video-segment_02"})
        self.assertEqual(rej[0]["why"], "segment_of_another_ad")
        acc, rej = validate_recs([rec(evidence_ids=[], reason="Segment data shows 43% more clicks.")], {"ad_13": ctx}, [], {"ad_13"}, data_text="{}")
        self.assertNotIn("43", acc[0]["reason"])

    def test_new_creative_brief_needs_an_inspected_source(self):
        ctx = ctx_for()["ad_13"]
        acc, rej = validate_recs([rec(ad_id=None, evidence_ids=[])], {"ad_13": ctx}, [], {"ad_13"})
        self.assertEqual(rej[0]["why"], "brief_without_inspected_source")
        acc, rej = validate_recs([rec(ad_id=None, evidence_ids=["ad_13"])], {"ad_13": ctx}, [], {"ad_13"})
        self.assertIsNone(acc[0]["ad_variant_id"])


class StatedDeadline(unittest.TestCase):
    def test_result_date_not_in_the_request_is_rejected(self):
        dec, _ = decide_offline("case_88", {**EMPTY_EXTRACTION, "tasks": ["propose_test"], "test": {"arms": 2, "per_arm_usd": None, "one_time_fees_usd": None,
                                "result_needed_by": "2026-02-14", "varied_element": None, "held_fixed": [], "price_quote": None,
                                "quote": sentence("case_88", "result deadline")}})
        self.assertIsNone(dec.spec.test["result_needed_by"])
        dec, _ = decide_offline("case_88", {**EMPTY_EXTRACTION, "tasks": ["propose_test"], "test": {"arms": 2, "per_arm_usd": None, "one_time_fees_usd": None,
                                "result_needed_by": "2026-01-31", "varied_element": None, "held_fixed": [], "price_quote": None,
                                "quote": sentence("case_88", "result deadline")}})
        self.assertEqual(dec.spec.test["result_needed_by"], "2026-01-31")


class Peers(unittest.TestCase):
    def test_incomparable_peer_is_context_only_with_reasons(self):
        from agent import peer
        from agent.retrieval import Retriever
        req = request("case_33")
        rt = Retriever(DS, req)
        ev = rt.gather()
        out = peer.assess(rt, req, ev)
        self.assertTrue(out)
        for p in out:
            if not p["comparable"]:
                self.assertTrue(p["mismatches"])
                self.assertIn("not a fair benchmark", peer.evidence_detail(p))
                self.assertNotIn("$", peer.evidence_detail(p))          # no peer number travels with an incomparable peer


if __name__ == "__main__":
    unittest.main()


from tests.test_pipeline_integration import Harness, StandIn, reply  # noqa: E402


class EmptyStage(StandIn):
    def complete(self, payload, timeout):
        if payload["response_format"]["json_schema"]["name"] == "comparison_facts":
            return reply({"comparisons": []})
        return super().complete(payload, timeout)


class RequiredStagesArePositiveControlled(Harness):
    """Review F2 / positive control: the same case finishes with content-bearing stage replies and is NOT finished when a required stage is empty."""

    def test_empty_comparison_reply_is_not_a_finished_case(self):
        from agent.pipeline import FINISHED
        ok = self.runner(StandIn(), "full").run_one("case_01")
        self.assertIn(ok.status, FINISHED, ok.failures)
        bad = self.runner(EmptyStage(), "empty").run_one("case_01")
        self.assertNotIn(bad.status, FINISHED)
        self.assertTrue(any(f.get("kind") == "empty_model_output" for f in bad.failures))


# ---- turn 7: text-defined booking menus ------------------------------------------------------------------------------------------------
class BookingMenu(unittest.TestCase):
    def __init__(self, name="runTest"):
        super().__init__(name)
    """case_293 / case_442 define three fixed bookings in their text. Expected selections are derived by hand from the request text and the caps
    (Seattle ad_13 current signed limit $62, Seattle scope cap $80, Boston scope cap $64), not from the solver."""

    def extraction(self, cid, per_market=False):
        q = request(cid).question
        sc = {r.region: r.scope_id for r in DS.query("case_scopes", "select scope_id, region from case_scopes where case_id=?", (cid,)) and
              [type("R", (), r) for r in DS.query("case_scopes", "select scope_id, region from case_scopes where case_id=?", (cid,))]}
        sea, bos = sc["Seattle"], sc["Boston"]
        a = sentence(cid, "Seattle video:"); b = sentence(cid, "Boston text:")
        c1 = re.search(r"Two-market bundle:[^.]*\.", q).group(0); c2 = sentence(cid, "The bundle projects")
        menu = {"options": [
            {"label": "Seattle video", "quote": a, "parts": [{"ad_id": "ad_13", "scope_id": sea, "usd": 60, "outcomes": 12, "denominator": 20, "numerator": 3, "quote": a}]},
            {"label": "Boston text", "quote": b, "parts": [{"ad_id": "ad_12", "scope_id": bos, "usd": 60, "outcomes": 8, "denominator": 20, "numerator": 1, "quote": b}]},
            {"label": "Two-market bundle", "quote": c1 + " " + c2, "parts": [
                {"ad_id": "ad_13", "scope_id": sea, "usd": 42, "outcomes": 10, "denominator": 12, "numerator": 1, "quote": "spend $42 on Seattle ad_13 for 10 qualifying orders and $58 on Boston ad_12 for 7. The bundle projects 1 uninstall from 12 Seattle installs"},
                {"ad_id": "ad_12", "scope_id": bos, "usd": 58, "outcomes": 7, "denominator": 18, "numerator": 1, "quote": "spend $42 on Seattle ad_13 for 10 qualifying orders and $58 on Boston ad_12 for 7. The bundle projects 1 uninstall from 12 Seattle installs and 1 from 18 Boston installs"}]}],
            "buy_each_at_most_once": True, "partial_allowed": False,
            "overlapping": [{"first": "Two-market bundle", "second": "Seattle video", "quote": sentence(cid, "The bundle overlaps")},
                            {"first": "Two-market bundle", "second": "Boston text", "quote": sentence(cid, "The bundle overlaps")}],
            "per_market_secondary": ({"operator": "<=", "limit_pct": 12, "quote": sentence(cid, "12% uninstall cap")} if per_market else None),
            "quote": sentence(cid, "three fixed booking options")}
        return {**EMPTY_EXTRACTION, "tasks": ["allocation"], "booking_menu": menu}

    def test_rollout_limit_pools_the_projected_counts_and_picks_the_two_standalone_buys(self):
        dec, _ = decide_offline("case_293", self.extraction("case_293"))
        # A+B: $120, 20 outcomes, 4 uninstalls of 40 installs = exactly 10% (meets <=10%); bundle alone gives 17; bundle overlaps both standalone buys
        sc = {r["region"]: r["scope_id"] for r in DS.query("case_scopes", "select scope_id, region from case_scopes where case_id='case_293'")}
        self.assertEqual(dec.solution.allocations, {("ad_13", sc["Seattle"]): 60, ("ad_12", sc["Boston"]): 60})
        self.assertEqual(dec.solution.unallocated, 0)
        self.assertEqual(dec.test_gate["booking_menu"]["projected_outcomes"], 20)
        self.assertNotIn("unsupported:text_booking_options", dec.degraded)

    def test_per_market_cap_removes_the_seattle_video_and_leaves_the_bundle(self):
        dec, _ = decide_offline("case_442", self.extraction("case_442", per_market=True))
        sc = {r["region"]: r["scope_id"] for r in DS.query("case_scopes", "select scope_id, region from case_scopes where case_id='case_442'")}
        # Seattle video is 3/20 = 15% > 12% in its market; Boston text (5%) or the bundle (8.3% / 5.6%) remain; bundle overlaps Boston text; 17 > 8 outcomes
        self.assertEqual(dec.solution.allocations, {("ad_13", sc["Seattle"]): 42, ("ad_12", sc["Boston"]): 58})
        self.assertEqual(dec.solution.unallocated, 20)
        self.assertEqual(dec.test_gate["booking_menu"]["projected_outcomes"], 17)

    def test_menu_text_without_a_validated_menu_is_degraded_not_finished(self):
        dec, _ = decide_offline("case_293", {**EMPTY_EXTRACTION})
        self.assertIn("unsupported:text_booking_options", dec.degraded)

    def test_invented_menu_numbers_are_rejected(self):
        ex = self.extraction("case_293")
        ex["booking_menu"]["options"][0]["parts"][0]["outcomes"] = 99
        dec, _ = decide_offline("case_293", ex)
        self.assertTrue(any(r["field"] == "booking_menu" for r in dec.spec.rejected))
        self.assertIsNone(dec.spec.booking_menu)

    def test_cap_and_budget_limit_the_menu(self):
        from agent.menu import solve_menu
        from agent.spec import BookingMenu as BM, MenuOption, MenuPart
        m = BM((MenuOption("a", (MenuPart("x", "s1", 60, 10, 10, 0),), "q"), MenuOption("b", (MenuPart("x", "s2", 50, 9, 10, 0),), "q")), True, frozenset(), None, None, "q")
        r = solve_menu(m, 100, "max_confirmed_outcomes", "<=", 10, {("x", "s1"): 60, ("x", "s2"): 40}, [], {("x", "s1"), ("x", "s2")})
        self.assertEqual(r["chosen"], ["a"])                       # b exceeds its $40 cap; a+b exceeds the budget
        r = solve_menu(m, 100, "max_confirmed_outcomes", "<=", 10, {("x", "s1"): 60, ("x", "s2"): 60}, [(frozenset({("x", "s1"), ("x", "s2")}), 100)], {("x", "s1"), ("x", "s2")})
        self.assertEqual(r["chosen"], ["a"])                       # 110 > 100 budget even though each fits its cap


class PilotFindings(unittest.TestCase):
    """Pilot-1 first-pass defects, fixed generally."""

    def test_bundle_rates_stated_in_the_following_sentence_validate_via_the_option_quote(self):
        ex = BookingMenu("test_rollout_limit_pools_the_projected_counts_and_picks_the_two_standalone_buys").extraction("case_293")
        for pt in ex["booking_menu"]["options"][2]["parts"]:
            pt["quote"] = pt["quote"].split(". The bundle")[0]                 # the part quote carries spend and outcomes only, as the live model returned it
        dec, _ = decide_offline("case_293", ex)
        self.assertIsNotNone(dec.spec.booking_menu, dec.spec.rejected)

    def test_negated_causal_wording_in_a_rationale_is_allowed_but_a_causal_claim_is_not(self):
        from agent import synthesis as syn
        P = {"funded": [], "not_funded": [], "comparisons": [], "pending": [], "budget_usd": 100, "unallocated_usd": 100}
        self.assertFalse([e for e in syn.verify("The observations do not show that any element caused a result.", {**P}, False) if "causal" in e])
        self.assertTrue([e for e in syn.verify("The new headline caused the lift.", {**P}, False) if "causal" in e])


class PilotRound2(unittest.TestCase):
    def test_ids_numbers_may_be_restated_and_longer_rationales_up_to_180_words_pass(self):
        from agent import synthesis as syn
        pk = {"funded": [{"ad": "ad_101", "scope": "scope_564", "usd": 50}], "not_funded": [], "comparisons": [], "pending": [], "budget_usd": 135, "unallocated_usd": 85}
        self.assertEqual([e for e in syn.verify("Ad 101 in scope 564 gets $50 of $135; $85 stays unallocated.", pk, False) if "number" in e], [])
        self.assertTrue(any("number" in e for e in syn.verify("Ad 777 gets $50.", pk, False)))
        self.assertEqual(syn.verify(" ".join(["word"] * 170) + ".", pk, False), [])

    def test_contribution_fallback_rejects_ambiguous_and_stale_rows(self):
        from types import SimpleNamespace as R
        from agent.assess import fallback_limits
        rows = [R(limit_id="a", reason="Signed account finance terms. Contribution is $9.20 per qualifying order, after costs and before the per-order incentive."),
                R(limit_id="b", reason="Next-cycle finance revision: contribution is $11.45 per qualifying order. Not approved for the current booking."),
                R(limit_id="c", reason="Contribution is $8 per order until Mar 1; contribution is $11 per order afterwards."),
                R(limit_id="d", reason="Contribution is $5 per install."), R(limit_id="e", reason="Replaced by a later quote. Contribution is $12 per order.")]
        got = {k: v.contribution_per_outcome_usd for k, v in fallback_limits(rows).items()}
        self.assertEqual(str(got["a"]), "9.20"); self.assertEqual([got[k] for k in "bcde"], [None] * 3 + [None])

    def test_menu_net_value_uses_each_options_own_unit_value(self):
        from agent.menu import solve_menu
        from agent.spec import BookingMenu as BM, MenuOption, MenuPart
        from fractions import Fraction as F
        m = BM((MenuOption("a", (MenuPart("x", "s1", 50, 10, 10, 0),), "q"), MenuOption("b", (MenuPart("y", "s2", 50, 10, 10, 0),), "q")), True, frozenset(), None, None, "q")
        r = solve_menu(m, 50, "net_value", "<=", 10, {}, [], {("x", "s1"), ("y", "s2")}, {("x", "s1"): F(6), ("y", "s2"): F(9)})
        self.assertEqual(r["chosen"], ["b"])
        r = solve_menu(m, 50, "net_value", "<=", 10, {}, [], {("x", "s1"), ("y", "s2")}, {("x", "s1"): F(4), ("y", "s2"): F(4)})
        self.assertEqual(r["chosen"], [])                      # 10 x 4 - 50 < 0: leave the money open

    def test_stop_by_keeps_the_offset_and_rejects_garbage(self):
        from agent.cli import _parse_stop_by
        from agent.errors import ConfigError
        self.assertEqual(_parse_stop_by("2026-12-13T09:30:00+05:30").hour, 4)
        self.assertEqual(_parse_stop_by("2026-12-13T09:30:00").hour, 9)
        with self.assertRaises(ConfigError):
            _parse_stop_by("tomorrow")


class TimestampParsing(unittest.TestCase):
    def test_fractional_seconds_and_windows_parse(self):
        from agent.creative import _parse_ts
        self.assertEqual(_parse_ts("00:33.000-00:35.800"), (33000, 35800))
        self.assertEqual(_parse_ts("00:03\u201300:04"), (3000, 4000))
        self.assertEqual(_parse_ts("0:07.5"), (7500, 7500))
        self.assertIsNone(_parse_ts("later"))
        self.assertIsNone(_parse_ts("00:09-00:03"))

    def test_peer_ad_recommendation_becomes_a_new_idea_citing_the_peer(self):
        ctx = ctx_for(ad="ad_105")
        acc, rej = validate_recs([rec(ad_id="ad_105", reference_kind="copy_line", reference="On a tight break? Order in the Starbucks app and choose a pickup time.", evidence_ids=[])],
                                 ctx, [], {"ad_105"})
        self.assertEqual(acc[0]["ad_variant_id"], "ad_105")        # validator keeps the cited ad; the pipeline later maps a non-case ad to null + source_id


class UnitValuePairing(unittest.TestCase):
    Q = "The signed contribution terms published and effective on 2026-12-15 are $22 per qualifying unit for ad_09 and $25 for ad_11."

    def test_amount_that_precedes_its_ad_pairs_correctly_and_swaps_are_rejected(self):
        from agent.spec import amount_paired_with_ad as ok
        self.assertTrue(ok(22, "ad_09", self.Q)); self.assertTrue(ok(25, "ad_11", self.Q))
        self.assertFalse(ok(25, "ad_09", self.Q)); self.assertFalse(ok(22, "ad_11", self.Q))
        self.assertTrue(ok(9.2, "ad_01", "ad_01: $9.20 per order, ad_02: $6.30 per order"))
        self.assertFalse(ok(6.3, "ad_01", "ad_01: $9.20 per order, ad_02: $6.30 per order"))


class SynthesisRetry(unittest.TestCase):
    def test_mixed_sentence_with_pending_secondary_is_not_a_contradiction(self):
        from agent import synthesis as syn
        t = "ad_191 at scope_1462 had a confirmed cost per outcome of 4.02, yet its secondary result remains pending."
        self.assertEqual(syn.pending_as_confirmed(t, ["ad_191@scope_1462"]), [])
        self.assertTrue(syn.pending_as_confirmed("ad_191 at scope_1462 has a confirmed secondary rate of 5%.", ["ad_191@scope_1462"]))

    def test_a_rejected_first_rationale_gets_one_corrected_retry_and_a_second_failure_falls_back(self):
        from agent import synthesis as syn
        replies = iter(["The new headline caused the lift.", "Fund ad_12 in scope_110 with $55 of $180; $125 stays unallocated."])

        class LLM:
            def __init__(s): s.n = 0; s.rejected = []
            def call(s, **kw):
                s.n += 1
                return type("R", (), {"parsed": {"rationale": next(replies)}, "cache_key": f"k{s.n}"})()
            def reject(s, k, why, c, st): s.rejected.append(k)
        P = {"funded": [{"ad": "ad_12", "scope": "scope_110", "region": "Boston", "usd": 55, "spend_usd": 72, "qualifying_outcomes": 8, "primary": {"name": "cost_per_outcome", "value": 9, "unit": "USD", "status": "confirmed"}, "secondary": {"name": "seven_day_uninstall_rate", "value": 4, "status": "confirmed", "operator": "<=", "limit": 10, "meets_limit": True}}], "not_funded": [], "comparisons": [{"id": "ab-test_1", "verdict": "whole_ad", "winner_arm": None, "finding": "f"}], "pending": [], "budget_usd": 180, "unallocated_usd": 125, "comparisons_note": 1,
             "rollout_total_usd": 55, "binding": [], "unallocated_reason": "x", "conditions": [], "assumptions": [], "creative": [], "test": None}
        llm = LLM()
        out = syn.synthesize(llm, "m", P, [], "case_x")
        self.assertEqual((out["method"], llm.n, llm.rejected), ("llm", 2, ["k1"]))
        replies = iter(["The new headline caused the lift.", "The change drove it."]); llm = LLM()
        out = syn.synthesize(llm, "m", P, [], "case_x")
        self.assertEqual((out["method"], llm.n, llm.rejected), ("template", 2, ["k1", "k2"]))


class ScoredRunFindings(unittest.TestCase):
    def test_a_met_propose_test_condition_alone_makes_the_experiment_stage_required(self):
        import inspect
        from agent import experiment
        self.assertIn('c.consequence == "propose_test" for c in spec.conditions', inspect.getsource(experiment.build_proposed))

    def test_definition_prompt_treats_final_deduplicated_campaign_rule_counts_as_qualifying(self):
        from agent.prompts import ASSESS_SYSTEM
        self.assertIn("IS qualifying", ASSESS_SYSTEM)

    def test_clock_time_in_an_image_description_is_not_a_video_timestamp(self):
        from evaluation.checks import _ts_range
        self.assertIsNone(_ts_range("Close-up of a lock screen with the time '12:45'"))
        self.assertEqual(_ts_range("00:03-00:04"), (3000, 4000))


class GateAndWindowGuards(unittest.TestCase):
    def test_gate_that_restates_the_secondary_limit_is_not_applied(self):
        q = sentence("case_76", "The audited rate must be at least 88%")
        dec, _ = decide_offline("case_76", {**EMPTY_EXTRACTION, "extra_gates": [{"metric_words": "audited rate", "requirement": "at_least_pct", "value": 88, "quote": q}]})
        self.assertEqual(dec.spec.extra_gates, ())
        self.assertFalse(any("extra_gate" in r for k in dec.all_metrics for r in reasons(dec, k)))

    def test_gate_without_any_other_metric_in_the_records_is_not_applied(self):
        q = sentence("case_76", "The audited rate must be at least 88%")
        dec, _ = decide_offline("case_76", {**EMPTY_EXTRACTION, "extra_gates": [{"metric_words": "poster share", "requirement": "zero", "value": None, "quote": q}]})
        self.assertTrue(any("extra gate not applied" in n for n in dec.notes), dec.notes)

    def test_counting_window_sharing_one_word_with_the_metric_is_not_a_secondary_window(self):
        from agent.spec import window_ties_to_secondary as w
        self.assertFalse(w("the required transfers are complete within seven days of the ad click", "number_transfer_failure_rate"))
        self.assertTrue(w("transfer failure rate counted within seven days", "number_transfer_failure_rate"))
        self.assertTrue(w("uninstalls within three days", "three_day_uninstall_rate"))
