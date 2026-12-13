"""Experiment design and feasibility: arithmetic is the agent's own (costs, balance, result date, flags); text fields are stand-ins."""
import dataclasses
import json
import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace as NS

from agent.experiment import Slot, build_proposed, choose_slot, compute_slot, decision_rule, validate_terms
from agent.models import Objective
from tests.helpers import request
from tests.test_pipeline_integration import Harness, reply


def slot(label="s", cost="22", basis="per_arm_media_in_record", start=date(2026, 1, 28), req_=15, avail=34, per_day=18, review=2, setup="6"):
    return Slot(label, "ad-limit_x", start, None if cost is None else Decimal(cost), basis, req_, avail, per_day, review, "", Decimal(setup))


class Arithmetic(unittest.TestCase):
    def test_two_arm_cost_includes_one_time_fee_and_result_date_uses_full_days(self):
        c = compute_slot(slot(), 2, 60, None, date(2026, 1, 31))
        self.assertEqual((c["estimated_cost_usd"], c["delivery_days"], c["expected_result_date"]), (50, 1, "2026-01-31"))   # day zero + 1 delivery + 2 review
        self.assertTrue(c["fits_budget"]); self.assertTrue(c["fits_deadline"]); self.assertTrue(c["feasible"])

    def test_deadline_boundary_is_inclusive_and_one_day_earlier_fails(self):
        self.assertTrue(compute_slot(slot(), 2, 60, None, date(2026, 1, 31))["fits_deadline"])
        c = compute_slot(slot(), 2, 60, None, date(2026, 1, 30))
        self.assertFalse(c["fits_deadline"]); self.assertFalse(c["feasible"]); self.assertTrue(any("after 2026-01-30" in i for i in c["issues"]))

    def test_partial_delivery_day_rounds_up(self):
        self.assertEqual(compute_slot(slot(req_=19, per_day=21), 2, 99, None, None)["delivery_days"], 1)
        self.assertEqual(compute_slot(slot(req_=25, per_day=12), 2, 99, None, None)["delivery_days"], 3)

    def test_multi_arm_cost_scales_but_a_total_price_does_not(self):
        self.assertEqual(compute_slot(slot(setup="0"), 3, 999, None, None)["estimated_cost_usd"], 66)
        self.assertEqual(compute_slot(slot(cost="28", basis="total_price_in_record", setup="0"), 3, 999, None, None)["estimated_cost_usd"], 28)

    def test_insufficient_funds_reports_the_shortfall_and_does_not_fit(self):
        c = compute_slot(slot(), 2, 30, None, None)
        self.assertFalse(c["fits_budget"]); self.assertTrue(any("exceeds the balance after rollout by 20" in i for i in c["issues"]))

    def test_fits_budget_follows_the_official_rule_and_the_allowance_is_only_reported(self):
        # problem_statement.md: "Compare that estimate to the budget left after the rollout you recommend." The brief's campaign-level
        # testing allowance is disclosed when exceeded, never applied as a second cap (turn-6 reassessment of R14).
        c = compute_slot(slot(), 2, 60, 45, None)
        self.assertTrue(c["fits_budget"]); self.assertTrue(any("allowance" in i for i in c["issues"]))
        self.assertFalse(compute_slot(slot(), 2, 49, None, None)["fits_budget"])

    def test_inventory_shortfall_is_infeasible_even_when_money_and_time_fit(self):
        c = compute_slot(slot(req_=40), 2, 999, None, None)
        self.assertFalse(c["feasible"]); self.assertTrue(any(i.startswith("inventory short") for i in c["issues"]))

    def test_missing_price_yields_no_flag_never_an_invented_one(self):
        c = compute_slot(slot(cost=None), 2, 60, None, None)
        self.assertIsNone(c["estimated_cost_usd"]); self.assertIsNone(c["fits_budget"])

    def test_missing_timing_terms_omit_fits_deadline(self):
        c = compute_slot(slot(per_day=None), 2, 60, None, date(2026, 1, 31))
        self.assertIsNone(c["fits_deadline"]); self.assertNotIn("expected_result_date", c)

    def test_largest_feasible_slot_is_chosen_among_mutually_exclusive_options(self):
        std = slot("standard", cost="28", basis="total_price_in_record", start=date(2026, 2, 22), req_=24, avail=30, per_day=12, setup="0")
        acc = slot("accelerated", cost="22", basis="total_price_in_record", start=date(2026, 2, 22), req_=16, avail=17, per_day=16, setup="0")
        (best, calc), allc = choose_slot([std, acc], 2, 110, None, date(2026, 2, 25))
        self.assertEqual(best.label, "accelerated")                                # standard finishes 2026-02-26
        self.assertEqual({c["label"]: c["expected_result_date"] for c in allc}, {"standard": "2026-02-26", "accelerated": "2026-02-25"})
        (best2, _), _ = choose_slot([std, acc], 2, 110, None, date(2026, 2, 26))
        self.assertEqual(best2.label, "standard")                                  # larger sample wins once both are feasible

    def test_when_nothing_is_feasible_the_largest_option_is_returned_with_its_issues(self):
        (best, calc), _ = choose_slot([slot("a", req_=15), slot("b", req_=30)], 2, 10, None, None)
        self.assertEqual(best.label, "b"); self.assertFalse(calc["feasible"])


