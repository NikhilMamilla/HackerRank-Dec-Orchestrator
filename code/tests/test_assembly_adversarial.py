"""Output assembly, rationale verification, adversarial rows, review-finding regressions and checkpoint corruption."""
import copy
import dataclasses
import json
import time
import unittest
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace as NS

import agent.allocate as A
from agent import assemble as asm
from agent import synthesis as syn
from agent.assess import LLMLimitInterpreter
from agent.errors import InferenceUnavailable
from agent.models import LimitRow, Status
from agent.pipeline import COMPLETED, DEGRADED, FAILED, FINISHED, RECOVERED, RETRYABLE
from agent.retrieval import Assessment, Retriever
from agent.spec import date_in_text, nearest_amount_to, window_ties_to_secondary
from tests.helpers import DS, request
from tests.test_pipeline_integration import CAP_EXTRACTION, Harness, StandIn, reply


def good_row():
    ev = [{"source_id": "case_01", "detail": "budget"}, {"source_id": "scope_110", "detail": "Eligible placement"}, {"source_id": "ab-test_01", "detail": "Completed comparison"}]
    m = {"ad_variant_id": "ad_12", "scope": {"scope_id": "scope_110"}, "primary": {"name": "cost_per_outcome", "value": 9, "unit": "USD", "status": "confirmed"},
         "secondary": {"name": "uninstall_rate", "value": 4, "unit": "percent", "status": "confirmed", "operator": "<=", "limit": 10, "meets_limit": True}}
    cmp_ = [{"status": "analyzed", "comparison_id": "ab-test_01", "arms": ["arm_01", "arm_02"], "varied": ["video"], "held_fixed": ["copy"], "finding": "arm_02 met the limit."},
            {"status": "proposed", "comparison_id": None, "arms": ["A: x", "B: y"], "varied": ["opening"], "held_fixed": ["copy"], "estimated_cost_usd": 50, "available_for_test_usd": 60,
             "fits_budget": True, "decision_rule": "Switch if cost falls."}]
    return {"case_id": "case_01", "allocations_json": json.dumps([{"ad_variant_id": "ad_12", "scope": {"scope_id": "scope_110"}, "allocation_usd": 120}]),
            "unallocated_budget_usd": "60", "decision_metrics_json": json.dumps([m]), "creative_recommendations_json": "[]", "comparisons_json": json.dumps(cmp_),
            "evidence_refs_json": json.dumps(ev), "rationale": "Funded ad_12 because its results are confirmed. The rest stays unallocated."}


CTX = asm.ValidationContext("case_01", 180, {("ad_12", "scope_110")}, {"case_01", "scope_110", "ab-test_01", "ad_12", "ad_13", "video-segment_02"}, {"ad_12", "ad_13"},
                            {"ab-test_01": {"arm_01", "arm_02"}}, {"ad_13"}, None, None, {"ad_13@scope_110"}, False)


def mutate(fn):
    r = copy.deepcopy(good_row())
    fn(r)
    return asm.validate_row(r, CTX)


def edit(col, f):
    def go(r):
        v = json.loads(r[col]); f(v); r[col] = json.dumps(v)
    return go


