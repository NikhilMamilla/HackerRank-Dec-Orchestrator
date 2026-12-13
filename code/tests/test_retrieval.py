"""Retrieval invariants checked against hand-built synthetic records (expected values written by the test author)."""
import unittest
from fractions import Fraction

from agent.errors import LeakageError
from agent.models import Status
from agent.retrieval import Assessment, Retriever
from tests.synth import Synth


class FakeAssessor:
    def __init__(self, table=None):
        self.table, self.calls = table or {}, []

    def assess(self, definitions, counting_rule, event):
        self.calls.append(list(definitions))
        return {d: next((Assessment(c, "test", "llm") for k, c in self.table.items() if k in d), Assessment("qualifying", "test", "llm")) for d in definitions}


class RetrievalInvariants(unittest.TestCase):
    def setUp(self):
        self.s = Synth()
        self.s.simple_option(outcomes=0)           # d1 has a placeholder outcome row (replaced per test)

    def tearDown(self):
        self.s.cleanup()

    def rt(self, assessor=None):
        return Retriever(self.s.dataset(), self.s.request(), assessor)

    def out(self, assessor=None, did="d1"):
        return self.rt(assessor).outcomes()[did]

    # --- temporal admissibility ------------------------------------------------------------------------------------------
    def test_future_report_is_never_selected(self):
        self.s.outcome("d1", 99, on="2026-06-11")                        # published after as_of (2026-06-10)
        o = self.out()
        self.assertEqual((o.observation.status, o.observation.value), (Status.CONFIRMED, Fraction(0)))
        self.assertTrue(o.observation.is_measured_zero)

    def test_future_signed_review_cannot_invalidate_visible_snapshot(self):
        self.s.outcome("d1", 220, on="2026-06-08", definition="Cumulative snapshot of qualifying orders.")
        self.s.outcome("d1", 120, on="2026-06-12", definition="Signed review replacing the cumulative snapshot.")   # future
        self.assertEqual(self.out().observation.value, Fraction(220))

    def test_downward_revision_visible_at_cutoff_wins(self):
        self.s.outcome("d1", 220, on="2026-06-06", definition="Cumulative snapshot.")
        self.s.outcome("d1", 120, on="2026-06-09", definition="Signed review replacing the cumulative snapshot.")
        o = self.out()
        self.assertEqual(o.observation.value, Fraction(120))

    def test_schema_forbids_same_day_duplicate_reports(self):
        import sqlite3
        self.s.outcome("d1", 5, on="2026-06-09", rid="outcome-report_A")
        with self.assertRaises(sqlite3.IntegrityError):          # UNIQUE (delivery_id, event, reported_on) is part of the real DDL
            self.s.outcome("d1", 7, on="2026-06-09", rid="outcome-report_B")

    # --- semantic admissibility is separate from temporal ----------------------------------------------------------------------------
    def test_newer_incompatible_definition_does_not_replace_older_report(self):
        self.s.outcome("d1", 23, on="2026-06-06", definition="Signed seven-day reconciliation. One eligible request per household.")
        self.s.outcome("d1", 27, on="2026-06-09", definition="Operational dashboard export. Rolling 14-day submissions.")
        a = FakeAssessor({"dashboard": "non_qualifying"})
        o = self.out(a)
        self.assertEqual(o.observation.value, Fraction(23))
        self.assertEqual([r for r, _ in o.rejected], [o.rejected[0][0]])
        self.assertEqual(len(o.rejected), 1)

    def test_pending_review_row_is_pending_not_zero(self):
        self.s.outcome("d1", None, on="2026-06-09", definition="Qualification review still open for this cohort.")
        o = self.out(FakeAssessor({"still open": "pending"}))
        self.assertEqual((o.observation.status, o.observation.value), (Status.PENDING, None))

    def test_null_count_without_definition_is_pending(self):
        self.s.outcome("d1", None, on="2026-06-09")
        self.assertEqual(self.out().observation.status, Status.PENDING)

    def test_no_report_is_unavailable_and_distinct_from_zero_and_pending(self):
        self.s.delivery("d2", "s1", "ad_1")
        self.s.outcome("d2", 3, event="other_event")                      # wrong event only
        o = self.rt().outcomes()
        self.assertEqual(o["d2"].observation.status, Status.UNAVAILABLE)
        self.assertEqual(o["d1"].observation.status, Status.CONFIRMED)
        self.assertEqual(len({Status.UNAVAILABLE, Status.CONFIRMED, Status.PENDING}), 3)

    def test_funnel_events_are_not_outcomes(self):
        self.s.outcome("d1", 500, event="click", stage="funnel", on="2026-06-09")
        self.assertEqual(self.out().observation.value, Fraction(0))

    def test_null_count_with_future_settlement_is_pending(self):
        self.s.outcome("d1", None, on="2026-06-09", settles="2026-06-20", definition="Reconciliation pending.")
        o = self.out(FakeAssessor({"pending": "pending"}))
        self.assertEqual((o.observation.status, o.observation.value), (Status.PENDING, None))

    # --- limits ----------------------------------------------------------------------------------------------------------------------
    def test_future_effective_and_future_reported_limits_are_ignored(self):
        self.s.limit(usd=40.0, effective="2026-06-01", lid="L_old")
        self.s.limit(usd=999.0, effective="2026-06-12", reported="2026-06-08", lid="L_future_eff")     # effective after as_of
        self.s.limit(usd=888.0, effective="2026-06-08", reported="2026-06-11", lid="L_future_pub")     # published after as_of
        sel = self.rt().limits()[("s1", "ad_1")]
        self.assertEqual(sel.selected.limit_id, "L_old")

    def test_latest_admissible_limit_wins_even_when_lower(self):
        self.s.limit(usd=60.0, effective="2026-06-01", lid="L1")
        self.s.limit(usd=25.0, effective="2026-06-05", lid="L2")
        sel = self.rt().limits()[("s1", "ad_1")]
        self.assertEqual((sel.selected.limit_id, sel.selected.max_spend_usd), ("L2", sel.selected.max_spend_usd))
        self.assertEqual(float(sel.selected.max_spend_usd), 25.0)
        self.assertEqual(sel.superseded, ("L1",))

    # --- deliveries / joins ------------------------------------------------------------------------------------------------------------
    def test_duplicate_identical_report_does_not_inflate(self):
        self.s.outcome("d1", 10, on="2026-06-07", rid="outcome-report_X1")
        before = self.out().observation.value
        self.s.outcome("d1", 10, on="2026-06-08", rid="outcome-report_X2")      # same content republished under a new id/date
        self.assertEqual((before, self.out().observation.value), (Fraction(10), Fraction(10)))

    def test_distinct_deliveries_same_ad_scope_date_are_both_preserved(self):
        self.s.delivery("d2", "s1", "ad_1", date="2026-06-01", spend=30.0)       # same ad, scope, date as d1
        self.s.outcome("d2", 6, on="2026-06-05")
        dl = self.rt().option_deliveries()[("ad_1", "s1")]
        self.assertEqual(sorted(d.delivery_id for d in dl), ["d1", "d2"])

    def test_deliveries_after_cutoff_are_excluded(self):
        self.s.delivery("d_late", "s1", "ad_1", date="2026-06-11")
        self.assertNotIn("d_late", [d.delivery_id for d in self.rt().deliveries()])

    # --- peers and media ---------------------------------------------------------------------------------------------------------------------
    def test_peer_ads_never_enter_campaign_options_and_are_context_only(self):
        self.s.ad("ad_peer", source="peer", brand="Rival")
        self.s.scope("s_peer", case_id=None, eligible=None, cap=None)
        self.s.delivery("d_peer", "s_peer", "ad_peer", spend=10.0)
        self.s.outcome("d_peer", 50)
        self.s.delivery("d_peer_in_case", "s1", "ad_peer", spend=10.0)          # peer ad delivered inside a case scope
        rt = self.rt()
        self.assertEqual(sorted({k[0] for k in rt.option_deliveries()}), ["ad_1"])
        peers = rt.peer_benchmarks()
        self.assertTrue(peers and all(p.context_only for p in peers))
        self.assertEqual({p.ad_id for p in peers}, {"ad_peer"})

    def test_case_scopes_exclude_other_cases(self):
        self.s.scope("s_other", case_id="case_other")
        self.assertEqual([s.scope_id for s in self.rt().scopes()], ["s1"])

    def test_carousel_paths_are_split(self):
        self.s.ad("ad_car", media="media/a.jpg\nmedia/b.jpg\nmedia/c.jpg")
        for n in "abc":
            (self.s.dir / "media" / f"{n}.jpg").write_bytes(b"x")
        assets = self.rt().media_assets(["ad_car"])
        self.assertEqual([a["path"] for a in assets], ["media/a.jpg", "media/b.jpg", "media/c.jpg"])
        self.assertTrue(all(a["exists"] for a in assets))

    # --- secondary ------------------------------------------------------------------------------------------------------------------------
    def test_pending_secondary_has_no_numerator_and_distinct_status(self):
        self.s.secondary("d1", None, 17, on="2026-06-09", settles="2026-06-20")
        sec = self.rt().secondaries()["d1"]
        self.assertEqual((sec.observation.status, sec.numerator, sec.denominator), (Status.PENDING, None, 17))

    def test_other_metric_rows_are_ignored(self):
        self.s.secondary("d1", 19, 20, on="2026-06-09", metric="some_other_metric")
        self.assertEqual(self.rt().secondaries()["d1"].numerator, 1)

    def test_missing_secondary_is_unavailable(self):
        self.s.delivery("d2", "s1", "ad_1")
        self.assertEqual(self.rt().secondaries()["d2"].observation.status, Status.UNAVAILABLE)

    def test_leak_guard_raises(self):
        rt = self.rt()
        from datetime import date
        with self.assertRaises(LeakageError):
            rt._guard(date(2026, 6, 11), "x")


if __name__ == "__main__":
    unittest.main()
