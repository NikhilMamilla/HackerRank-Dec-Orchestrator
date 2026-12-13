"""Metamorphic / property tests of the whole deterministic decision path on hand-built synthetic datasets.
Each test changes the world in a way that must (or must not) change the decision, and checks exactly that."""
import json
import unittest

from agent.assess import fallback_limits
from agent.decision import build_decision
from agent.interpret import build_catalog
from agent.retrieval import Retriever
from agent.spec import build_spec
from tests.synth import Synth


def decide(synth: Synth):
    ds = synth.dataset()
    req = synth.request()
    rt = Retriever(ds, req, None)
    spec, _ = build_spec(req, {}, build_catalog(rt), method="llm")
    ev = rt.gather()
    return build_decision(req, ev, rt, spec, fallback_limits(ev.all_limit_rows), [], rt.option_deliveries())


def world(order=("a", "b", "c"), budget=100, **kw):
    """three eligible options with distinct cost per outcome: a=5.0, b=6.25, c=10.0 (all secondaries compliant)."""
    s = Synth(budget_usd=str(budget), **kw)
    spec = {"a": dict(spend=100.0, outcomes=20, cap=50.0), "b": dict(spend=100.0, outcomes=16, cap=50.0), "c": dict(spend=100.0, outcomes=10, cap=50.0)}
    for i, k in enumerate(order):
        s.simple_option(ad=f"ad_{k}", sid=f"s_{k}", did=f"d_{k}", num=1, den=20, **spec[k])
    return s


def key(dec):
    d = dec.to_dict()
    return json.dumps({"alloc": d["allocations"], "un": d["unallocated_budget_usd"], "metrics": d["decision_metrics"], "src": d["source_ids"]}, sort_keys=True)