class Contract(unittest.TestCase):
    def test_consistent_row_has_no_errors(self):
        self.assertEqual(asm.validate_row(good_row(), CTX), [])

    def test_inconsistent_totals_and_ineligible_allocations(self):
        self.assertTrue(any("!= budget" in e for e in mutate(lambda r: r.update(unallocated_budget_usd="59"))))
        self.assertTrue(any("ineligible" in e for e in mutate(edit("allocations_json", lambda v: v[0]["scope"].update(scope_id="scope_1")))))
        self.assertTrue(any("non-negative integer" in e for e in mutate(edit("allocations_json", lambda v: v[0].update(allocation_usd=119.5)))))

    def test_invented_or_duplicated_evidence_ids(self):
        self.assertTrue(any("unresolved" in e for e in mutate(edit("evidence_refs_json", lambda v: v.append({"source_id": "outcome-report_99999", "detail": "x"})))))
        self.assertTrue(any("duplicate" in e for e in mutate(edit("evidence_refs_json", lambda v: v.append(dict(v[0]))))))

    def test_comparison_ids_arms_and_causal_claims(self):
        self.assertTrue(any("do not resolve" in e for e in mutate(edit("comparisons_json", lambda v: v[0].update(comparison_id="ab-test_999")))))
        self.assertTrue(any("do not resolve" in e for e in mutate(edit("comparisons_json", lambda v: v[0].update(arms=["arm_01", "arm_77"])))))
        self.assertTrue(any("causal" in e for e in mutate(edit("comparisons_json", lambda v: v[0].update(finding="The video caused the lift.")))))

    def test_test_feasibility_must_agree_with_cost_and_balance(self):
        self.assertTrue(any("fits_budget disagrees" in e for e in mutate(edit("comparisons_json", lambda v: v[1].update(fits_budget=False)))))
        self.assertTrue(any("available_for_test_usd" in e for e in mutate(edit("comparisons_json", lambda v: v[1].update(available_for_test_usd=70)))))
        self.assertTrue(any("without a cost" in e for e in mutate(edit("comparisons_json", lambda v: (v[1].pop("estimated_cost_usd"), v[1].pop("available_for_test_usd"))))))
        self.assertTrue(any("fits_deadline" in e for e in mutate(edit("comparisons_json", lambda v: v[1].update(fits_deadline=True, expected_result_date="2026-02-26")))))
        ctx = dataclasses.replace(CTX, result_deadline=date(2026, 2, 25))
        r = good_row(); v = json.loads(r["comparisons_json"]); v[1].update(fits_deadline=False, expected_result_date="2026-02-26"); r["comparisons_json"] = json.dumps(v)
        self.assertEqual(asm.validate_row(r, ctx), [])
        v[1]["fits_deadline"] = True; r["comparisons_json"] = json.dumps(v)
        self.assertTrue(asm.validate_row(r, ctx))

    def test_allowance_is_part_of_the_budget_flag(self):
        ctx = dataclasses.replace(CTX, allowance=45)
        self.assertTrue(any("fits_budget" in e for e in asm.validate_row(good_row(), ctx)))

    def test_creative_must_point_at_an_inspected_case_ad_with_a_reference_and_known_source(self):
        rec = {"ad_variant_id": "ad_12", "element": "opening", "proposed_change": "c", "reference": "00:03"}
        self.assertTrue(any("not inspected" in e for e in mutate(edit("creative_recommendations_json", lambda v: v.append(rec)))))
        ok = dict(rec, ad_variant_id="ad_13", source_id="video-segment_02")
        self.assertEqual(mutate(edit("creative_recommendations_json", lambda v: v.append(ok))), [])
        self.assertTrue(any("without a reference" in e for e in mutate(edit("creative_recommendations_json", lambda v: v.append(dict(ok, reference=""))))))
        self.assertTrue(any("source_id" in e for e in mutate(edit("creative_recommendations_json", lambda v: v.append(dict(ok, source_id="video-segment_9"))))))
        self.assertEqual(mutate(edit("creative_recommendations_json", lambda v: v.append({"ad_variant_id": None, "element": "new", "proposed_change": "c"}))), [])   # new idea

    def test_rationale_rules(self):
        self.assertTrue(any("unknown id" in e for e in mutate(lambda r: r.update(rationale="Fund ad_12 and scope_999."))))
        self.assertTrue(any("as confirmed" in e for e in mutate(lambda r: r.update(rationale="ad_13 in scope_110 has confirmed results."))))
        self.assertEqual(mutate(lambda r: r.update(rationale="ad_13 in scope_110 is pending, not confirmed.")), [])
        self.assertTrue(any("empty" in e for e in mutate(lambda r: r.update(rationale=" "))))

    def test_metric_status_rules(self):
        self.assertTrue(any("pending/unavailable" in e for e in mutate(edit("decision_metrics_json", lambda v: v[0]["primary"].update(status="pending")))))
        self.assertTrue(any("meets_limit" in e for e in mutate(edit("decision_metrics_json", lambda v: v[0]["secondary"].update(status="pending", value=None)))))

    def test_columns_and_json_shapes(self):
        r = good_row(); r.pop("rationale")
        self.assertTrue(asm.validate_row(r, CTX)[0].startswith("columns"))
        self.assertTrue(any("array of objects" in e for e in mutate(lambda r: r.update(allocations_json='{"a":1}'))))
        self.assertTrue(any("not valid JSON" in e for e in mutate(lambda r: r.update(comparisons_json="[oops"))))

    def test_writer_refuses_the_official_output_and_writes_exact_header(self):
        root = Path(DS.root).parent
        with self.assertRaises(PermissionError):
            asm.write_csv([good_row()], root / "output.csv", root)
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "dev.csv"; asm.write_csv([good_row()], p, root)
            self.assertEqual(p.read_text(encoding="utf-8").splitlines()[0], ",".join(asm.COLUMNS)); self.assertNotIn(b"\r", p.read_bytes())