class TermValidation(unittest.TestCase):
    REASON = "Signed. Start January 28. Media is $22 per arm and setup is $6 once. Each arm must book 15 people, 34 available, 18 per day. Allow two days after delivery."

    def parsed(self, **kw):
        o = {"label": "slot", "start_date": "2026-01-28", "media_per_arm_usd": 22, "setup_fee_usd": 6, "total_cost_usd": None, "required_per_arm": 15, "available_per_arm": 34,
             "per_day_per_arm": 18, "review_days": 2, "quote": self.REASON}
        o.update(kw)
        return {"rows": [{"limit_id": "ad-limit_1", "status": "signed_current", "options": [o]}]}

    def test_valid_terms_become_a_slot(self):
        slots, status, rej = validate_terms(self.parsed(), {"ad-limit_1": self.REASON}, date(2026, 1, 27))
        self.assertEqual((len(slots["ad-limit_1"]), rej), (1, []))

    def test_invented_number_unsupported_quote_and_foreign_date_are_rejected(self):
        for kw, why in ((dict(media_per_arm_usd=25), "number_not_in_quote"), (dict(quote="Media is $99."), "unsupported_quote"), (dict(start_date="2026-02-02"), "date_not_in_record")):
            slots, _, rej = validate_terms(self.parsed(**kw), {"ad-limit_1": self.REASON}, date(2026, 1, 27))
            self.assertEqual(slots, {}); self.assertEqual(rej[0]["why"], why)

    def test_provisional_and_superseded_rows_never_become_slots(self):
        for st in ("provisional", "superseded", "future_proposal"):
            p = self.parsed(); p["rows"][0]["status"] = st
            self.assertEqual(validate_terms(p, {"ad-limit_1": self.REASON}, date(2026, 1, 27))[0], {})


class Rule(unittest.TestCase):
    def test_decision_rule_uses_the_requests_own_limit_and_never_a_model_number(self):
        req = request("case_01")
        r = decision_rule(req, "current opening", "order-ahead first", "fulfilled first order")
        self.assertIn(f"{req.secondary_limit_pct.normalize():f}%", r); self.assertIn("at or below", r)
        self.assertIn("Pending or unavailable results do not count as a win", r)
        self.assertEqual(decision_rule(dataclasses.replace(req, secondary_operator=">="), "A", "B", "x").count("at or above"), 1)

    def test_decision_rule_has_no_doubled_period_when_a_label_ends_with_one(self):
        r = decision_rule(request("case_01"), "Keep the current line.", "Use the new line.", "x")
        self.assertNotIn("..", r)


