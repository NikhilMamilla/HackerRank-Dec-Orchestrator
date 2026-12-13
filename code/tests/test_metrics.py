import unittest
from fractions import Fraction

from agent.metrics import UnitValue, compute_option, fundability, frac, project_block_outcomes, round_half_even
from agent.models import Status
from agent.retrieval import Assessment, Retriever
from tests.synth import Synth
from tests.test_retrieval import FakeAssessor


def metrics_for(s: Synth, ad="ad_1", sid="s1", assessor=None, unit=None, window=None):
    rt = Retriever(s.dataset(), s.request(), assessor)
    ev = rt.gather()
    scope = {x.scope_id: x for x in ev.scopes}[sid]
    return compute_option(s.request(), scope, ad, rt.option_deliveries()[(ad, sid)], ev.outcomes, ev.secondaries, unit, window)


class MetricSemantics(unittest.TestCase):
    def mk(self, **req):
        s = Synth(**req)
        self.addCleanup(s.cleanup)
        return s

    def test_pooled_ratios_not_mean_of_ratios(self):
        s = self.mk()
        s.scope(); s.ad()
        s.delivery("d1", spend=10.0); s.outcome("d1", 5); s.secondary("d1", 1, 10)       # cpo 2.0, rate 10%
        s.delivery("d2", spend=90.0); s.outcome("d2", 15); s.secondary("d2", 45, 90)     # cpo 6.0, rate 50%
        m = metrics_for(s)
        self.assertEqual(m.primary.value, Fraction(100, 20))                              # 5, not (2+6)/2 = 4
        self.assertEqual(m.secondary.value, Fraction(46))                                # 46/100 %, not (10+50)/2 = 30
        self.assertEqual((m.numerator, m.denominator), (46, 100))

    def test_zero_outcomes_is_measured_zero_with_undefined_cost(self):
        s = self.mk(); s.simple_option(outcomes=0)
        m = metrics_for(s)
        self.assertTrue(m.outcome.is_measured_zero)
        self.assertEqual((m.primary.status, m.primary.value), (Status.UNAVAILABLE, None))
        self.assertEqual(m.to_output()["qualifying_outcomes"], 0)
        self.assertIn("non_positive_marginal_value", fundability(m))     # zero outcomes: no efficiency to extrapolate

    def test_zero_denominator_is_unavailable_never_zero_percent(self):
        s = self.mk(); s.simple_option(num=0, den=0)
        m = metrics_for(s)
        self.assertEqual((m.secondary.status, m.secondary.value, m.meets_limit), (Status.UNAVAILABLE, None, None))
        self.assertIn("secondary_unavailable", fundability(m))

    def test_pending_outcome_is_not_zero(self):
        s = self.mk(); s.simple_option()
        s.outcome("d1", None, on="2026-06-09", definition="Qualification review still open for this cohort.")
        m = metrics_for(s, assessor=FakeAssessor({"still open": "pending"}))
        out = m.to_output()
        self.assertEqual((m.outcome.status, out["qualifying_outcomes"], out["primary"]["value"], out["primary"]["status"]), (Status.PENDING, None, None, "pending"))

    def test_downward_revision_and_incompatible_population(self):
        s = self.mk(); s.simple_option(spend=60.0, outcomes=10)
        s.outcome("d1", 220, on="2026-06-06", definition="Cumulative snapshot.")
        s.outcome("d1", 120, on="2026-06-08", definition="Signed review replacing the cumulative snapshot.")
        s.outcome("d1", 400, on="2026-06-09", definition="Operational dashboard export. Rolling window.")
        m = metrics_for(s, assessor=FakeAssessor({"dashboard": "non_qualifying"}))
        self.assertEqual(m.outcome.value, Fraction(120))
        self.assertEqual(m.primary.value, Fraction(60, 120))

    def test_secondary_operators_and_exact_boundaries(self):
        for op, num, den, limit, want in [("<=", 1, 10, "10", True), ("<=", 11, 100, "10", False), (">=", 88, 100, "88", True),
                                          (">=", 87, 100, "88", False), (">=", 3, 10, "30", True), ("<=", 7, 50, "14", True)]:
            s = self.mk(secondary_operator=op, secondary_limit_pct=limit); s.simple_option(num=num, den=den)
            self.assertIs(metrics_for(s).meets_limit, want, (op, num, den, limit))

    def test_float_boundary_value_that_breaks_float_arithmetic(self):
        self.assertNotEqual(7 / 50 * 100, 14.0)                       # float gives 14.000000000000002: the trap
        s = self.mk(secondary_limit_pct="14"); s.simple_option(num=7, den=50)
        m = metrics_for(s)
        self.assertEqual(m.secondary.value, Fraction(14))
        self.assertTrue(m.meets_limit)

    def test_rounding_ties_to_even_only_at_output(self):
        s = self.mk(); s.simple_option(spend=82.0, outcomes=16)
        m = metrics_for(s)
        self.assertEqual(m.primary.value, Fraction(41, 8))             # exact 5.125 internally
        self.assertEqual(m.to_output()["primary"]["value"], 5.12)
        self.assertEqual(round_half_even(Fraction(1, 3)), 0.33)
        self.assertEqual(round_half_even(Fraction(2, 3)), 0.67)

    def test_net_value_with_unit_value_and_incentive(self):
        s = self.mk(objective="net_value", incentive_cost_usd="0.55"); s.simple_option(spend=58.0, outcomes=19)
        m = metrics_for(s, unit=UnitValue(Fraction(26), "test"))
        self.assertEqual(m.net_value, 19 * (Fraction(26) - Fraction("0.55")) - 58)
        m2 = metrics_for(s, unit=None)
        self.assertEqual((m2.primary.status, m2.primary.value), (Status.UNAVAILABLE, None))
        self.assertIn("unit_value_missing", m2.flags)

    def test_max_confirmed_outcomes_is_the_count(self):
        s = self.mk(objective="max_confirmed_outcomes"); s.simple_option(outcomes=17)
        self.assertEqual((metrics_for(s).to_output()["primary"]["name"], metrics_for(s).to_output()["primary"]["value"]), ("max_confirmed_outcomes", 17))

    def test_partial_window_blocks_compliance_claim(self):
        s = self.mk(); s.simple_option()
        m = metrics_for(s, window=7)                                   # report covers 7 days -> complete
        self.assertEqual(m.secondary.status, Status.CONFIRMED)
        s2 = self.mk(); s2.scope(); s2.ad(); s2.delivery("d1"); s2.outcome("d1", 10); s2.secondary("d1", 1, 20, window=3)
        m2 = metrics_for(s2, window=7)                                 # 3-day report where 7 are required
        self.assertEqual((m2.secondary.status, m2.meets_limit), (Status.PARTIAL_WINDOW, None))
        self.assertIn("secondary_partial_window", fundability(m2))

    def test_missing_secondary_cannot_become_compliance(self):
        s = self.mk(); s.scope(); s.ad(); s.delivery("d1"); s.outcome("d1", 10)
        m = metrics_for(s)
        self.assertEqual((m.secondary.status, m.meets_limit), (Status.UNAVAILABLE, None))
        self.assertIn("secondary_unavailable", fundability(m))

    def test_minimum_evidence_blocks_small_samples(self):
        s = self.mk(); s.simple_option(outcomes=4)
        self.assertIn("below_minimum_evidence", fundability(metrics_for(s), 5))
        self.assertNotIn("below_minimum_evidence", fundability(metrics_for(s), 4))

    def test_block_projection_floors_and_is_marked_projected(self):
        s = self.mk(); s.simple_option(spend=1453.08, outcomes=108)
        p = project_block_outcomes(150, metrics_for(s))
        self.assertEqual((p.status, p.value), (Status.PROJECTED, Fraction(11)))     # floor(150/1453.08*108) = floor(11.148)

    def test_multiple_deliveries_one_option_sources_listed(self):
        s = self.mk(); s.scope(); s.ad()
        for i, (sp, y) in enumerate([(10.0, 2), (20.0, 3), (30.0, 5)], 1):
            s.delivery(f"d{i}", spend=sp); s.outcome(f"d{i}", y); s.secondary(f"d{i}", 0, 10)
        m = metrics_for(s)
        self.assertEqual((m.spend, m.outcome.value, m.denominator), (Fraction(60), Fraction(10), 30))
        self.assertEqual(len(m.inputs), 3)
        self.assertTrue({"d1", "d2", "d3"} <= set(m.sources))


if __name__ == "__main__":
    unittest.main()