PACKET = {"case": "case_01", "budget_usd": 180, "cutoff": "2026-06-04", "objective": "cost_per_outcome", "secondary_limit": "x <= 10%",
          "funded": [{"ad": "ad_12", "scope": "scope_110", "region": "Boston", "usd": 120, "spend_usd": 36, "qualifying_outcomes": 4, "primary": {"name": "cost_per_outcome", "value": 9, "status": "confirmed"},
                      "secondary": {"name": "uninstall_rate", "value": 4, "status": "confirmed", "operator": "<=", "limit": 10, "meets_limit": True}}],
          "not_funded": [{"ad": "ad_13", "scope": "scope_110", "eligible_scope": True, "why": ["secondary_limit_failed"], "primary": {"value": 6, "status": "confirmed"},
                          "secondary": {"value": 12, "status": "confirmed", "meets_limit": False}}],
          "binding": ["scope:scope_110"], "rollout_total_usd": 120, "unallocated_usd": 60, "unallocated_reason": "no further supported room", "comparisons": [{"id": "ab-test_01", "verdict": "whole_ad", "winner_arm": None, "finding": "f"}],
          "test": None, "creative": [], "conditions": [], "pending": ["ad_14@scope_110"], "assumptions": []}


class Rationale(unittest.TestCase):
    def test_pending_check_is_clause_scoped_and_ignores_hypotheticals(self):
        # ad_12 and scope_29 appear in one sentence but name different options; a hypothetical is not a claim
        self.assertEqual(syn.pending_as_confirmed("ad_12 in Boston at scope_110 got $55 and ad_13 in Seattle at scope_29 got $110, with confirmed rates.", ["ad_12@scope_29"]), [])
        self.assertEqual(syn.pending_as_confirmed("A confirmed result for ad_136 at scope_27 could change the recommendation.", ["ad_136@scope_27"]), [])
        self.assertTrue(syn.pending_as_confirmed("ad_12 in scope_29 has a confirmed uninstall rate of 4%.", ["ad_12@scope_29"]))

    def test_numbers_and_ids_must_come_from_the_packet(self):
        self.assertEqual(syn.verify("Fund ad_12 with $120 of $180; $60 stays unallocated.", PACKET, False), [])
        self.assertTrue(any("number" in e for e in syn.verify("Fund ad_12 with $125.", PACKET, False)))               # inconsistent figure
        self.assertTrue(any("id not in packet" in e for e in syn.verify("Fund ad_99.", PACKET, False)))

    def test_pending_is_never_confirmed_and_causal_claims_need_an_isolating_comparison(self):
        self.assertTrue(any("pending" in e for e in syn.verify("ad_14 in scope_110 has confirmed results.", PACKET, False)))
        self.assertEqual(syn.verify("ad_14 in scope_110 is still pending, not confirmed.", PACKET, False), [])
        self.assertTrue(any("causal" in e for e in syn.verify("The video caused the lift.", PACKET, False)))
        self.assertEqual(syn.verify("The video caused the lift.", PACKET, True), [])

    def test_a_confirmed_result_in_another_scope_of_the_same_ad_is_not_flagged(self):
        self.assertEqual(syn.verify("ad_12 in scope_110 has confirmed results, while ad_14 in scope_110 is pending.", PACKET, False), [])
        self.assertTrue(syn.verify("ad_14 in scope_110 has confirmed results.", PACKET, False))

    def test_template_is_deterministic_and_passes_its_own_verifier(self):
        t = syn.template_rationale(PACKET)
        self.assertEqual(t, syn.template_rationale(PACKET)); self.assertEqual(syn.verify(t, PACKET, False), [])
        self.assertIn("$60 of $180", t)

    def test_bad_model_text_falls_back_to_the_template_and_failure_is_recorded(self):
        class L:
            def __init__(self, text): self.text = text
            def call(self, **kw): return NS(parsed={"rationale": self.text})
        out = syn.synthesize(L("Allocate $999 to ad_12."), "m", PACKET, [], "case_01")
        self.assertEqual((out["method"], out["text"]), ("template", syn.template_rationale(PACKET))); self.assertTrue(out["errors"])
        ok = syn.synthesize(L("ad_12 gets $120 because its confirmed results meet the limit."), "m", PACKET, [], "case_01")
        self.assertEqual(ok["method"], "llm")
        class Down:
            def call(self, **kw): raise InferenceUnavailable("down")
        d = syn.synthesize(Down(), "m", PACKET, [], "case_01")
        self.assertEqual((d["method"], d["failure"]["stage"]), ("template", "synthesis"))