class Metamorphic(unittest.TestCase):
    def setUp(self):
        self.made = []

    def mk(self, *a, **k):
        s = world(*a, **k)
        self.made.append(s)
        return s

    def tearDown(self):
        for s in self.made:
            s.cleanup()

    def alloc(self, dec):
        return {k[0]: v for k, v in dec.solution.allocations.items()}

    def test_baseline_fills_cheapest_first_within_caps(self):
        d = decide(self.mk())
        self.assertEqual(self.alloc(d), {"ad_a": 50, "ad_b": 50})            # a (5.0) then b (6.25); budget 100 exhausted
        self.assertEqual(d.solution.unallocated, 0)

    def test_future_evidence_cannot_change_an_earlier_decision(self):
        base = key(decide(self.mk()))
        s = self.mk()
        # everything below is published AFTER as_of (2026-06-10)
        s.delivery("d_late", "s_c", "ad_c", date="2026-06-11", spend=1.0)
        s.outcome("d_late", 1000, on="2026-06-12")
        s.secondary("d_late", 19, 20, on="2026-06-12")
        s.outcome("d_c", 999, on="2026-06-11")                               # restated count for an existing delivery
        s.secondary("d_a", 20, 20, on="2026-06-11")                          # would break the secondary limit if visible
        s.limit("s_a", "ad_a", 1.0, effective="2026-06-12", reported="2026-06-12")
        self.assertEqual(key(decide(s)), base)

    def test_row_insertion_order_does_not_matter(self):
        self.assertEqual(key(decide(self.mk(("a", "b", "c")))), key(decide(self.mk(("c", "b", "a")))))

    def test_duplicate_report_does_not_inflate_counts(self):
        base = decide(self.mk())
        s = self.mk()
        s.outcome("d_a", 20, on="2026-06-08")                                # same count republished on a later day
        s.secondary("d_a", 1, 20, on="2026-06-08")
        again = decide(s)
        m0 = {m.ad_id: m.to_output() for m in base.metrics}
        m1 = {m.ad_id: m.to_output() for m in again.metrics}
        self.assertEqual(m0["ad_a"]["qualifying_outcomes"], m1["ad_a"]["qualifying_outcomes"])
        self.assertEqual(m0["ad_a"]["primary"], m1["ad_a"]["primary"])
        self.assertEqual(self.alloc(base), self.alloc(again))

    def test_repeat_runs_are_identical(self):
        s = self.mk()
        self.assertEqual(key(decide(s)), key(decide(s)))

    def test_ineligible_scope_is_never_funded_even_if_best(self):
        s = self.mk()
        s.scope("s_x", eligible=0, cap=500.0); s.ad("ad_x"); s.delivery("d_x", "s_x", "ad_x", spend=10.0); s.outcome("d_x", 500); s.secondary("d_x", 0, 20)
        d = decide(s)
        self.assertNotIn("ad_x", self.alloc(d))
        self.assertNotIn("ad_x", {m.ad_id for m in d.metrics})               # ineligible options are not listed either

    def test_peer_scope_evidence_is_isolated_from_the_case(self):
        s = self.mk()
        s.scope("s_peer", case_id=None, eligible=None, cap=None); s.ad("ad_peer"); s.delivery("d_peer", "s_peer", "ad_peer", spend=1.0)
        s.outcome("d_peer", 10000); s.secondary("d_peer", 0, 20)
        d = decide(s)
        self.assertEqual(key(d), key(decide(self.mk())))

    def test_removing_secondary_evidence_cannot_create_compliance(self):
        s = self.mk()
        c = s._db("secondary_reports"); c.execute("delete from secondary_reports where delivery_id='d_a'"); c.commit(); c.close()
        d = decide(s)
        a = next(m for m in d.metrics if m.ad_id == "ad_a").to_output()
        self.assertNotEqual(a["secondary"]["status"], "confirmed")
        self.assertIsNone(a["secondary"].get("meets_limit"))
        self.assertNotIn("ad_a", self.alloc(d))                              # unproven compliance is not funded
        self.assertEqual(self.alloc(d), {"ad_b": 50, "ad_c": 50})

    def test_unknown_secondary_numerator_is_pending_not_compliant(self):
        s = self.mk()
        c = s._db("secondary_reports"); c.execute("update secondary_reports set numerator=NULL, settles_on='2026-06-20' where delivery_id='d_a'"); c.commit(); c.close()
        a = next(m for m in decide(s).metrics if m.ad_id == "ad_a").to_output()
        self.assertEqual(a["secondary"]["status"], "pending")
        self.assertIsNone(a["secondary"]["value"])
        self.assertIsNone(a["secondary"].get("meets_limit"))

    def test_removing_outcome_evidence_gives_unavailable_never_a_number(self):
        s = self.mk()
        c = s._db("outcome_reports"); c.execute("delete from outcome_reports where delivery_id='d_a'"); c.commit(); c.close()
        d = decide(s)
        a = next(m for m in d.metrics if m.ad_id == "ad_a").to_output()
        self.assertEqual(a["primary"]["status"], "unavailable")
        self.assertIsNone(a["primary"]["value"])
        self.assertNotIn("ad_a", self.alloc(d))

    def test_zero_confirmed_outcomes_leaves_ratio_undefined_and_unfunded(self):
        s = self.mk()
        c = s._db("outcome_reports"); c.execute("update outcome_reports set count=0 where delivery_id='d_a'"); c.commit(); c.close()
        d = decide(s)
        a = next(m for m in d.metrics if m.ad_id == "ad_a").to_output()
        self.assertEqual((a["qualifying_outcomes"], a["primary"]["value"]), (0, None))
        self.assertNotIn("ad_a", self.alloc(d))

    def test_more_budget_does_not_force_spending(self):
        small, big = decide(self.mk(budget=60)), decide(self.mk(budget=10_000))
        self.assertEqual(sum(self.alloc(big).values()), 150)                 # all three caps, no more
        self.assertEqual(big.solution.unallocated, 10_000 - 150)
        self.assertGreaterEqual(sum(self.alloc(big).values()), sum(self.alloc(small).values()))
        for k, v in self.alloc(small).items():
            self.assertLessEqual(v, self.alloc(big)[k])

    def test_tighter_cap_never_increases_that_options_allocation(self):
        base = self.alloc(decide(self.mk()))
        s = self.mk()
        s.limit("s_a", "ad_a", 20.0, effective="2026-06-02", reported="2026-06-02", reason="tighter signed cap")
        tight = self.alloc(decide(s))
        self.assertLessEqual(tight.get("ad_a", 0), base["ad_a"])
        self.assertEqual(tight["ad_a"], 20)
        self.assertEqual(sum(tight.values()), 100)                           # displaced dollars move to the next-best option

    def test_looser_later_limit_row_supersedes_an_older_tighter_one_by_effective_date(self):
        s = self.mk()
        s.limit("s_a", "ad_a", 10.0, effective="2026-06-02", reported="2026-06-02", reason="provisional")
        s.limit("s_a", "ad_a", 45.0, effective="2026-06-05", reported="2026-06-05", reason="signed")
        self.assertEqual(self.alloc(decide(s))["ad_a"], 45)

    def test_allocation_reconciles_exactly_under_many_budgets(self):
        for b in (0, 1, 7, 99, 100, 149, 150, 151, 10_000):
            d = decide(self.mk(budget=b))
            self.assertEqual(sum(d.solution.allocations.values()) + d.solution.unallocated, b)
            self.assertTrue(all(isinstance(v, int) and v > 0 for v in d.solution.allocations.values()))


if __name__ == "__main__":
    unittest.main()
