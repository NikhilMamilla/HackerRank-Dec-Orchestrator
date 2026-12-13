"""DecisionSpec validation: model claims must be supported by the request text, the records and each other."""
import dataclasses
import unittest

from agent.errors import SchemaViolationError
from agent.spec import EXTRACTION_SCHEMA, Catalog, amount_in_quote, build_spec, detector_mismatches, quote_ok
from agent import jsonschema_lite
from tests.helpers import request
from tests.test_pipeline_integration import CAP_EXTRACTION, extraction

CAT = Catalog({"ad_135", "ad_136", "ad_46", "ad_47"}, {"scope_1381"}, {"delivery_828"})


class Quotes(unittest.TestCase):
    def test_quote_must_be_a_normalized_substring(self):
        t = "The shared  cap\ncovers ad_135 \u2013 and \u201cad_136\u201d together."
        self.assertTrue(quote_ok("shared cap covers AD_135 - and \"ad_136\" together", t))
        self.assertFalse(quote_ok("shared cap covers ad_137", t))
        self.assertFalse(quote_ok("", t))
        self.assertFalse(quote_ok(None, t))

    def test_numbers_must_literally_appear_in_their_quote(self):
        self.assertTrue(amount_in_quote(110, "is $110."))
        self.assertTrue(amount_in_quote(1000, "up to $1,000"))
        self.assertTrue(amount_in_quote(2, "at least two confirmed outcomes"))
        self.assertTrue(amount_in_quote(9.2, "Contribution is $9.20"))
        self.assertFalse(amount_in_quote(90, "is $110."))
        self.assertFalse(amount_in_quote("abc", "is $110."))