class ReviewRegressions(Harness):
    def test_window_phrase_gates_the_secondary_only_when_the_quote_names_it(self):
        self.assertFalse(window_ties_to_secondary("complete within seven days of the ad click", "number_transfer_failure_rate"))
        self.assertTrue(window_ties_to_secondary("the seven-day uninstall rate", "seven_day_uninstall_rate"))

    def test_quote_pairings_and_dates_are_checked(self):
        q = "effective on 2026-12-15 are $22 for ad_09 and $25 for ad_11."
        self.assertEqual(nearest_amount_to("ad_09", q), Decimal(22)); self.assertEqual(nearest_amount_to("ad_11", q), Decimal(25))
        self.assertTrue(date_in_text(date(2026, 12, 15), q)); self.assertFalse(date_in_text(date(2026, 12, 30), q))
        self.assertTrue(date_in_text(date(2026, 1, 28), "Start January 28."))

    def test_unsupported_limit_quote_never_loosens_a_cap(self):
        row = LimitRow("ad-limit_1", "s", "a", Decimal(40), None, date(2026, 1, 1), date(2026, 1, 1), "Signed cap of $40 for the rollout.")
        class L:
            def call(self, **kw): return NS(parsed={"items": [{"limit_id": "ad-limit_1", "applies": False, "limits_spend": False, "is_indivisible_block": False, "contribution_per_outcome_usd": None, "quote": "never in the record"}]})
        li = LLMLimitInterpreter(L(), "m", "case_x", None)
        out = li.interpret([row])["ad-limit_1"]
        self.assertEqual((out.method, out.applies, out.limits_spend), ("fallback", True, True))
        self.assertEqual(li.failures[0]["kind"], "unsupported_quote")

    def test_unclear_definition_is_never_counted_as_confirmed(self):
        class Unclear:
            def assess(self, definitions, rule, event): return {d: Assessment("unclear", "cannot tell", "llm") for d in definitions}
        ev = Retriever(DS, request("case_54"), Unclear()).gather()
        withdef = [s for s in ev.outcomes.values() if s.definition]
        self.assertTrue(withdef); self.assertTrue(all(s.observation.status is not Status.CONFIRMED for s in withdef))

    def test_future_comparison_reports_are_invisible(self):
        req = dataclasses.replace(request("case_01"), as_of=date(2026, 5, 27))        # comparison reported 2026-06-03
        self.assertEqual(Retriever(DS, req).comparisons(), [])

    def test_exact_fallback_is_wall_clock_bounded_and_flagged(self):
        items = {(f"a{i}", "s"): A.Item((f"a{i}", "s"), Fraction(3 - i % 3, 1 + i), 200, None, True) for i in range(4)}
        k = sorted(items)
        groups = [A.CapGroup("g1", frozenset(k[:3]), 150), A.CapGroup("g2", frozenset(k[1:]), 140), A.CapGroup("g3", frozenset([k[0], k[3]]), 120)]
        t = time.time(); s = A.solve(A.Problem(120, items, groups, None))
        self.assertLess(time.time() - t, 30); self.assertIs(s.optimal, False)
        A.check_feasible(A.Problem(120, items, groups, None), s)                      # asserts internally; no violation

    def test_dataset_close_releases_connections_and_reopens_lazily(self):
        from agent.data import Dataset
        ds = Dataset(DS.root)
        n = len(ds.query("case_scopes", "select scope_id from case_scopes limit 3"))
        ds.close()
        self.assertEqual(len(ds.query("case_scopes", "select scope_id from case_scopes limit 3")), n)
        with Dataset(DS.root) as d2:
            d2.query("ads", "select ad_id from ads limit 1")

    def test_ledger_reconcile_is_marked_and_never_invents_counts(self):
        r = self.runner(StandIn())
        self.store.ledger.reconcile({"stage": "diag", "model": "m", "case_id": "c", "prompt_tokens": 10, "completion_tokens": 5, "ok": False, "note": "copied from printed output"})
        s = self.store.ledger.summary()
        self.assertEqual(sum(m["reconciled_calls"] for m in s.values()), 1)
        e = [x for x in self.store.ledger.read() if x.get("reconciled")][0]
        self.assertEqual((e["kind"], e["reconciled"]), ("real_call", True))

    def test_pilot_and_scored_modes_cannot_read_samples_or_overwrite_the_official_file(self):
        from agent.runtime import RunStore
        r = self.runner(StandIn())
        pilot = RunStore(self.root, "p1", "pilot")
        self.assertEqual(pilot.purpose, "pilot"); self.assertIn("pilot", str(pilot.root))
        rr = type(r)(DS, self.settings, pilot, self.llm)
        res = rr.run_one("case_01")                                   # a sample case id: not visible outside dev mode
        self.assertEqual((res.status, res.error["kind"]), (FAILED, "unknown_case"))

    def test_null_cap_policy_budget_vs_unfunded(self):
        from tests.helpers import decide_offline
        from agent.config import Settings
        scope = next(r for r in DS.query("case_scopes", "select case_id from case_scopes where eligible=1 and max_spend_usd is null and case_id is not null limit 1"))
        cid = scope["case_id"]
        from agent.assess import fallback_limits
        from agent.decision import build_decision
        from agent.interpret import build_catalog
        from agent.spec import build_spec
        req = request(cid, include_samples=False)
        def run(policy):
            rt = Retriever(DS, req); spec, _ = build_spec(req, {}, build_catalog(rt), method="llm"); ev = rt.gather()
            return build_decision(req, ev, rt, spec, fallback_limits(ev.all_limit_rows), [], rt.option_deliveries(), policy)
        b, u = run("budget"), run("unfunded")
        self.assertTrue(any("assumption R24" in n for n in b.notes))
        self.assertGreaterEqual(b.rollout_total, u.rollout_total)
        self.assertTrue(any("cap_unknown" in str(w) for w in u.solution.item_notes.values()) or u.rollout_total <= b.rollout_total)


