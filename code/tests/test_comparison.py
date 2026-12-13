"""Recorded-comparison analysis. Facts are author-written stand-ins for model output; what is tested is the agent's own logic:
quote validation, the code-derived verdict, the claim wording per verdict and the metrics (computed by the shared engine)."""
import json
import unittest

from agent.compare import ArmResult, analyze_comparisons, build_finding, derive_verdict, _winner
from agent.models import Objective
from agent.retrieval import KeywordAssessor, Retriever
from agent.spec import DecisionSpec
from tests.helpers import DS, request
from tests.test_pipeline_integration import Harness, StandIn, reply


def metrics(primary, pstatus="confirmed", sec=5.0, meets=True, sstatus="confirmed", name="cost_per_outcome"):
    return {"ad_variant_id": "ad_x", "scope": {"scope_id": "scope_x"}, "spend_usd": 60, "qualifying_outcomes": 10 if primary is not None else None,
            "primary": {"name": name, "value": primary, "unit": "USD", "status": pstatus},
            "secondary": {"name": "uninstall_rate", "value": sec, "unit": "percent", "status": sstatus, "operator": "<=", "limit": 10, "meets_limit": meets}}


def arm(aid, **kw):
    return ArmResult(aid, ("ad_x",), ("scope_x",), ("delivery_x",), metrics(**kw))


def facts(changed=("media_attachment",), randomized=True, contamination=(), unplanned=(), conflict=False):
    return {"randomization": {"randomized": randomized, "quote": "q"} if randomized is not None else None,
            "changed": [{"attribute": a, "description": a, "quote": "q"} for a in changed], "held_fixed": [], "records_conflict": conflict,
            "contamination": [{"kind": k, "quote": "q"} for k in contamination], "unplanned_changes": [{"description": u, "quote": "q"} for u in unplanned], "copy_language": []}


CLEAN_DIFF = {"known": True, "differs": ["media"]}
ARMS = [arm("arm_01", primary=6, sec=12, meets=False), arm("arm_02", primary=9, sec=4)]


class Verdicts(unittest.TestCase):
    def v(self, f=None, cdiff=CLEAN_DIFF, sdiff=(), dates=False, arms=ARMS, lang=False, bad=()):
        return derive_verdict(f or facts(), cdiff, list(sdiff), dates, arms, lang, list(bad))

    def test_clean_isolated_variable(self):
        self.assertEqual(self.v()[0], "isolated")

    def test_randomization_wording_alone_is_not_enough(self):
        self.assertEqual(self.v(sdiff=["audience"])[0], "confounded")
        self.assertEqual(self.v(dates=True)[0], "confounded")
        self.assertEqual(self.v(facts(randomized=None))[0], "confounded")
        self.assertEqual(self.v(facts(randomized=False))[0], "confounded")

    def test_multiple_simultaneous_changes_are_whole_ad(self):
        self.assertEqual(self.v(facts(changed=("image_content", "copy_wording")), cdiff={"known": True, "differs": ["media", "copy"]})[0], "whole_ad")
        self.assertEqual(self.v(facts(changed=("presentation_general",)))[0], "whole_ad")

    def test_catalog_difference_the_record_does_not_mention_is_an_unplanned_change(self):
        v, why = self.v(facts(changed=("cta_label",)), cdiff={"known": True, "differs": ["cta", "media"]})
        self.assertEqual(v, "confounded"); self.assertIn("catalog", why[0])

    def test_record_says_one_thing_catalog_another_is_inconclusive(self):
        self.assertEqual(self.v(facts(changed=("cta_label",)), cdiff={"known": True, "differs": []})[0], "inconclusive")

    def test_contamination_outranks_everything(self):
        self.assertEqual(self.v(facts(contamination=("repeat_shopper",), randomized=False))[0], "contaminated")

    def test_pending_arm_is_inconclusive_not_zero(self):
        arms = [arm("arm_01", primary=None, pstatus="pending", sec=None, meets=None, sstatus="pending"), ARMS[1]]
        self.assertEqual(self.v(arms=arms)[0], "inconclusive")

    def test_conflicting_notes_and_unplanned_changes_confound(self):
        self.assertEqual(self.v(facts(conflict=True))[0], "confounded")
        self.assertEqual(self.v(facts(unplanned=("post-flight reconciliation edit",)))[0], "confounded")

    def test_language_needs_copy_and_audience_language(self):
        f = facts(changed=("language",))
        self.assertEqual(self.v(f, cdiff={"known": True, "differs": ["copy"]}, lang=True, sdiff=["language"])[0], "confounded")
        v, why = self.v(f, cdiff={"known": True, "differs": ["copy"]}, lang=True, bad=["arm_02"])
        self.assertEqual(v, "confounded"); self.assertIn("copy language", why[0])
        self.assertEqual(self.v(f, cdiff={"known": True, "differs": ["copy"]}, lang=True)[0], "isolated")

    def test_no_changed_element_established_is_inconclusive(self):
        self.assertEqual(self.v(facts(changed=()), cdiff={"known": True, "differs": []})[0], "inconclusive")
        # the record names nothing but the catalog shows a different asset: the treatment is the asset as tested; with no observation of how many
        # visible properties changed, no single element can be credited (turn-6 F1 semantics; previously reported as confounded)
        self.assertEqual(self.v(facts(changed=()))[0], "whole_ad")