class BuildSpec(unittest.TestCase):
    def setUp(self):
        self.req = request("case_82")

    def test_valid_shared_cap_is_accepted_with_two_effective_dated_versions(self):
        spec, errs = build_spec(self.req, CAP_EXTRACTION, CAT)
        self.assertEqual(errs, [])
        self.assertEqual([(v.amount, v.effective_on.isoformat()) for v in spec.shared_caps[0].versions], [(133, "2026-09-29"), (110, "2026-10-05")])
        self.assertEqual(spec.shared_caps[0].ads, ("ad_135", "ad_136"))

    def test_invented_quote_unknown_ad_and_fractional_cap_are_rejected_not_coerced(self):
        v = lambda amt, q, eff="2026-10-05": {"amount_usd": amt, "effective_on": eff, "quote": q}
        good_q = "The shared cap published and effective on 2026-10-05 is $110."
        for ex, code in [
            (extraction(shared_caps=[{"ads": ["ad_135", "ad_136"], "basis": "explicit", "versions": [v(90, "The cap is $90 now")]}]), "unsupported_quote_or_amount"),
            (extraction(shared_caps=[{"ads": ["ad_135", "ad_999"], "basis": "explicit", "versions": [v(110, good_q)]}]), "unknown_or_insufficient_ads"),
            (extraction(shared_caps=[{"ads": ["ad_135"], "basis": "explicit", "versions": [v(110, good_q)]}]), "unknown_or_insufficient_ads"),
            (extraction(shared_caps=[{"ads": ["ad_135", "ad_136"], "basis": "explicit", "versions": [v(110, good_q, "not-a-date")]}]), "bad_date"),
            (extraction(shared_caps=[{"ads": ["ad_135", "ad_136"], "basis": "explicit", "versions": [v(110.5, "is $110.5 in total")]}]), "unsupported_quote_or_amount"),
        ]:
            spec, errs = build_spec(self.req, ex, CAT)
            self.assertEqual(spec.shared_caps, (), code)
            self.assertIn(code, [r["why"] for r in spec.rejected] + [e["code"] for e in errs])

    def test_duplicate_effective_dates_are_an_error_for_the_resolver_not_silently_resolved(self):
        a = "The shared cap published and effective on 2026-10-05 is $110."
        ex = extraction(shared_caps=[{"ads": ["ad_135", "ad_136"], "basis": "explicit", "versions": [
            {"amount_usd": 110, "effective_on": "2026-10-05", "quote": a}, {"amount_usd": 133, "effective_on": "2026-10-05", "quote": "A second notice effective on 2026-10-05 says $133."}]}])
        req = dataclasses.replace(self.req, question=self.req.question + " A second notice effective on 2026-10-05 says $133.")
        spec, errs = build_spec(req, ex, CAT)
        self.assertIn("conflicting_versions_same_effective_date", [e["code"] for e in errs])
        self.assertEqual(spec.shared_caps, ())

    def test_repeated_and_fragmented_entries_for_one_cap_merge_into_one(self):
        ent = lambda *vs: {"ads": ["ad_136", "ad_135"], "basis": "inferred", "versions": list(vs)}
        v133 = {"amount_usd": 133, "effective_on": "2026-09-29", "quote": "The shared cap published and effective on 2026-09-29 was $133."}
        v110 = {"amount_usd": 110, "effective_on": "2026-10-05", "quote": "The shared cap published and effective on 2026-10-05 is $110."}
        spec, errs = build_spec(self.req, extraction(shared_caps=[ent(v133, v110), ent(v110), ent(v133), ent(v110)]), CAT)   # shape seen from the live model
        self.assertEqual(errs, [])
        self.assertEqual(len(spec.shared_caps), 1)
        self.assertEqual([(v.amount, v.effective_on.isoformat()) for v in spec.shared_caps[0].versions], [(133, "2026-09-29"), (110, "2026-10-05")])

    def test_text_vs_column_conflicts_are_recorded_and_the_column_wins(self):
        ex = extraction(stated_budget={"amount_usd": 150, "quote": "The client has $125 left."},
                        stated_secondary={"operator": ">=", "limit_pct": 3, "quote": "How many dollars can go into next week"})
        spec, _ = build_spec(self.req, ex, CAT)
        # budget quote does not contain 150 but is a real quote: recorded as conflict, authoritative column kept
        self.assertTrue(any(c["field"] == "budget_usd" and c["used"] == 125 for c in spec.conflicts))
        self.assertEqual(spec.request.budget_usd, 125)

    def test_condition_on_unknown_ad_and_unsupported_kind(self):
        q = "Recommend a follow-up creative test for ad_46 only if the current cohort has a settled count of zero"
        r55 = request("case_55")
        bad = extraction(conditions=[{"kind": "settled_count_is_zero", "target_ad": "ad_777", "consequence": "propose_test", "quote": q}])
        spec, errs = build_spec(r55, bad, CAT)
        self.assertEqual(spec.conditions, ())
        self.assertIn("target_ad_not_in_case", [e["code"] for e in errs])
        other = extraction(conditions=[{"kind": "other", "target_ad": None, "consequence": "other", "quote": q}])
        spec, _ = build_spec(r55, other, CAT)
        self.assertTrue(any("not supported" in a["description"] for a in spec.ambiguities))   # disclosed, not acted on

    def test_min_evidence_number_must_be_in_its_quote(self):
        r = request("case_55")
        ex = extraction(min_evidence={"min_confirmed_outcomes": 5, "applies_to": "all", "quote": "settled count of zero", "basis": "inferred"})
        spec, errs = build_spec(r, ex, CAT)
        self.assertIsNone(spec.min_evidence)
        self.assertIn("number_not_in_quote", [e["code"] for e in errs])

    def test_non_material_rejections_are_recorded_but_never_block_or_trigger_the_resolver(self):
        ex = extraction(stated_budget={"amount_usd": 125, "quote": "budget_usd: 125"}, stated_secondary={"operator": "<=", "limit_pct": 12, "quote": "secondary_limit_pct: 12"},
                        tasks=["allocation", "allocation", "propose_test"])
        spec, errs = build_spec(self.req, ex, CAT)
        self.assertEqual(errs, [])
        self.assertEqual({r["field"] for r in spec.rejected}, {"stated_budget", "stated_secondary"})
        self.assertTrue(all(r["material"] is False for r in spec.rejected))
        self.assertEqual(spec.tasks, ("allocation", "propose_test"))
        material = extraction(block_rule={"max_blocks": 1, "partial_allowed": False, "quote": "never said this"})
        spec, errs = build_spec(self.req, material, CAT)
        self.assertEqual([e["field"] for e in errs], ["block_rule"])
        self.assertTrue(spec.rejected[0]["material"])

    def test_detector_does_not_fire_on_a_counting_rule_that_merely_says_only_if(self):
        r = request("case_28")
        spec, _ = build_spec(r, extraction(), CAT)
        self.assertEqual(detector_mismatches(spec), [])
        spec55, _ = build_spec(request("case_55"), extraction(), CAT)
        self.assertEqual([m["field"] for m in detector_mismatches(spec55)], ["conditions"])

    def test_no_extraction_is_an_explicit_failure_state(self):
        spec, errs = build_spec(self.req, None, CAT)
        self.assertEqual((spec.extraction, errs[0]["code"]), ("failed", "no_extraction"))

    def test_detector_cross_check_flags_a_missed_constraint_family(self):
        spec, _ = build_spec(self.req, extraction(), CAT)               # text says "shared cap", extraction found none
        self.assertEqual([m["field"] for m in detector_mismatches(spec)], ["shared_caps"])
        spec2, _ = build_spec(self.req, CAP_EXTRACTION, CAT)
        self.assertEqual(detector_mismatches(spec2), [])

    def test_array_bounds_reject_degenerate_repetition(self):
        looped = {**CAP_EXTRACTION, "shared_caps": CAP_EXTRACTION["shared_caps"] * 5}
        self.assertTrue(any("too many items" in e for e in jsonschema_lite.validate(looped, EXTRACTION_SCHEMA)))

    def test_extraction_schema_is_strict_and_validates_fixtures(self):
        self.assertEqual(jsonschema_lite.validate(CAP_EXTRACTION, EXTRACTION_SCHEMA), [])
        self.assertTrue(jsonschema_lite.validate({**CAP_EXTRACTION, "surprise": 1}, EXTRACTION_SCHEMA))        # additionalProperties: False
        self.assertTrue(jsonschema_lite.validate({**CAP_EXTRACTION, "tasks": ["allocate"]}, EXTRACTION_SCHEMA))  # enum


if __name__ == "__main__":
    unittest.main()