class Proposed(Harness):
    def fake(self, design):
        def complete(payload, timeout):
            name = payload["response_format"]["json_schema"]["name"]
            return reply(design if name == "experiment_design" else {"rows": []})
        return self.runner(type("S", (), {"complete": staticmethod(complete)})()).llm

    def ctx(self, **spec_kw):
        req = request("case_01")
        dec = NS(test_gate={"conditions": spec_kw.pop("conds", [])}, rollout_total=120, solution=NS(allocations={("ad_13", "scope_110"): 120}))
        spec = NS(tasks=("propose_test",), test=spec_kw.get("test"), conditions=())
        ev = NS(scopes=[], brief=NS(testing_allowance_usd=None), all_limit_rows=[])
        return req, dec, spec, ev

    DESIGN = {"needed": True, "why_not_needed": None, "hypothesis": "h", "control_label": "current opening", "treatment_label": "order-ahead first", "base_ad_id": "ad_13",
              "scope_id": "scope_110", "varied": ["opening scene"], "held_fixed": ["copy", "CTA"], "outcome_phrase": "fulfilled first order", "would_change_decision": True, "decision_relevance": "r"}

    def build(self, design, conds=None, test=None):
        req, dec, spec, ev = self.ctx(conds=conds or [], test=test)
        llm = self.fake(design)
        return build_proposed(req, spec, dec, ev, None, {"ad_13": {"ad_copy": "copy", "cta": "Install Now"}}, {"scope_110": 1}, llm, "m", "m", "case_01")

    def test_text_prices_with_fee_drive_cost_balance_and_flag(self):
        out, tr, f = self.build(self.DESIGN, test={"arms": 2, "per_arm_usd": 27, "one_time_fees_usd": 6, "result_needed_by": None, "varied_element": None, "held_fixed": ["copy"], "quote": "q"})
        req = request("case_01")
        self.assertEqual((out["estimated_cost_usd"], out["available_for_test_usd"], out["fits_budget"]), (60, req.budget_usd - 120, 60 <= req.budget_usd - 120))
        self.assertIsNone(out["comparison_id"]); self.assertNotIn("fits_deadline", out)

    def test_missing_prices_are_not_invented(self):
        out, tr, f = self.build(self.DESIGN)
        self.assertNotIn("estimated_cost_usd", out); self.assertNotIn("fits_budget", out); self.assertTrue(tr["missing_prices"])

    def test_conditional_gate_not_met_or_pending_proposes_nothing(self):
        for state in ("not_met", "pending", "no_eligible_cohort"):
            out, tr, f = self.build(self.DESIGN, conds=[{"consequence": "propose_test", "state": state, "target_ad": "ad_13"}])
            self.assertIsNone(out); self.assertIn("no test is proposed", tr["skipped"])
        out, _, _ = self.build(self.DESIGN, conds=[{"consequence": "propose_test", "state": "met", "target_ad": "ad_13"}])
        self.assertIsNotNone(out)                                                    # confirmed zero opens the gate

    def test_a_test_that_would_not_change_the_decision_is_not_proposed(self):
        out, tr, _ = self.build({**self.DESIGN, "needed": False, "why_not_needed": "result cannot change the booking"})
        self.assertIsNone(out); self.assertIn("cannot change", tr["skipped"])

    def test_design_varying_two_elements_or_unknown_ad_is_rejected(self):
        out, tr, f = self.build({**self.DESIGN, "varied": ["opening", "cta"]})
        self.assertIsNone(out); self.assertEqual(f[0]["kind"], "design_invalid")
        out, tr, f = self.build({**self.DESIGN, "base_ad_id": "ad_999"})
        self.assertIsNone(out)

    def test_request_fixed_elements_are_always_listed_as_held_fixed(self):
        out, _, _ = self.build(self.DESIGN, test={"arms": 2, "per_arm_usd": 20, "one_time_fees_usd": None, "result_needed_by": None, "varied_element": None, "held_fixed": ["the general PDF"], "quote": "q"})
        self.assertIn("the general PDF", out["held_fixed"])


if __name__ == "__main__":
    unittest.main()