class DistinctChanges(unittest.TestCase):
    """Review F1: categories are not changes. Two changes in ONE attribute category, or a different asset file whose observations show several
    visible differences, are a whole-ad comparison; only one observed visible change isolates an element."""

    def v(self, f, cdiff=CLEAN_DIFF, multi=False, visual=None, edits=None):
        return derive_verdict(f, cdiff, [], False, ARMS, False, [], multi, visual, edits)

    def two(self):
        f = facts(changed=("image_content", "image_content"))
        f["changed"][0]["description"], f["changed"][1]["description"] = "cup composition", "featured flavor"
        return f

    def test_two_changes_in_one_category_are_whole_ad(self):
        self.assertEqual(self.v(self.two(), visual=["cups"])[0], "whole_ad")

    def test_record_naming_both_elements_is_whole_ad_even_if_the_model_reports_one(self):
        self.assertEqual(self.v(facts(changed=("image_content",)), multi=True, visual=["cups"])[0], "whole_ad")

    def test_case_32_record_text_names_two_elements(self):
        from agent.compare import MULTI_IN_RECORD
        self.assertTrue(MULTI_IN_RECORD.search("The product image changed in both cup composition and featured flavor."))
        self.assertFalse(MULTI_IN_RECORD.search("The attachment changed from video to text only."))

    def test_a_different_image_isolates_only_with_one_observed_visible_change(self):
        f = facts(changed=("image_content",))
        self.assertEqual(self.v(f, visual=None)[0], "whole_ad")                       # not observed: number of visible changes unknown
        self.assertEqual(self.v(f, visual=["cup count", "flavour", "headline"])[0], "whole_ad")
        self.assertEqual(self.v(f, visual=["cup count"])[0], "isolated")

    def test_video_versus_text_attachment_is_one_treatment(self):
        self.assertEqual(self.v(facts(changed=("media_attachment",)), visual=None)[0], "isolated")

    def test_copy_edited_in_several_places_is_whole_ad(self):
        cd = {"known": True, "differs": ["copy"]}
        self.assertEqual(self.v(facts(changed=("copy_wording",)), cdiff=cd, edits=2)[0], "whole_ad")
        self.assertEqual(self.v(facts(changed=("copy_wording",)), cdiff=cd, edits=1)[0], "isolated")

    def test_presentation_change_resolved_by_the_catalog(self):
        self.assertEqual(self.v(facts(changed=("presentation_general",)), cdiff={"known": True, "differs": ["cta"]})[0], "isolated")
        self.assertEqual(self.v(facts(changed=("presentation_general",)), cdiff={"known": True, "differs": ["copy", "cta"]})[0], "whole_ad")