class Checkpoints(Harness):
    def test_corrupted_checkpoint_is_redone_not_trusted(self):
        r = self.runner(StandIn({"shared cap": CAP_EXTRACTION}))
        first = r.run_one("case_82")
        self.assertIn(first.status, FINISHED)
        p = self.store.checkpoint_path("case_82")
        p.write_text(p.read_text(encoding="utf-8")[:200], encoding="utf-8")        # torn write
        again = self.runner(StandIn({"shared cap": CAP_EXTRACTION}), "t1").run_one("case_82")
        self.assertIn(again.status, FINISHED); self.assertIsNotNone(again.decision)

    def test_checkpoint_from_another_configuration_is_ignored(self):
        r = self.runner(StandIn())
        r.run_one("case_82")
        c = json.loads(self.store.checkpoint_path("case_82").read_text(encoding="utf-8")); c["config_hash"] = "other"
        self.store.checkpoint_path("case_82").write_text(json.dumps(c), encoding="utf-8")
        self.assertIsNone(self.store.load_checkpoint("case_82", r.chash))

    def test_assembled_row_is_valid_and_checkpointed_for_a_completed_case(self):
        r = self.runner(StandIn())
        res = r.run_one("case_01")
        self.assertIn(res.status, FINISHED, res.failures)
        self.assertEqual(res.validation, [])
        self.assertEqual(list(res.row), asm.COLUMNS)
        cmp_ = json.loads(res.row["comparisons_json"])
        self.assertEqual([c["comparison_id"] for c in cmp_ if c["status"] == "analyzed"], ["ab-test_01"])
        self.assertTrue(all(isinstance(json.loads(res.row[c]), list) for c in asm.COLUMNS if c.endswith("_json")))
        again = self.runner(StandIn(), "t1").run_one("case_01")
        self.assertEqual(again.row, res.row)                                          # row survives the checkpoint round trip
        self.assertTrue((self.store.root / "traces" / "case_01.jsonl").is_file())

    def test_unexpected_exception_in_one_case_becomes_a_failed_checkpoint_not_a_batch_abort(self):
        r = self.runner(StandIn())
        import agent.pipeline as P
        orig = P.run_case
        P.run_case = lambda *a, **k: (_ for _ in ()).throw(TypeError("boom"))
        try:
            res = r.run(["case_82", "case_01"])
        finally:
            P.run_case = orig
        self.assertEqual([x.status for x in res], [FAILED, FAILED]); self.assertEqual(res[0].error["kind"], "TypeError")


if __name__ == "__main__":
    unittest.main()