class Findings(unittest.TestCase):
    def test_whole_ad_win_is_never_credited_to_an_element(self):
        f = build_finding("whole_ad", ARMS, "arm_02", [], Objective.COST_PER_OUTCOME)
        self.assertIn("cannot be credited to any one element", f)
        self.assertNotRegex(f, r"caused|because")

    def test_confounded_has_no_causal_claim_and_reports_limit_misses(self):
        f = build_finding("confounded", ARMS, None, ["arms ran against different audience"], Objective.COST_PER_OUTCOME)
        self.assertIn("supports no causal claim", f); self.assertIn("Missed the secondary limit: arm_01", f)

    def test_pending_is_reported_as_pending_not_as_zero(self):
        a = [arm("arm_01", primary=None, pstatus="pending", sec=None, meets=None, sstatus="pending"), ARMS[1]]
        f = build_finding("inconclusive", a, None, ["not settled"], Objective.COST_PER_OUTCOME)
        self.assertIn("Still pending, not counted as zero: arm_01", f)

    def test_winner_requires_every_arm_confirmed_and_the_limit(self):
        self.assertEqual(_winner(ARMS, Objective.COST_PER_OUTCOME), "arm_02")          # cheaper arm misses the limit
        self.assertIsNone(_winner([ARMS[0], arm("arm_02", primary=None, pstatus="pending", meets=None)], Objective.COST_PER_OUTCOME))
        self.assertEqual(_winner([arm("a", primary=5), arm("b", primary=7)], Objective.COST_PER_OUTCOME), "a")
        self.assertEqual(_winner([arm("a", primary=5), arm("b", primary=7)], Objective.MAX_CONFIRMED_OUTCOMES), "b")
        self.assertIsNone(_winner([arm("a", primary=5), arm("b", primary=5)], Objective.COST_PER_OUTCOME))


class OnRecords(Harness):
    """case_01 holds the completed Boston video-vs-text comparison; arm metrics come from the shared engine."""

    def run_compare(self, standin_reply):
        req = request("case_01")
        rt = Retriever(DS, req, KeywordAssessor())
        ev = rt.gather()
        spec = DecisionSpec(req, tasks=("review_completed_comparison",))
        stand = type("S", (), {"complete": lambda s, payload, timeout: reply(standin_reply(payload))})()
        llm = self.runner(stand).llm
        return analyze_comparisons(req, ev, rt, spec, llm, "m", lambda ad: None)

    def facts_reply(self, quote_ok=True, rnd=True):
        def f(payload):
            user = payload["messages"][-1]["content"]
            data = json.loads(user[len("<data>"):-len("</data>")])
            c = data[0]["arms"][0]
            q = "randomly" if False else "random"
            return {"comparisons": [{"comparison_id": data[0]["comparison_id"], "randomization": {"randomized": rnd, "quote": "drew its control group at random" if quote_ok else "invented sentence"},
                                     "changed": [{"attribute": "media_attachment", "description": "video attached versus text only", "quote": "changed from video to text only"}],
                                     "held_fixed": [{"item": "copy", "quote": "shared copy"}], "contamination": [], "unplanned_changes": [], "records_conflict": False,
                                     "copy_language": [{"arm_id": "arm_01", "language": "en"}, {"arm_id": "arm_02", "language": "en"}], "visual_differences": []}]}
        return f

    def test_clean_boston_comparison_uses_recorded_ids_and_engine_metrics(self):
        res, fails = self.run_compare(self.facts_reply())
        self.assertEqual(fails, [])
        c = res[0]
        self.assertEqual((c.comparison_id, c.verdict), ("ab-test_01", "isolated"))
        self.assertEqual([a.arm_id for a in c.arms], ["arm_01", "arm_02"])
        by = {a.arm_id: a.metrics for a in c.arms}
        self.assertEqual((by["arm_01"]["primary"]["value"], by["arm_01"]["secondary"]["meets_limit"]), (6, False))      # video: $6 per order, 12% uninstalls > 10%
        self.assertEqual((by["arm_02"]["primary"]["value"], by["arm_02"]["secondary"]["meets_limit"]), (9, True))
        out = c.output()
        self.assertEqual(set(out), {"status", "comparison_id", "arms", "varied", "held_fixed", "finding"})
        self.assertEqual(out["varied"], ["video attached versus text only"])
        self.assertIn("Missed the secondary limit: arm_01", out["finding"])

    def test_unsupported_quote_is_rejected_so_randomization_is_not_assumed(self):
        res, _ = self.run_compare(self.facts_reply(quote_ok=False))
        c = res[0]
        self.assertTrue(any(r["field"] == "randomization" for r in c.rejected))
        self.assertEqual(c.verdict, "confounded")                                    # randomization unestablished

    def test_model_unavailable_gives_inconclusive_with_engine_metrics(self):
        req = request("case_01"); rt = Retriever(DS, req, KeywordAssessor()); ev = rt.gather()
        res, _ = analyze_comparisons(req, ev, rt, DecisionSpec(req), None, "m", lambda ad: None)
        self.assertEqual(res[0].verdict, "inconclusive")
        self.assertEqual(res[0].arms[0].metrics["primary"]["value"], 6)


if __name__ == "__main__":
    unittest.main()
