"""Tests of the independent evaluator, the usage report and the finalization path."""
import itertools
import json
import random
import re
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from evaluation import judge as J
from evaluation import optimum
from evaluation.evaluate import evaluate_file, evaluate_row
from evaluation.reference import build
from evaluation.sources import Sources
from evaluation.usage import render

CODE = Path(__file__).resolve().parents[1]
SRC = Sources()


class Independence(unittest.TestCase):
    def test_evaluator_never_imports_agent_decision_logic(self):
        allowed = {"agent.config", "agent.llm", "agent.runtime"}        # transport, ledger and settings only (neutral utilities)
        for p in (CODE / "evaluation").glob("*.py"):
            for m in re.findall(r"^\s*(?:from|import)\s+(agent[\w.]*)", p.read_text(encoding="utf-8"), re.M):
                self.assertIn(m, allowed, f"{p.name} imports {m}")
                self.assertIn(p.name, ("__main__.py",), f"{p.name} must not import the agent at all")


class FalsePositives(unittest.TestCase):
    def test_worked_plans_have_no_verified_critical_or_major_finding(self):
        ids = [c for c, r in SRC.requests.items() if not r.scored]
        res = evaluate_file(SRC, SRC.dir / "sample_output.csv", ids)
        bad = {c: [f.code for f in e.findings if f.verified and f.severity in ("critical", "major")] for c, e in res["cases"].items()}
        self.assertEqual({c: v for c, v in bad.items() if v}, {})
        self.assertEqual({e.alloc_quality for e in res["cases"].values()}, {"optimal"})

    def test_reference_metrics_match_all_worked_metric_records(self):
        import csv
        csv.field_size_limit(10 ** 9)
        n = 0
        for r in csv.DictReader(open(SRC.dir / "sample_output.csv", encoding="utf-8", newline="")):
            ref = build(SRC, r["case_id"])
            for m in json.loads(r["decision_metrics_json"]):
                o = ref.options[(m["ad_variant_id"], m["scope"]["scope_id"])]
                self.assertEqual(m["primary"]["status"], o.primary_status)
                self.assertEqual(m["secondary"]["status"], o.sec_status)
                self.assertEqual(m["secondary"]["meets_limit"], o.meets)
                for part, v in (("primary", o.primary_value), ("secondary", o.sec_value)):
                    self.assertEqual(None if m[part]["value"] is None else Fraction(str(m[part]["value"])), None if v is None else __import__("evaluation.reference", fromlist=["r2"]).r2(v))
                n += 1
        self.assertEqual(n, 270)


class MutationSuite(unittest.TestCase):
    def test_every_applied_mutation_is_detected_and_no_valid_alternative_fails(self):
        from evaluation.validate import run
        with tempfile.TemporaryDirectory() as t:
            s = run(SRC, Path(t))
        self.assertEqual(s["totals"].get("missed", 0), 0, s["by_mutation"])
        self.assertEqual(s["totals"].get("detected_wrong_reason", 0), 0)
        self.assertEqual(s["false_positives"], [])
        # a detection must turn the case into FAIL; the only allowed exception is a sub-1 % (minor by design) inferior allocation
        self.assertEqual({k for k, v in s["by_mutation"].items() if v.get("detected_without_fail")}, {"inferior_allocation"})
        # every class must apply at least once; negative-value spending has no applicable baseline in the data (documented)
        self.assertEqual(s["classes_never_applied"], ["negative_value_spend"])


class LP(unittest.TestCase):
    def test_simplex_matches_brute_force_on_random_small_instances(self):
        rng = random.Random(7)
        for _ in range(12):
            keys = [("a", "s1"), ("b", "s1"), ("c", "s2")]
            lin = {k: (Fraction(rng.randint(1, 9), rng.randint(1, 9)), rng.choice([None, rng.randint(0, 12)])) for k in keys}
            groups = [(frozenset(keys[:2]), rng.randint(0, 15))]
            B = rng.randint(0, 20)
            best = max(sum(lin[k][0] * x for k, x in zip(keys, xs)) for xs in itertools.product(range(21), repeat=3)
                       if sum(xs) <= B and all(lin[k][1] is None or x <= lin[k][1] for k, x in zip(keys, xs)) and xs[0] + xs[1] <= groups[0][1])
            self.assertEqual(optimum.solve(optimum.Instance(B, lin, {}, groups)).value, best)


class Judge(unittest.TestCase):
    class Fake:
        def __init__(self, verdict, quote):
            self.verdict, self.quote, self.seen = verdict, quote, None

        def call(self, **kw):
            self.seen = kw["user"]
            out = {"findings": [{"criterion": c, "verdict": self.verdict, "evidence_quote": self.quote, "explanation": "x", "uncertainty": "medium"} for c in J.CRITERIA]}
            return type("R", (), {"parsed": out})()

    def row(self):
        import csv
        csv.field_size_limit(10 ** 9)
        return next(r for r in csv.DictReader(open(SRC.dir / "sample_output.csv", encoding="utf-8", newline="")) if r["case_id"] == "case_01")

    def test_packet_never_contains_agent_self_assessment(self):
        f = self.Fake("pass", "x")
        ev = evaluate_row(SRC, self.row(), None, J.Judge(f, "m"))
        for k in ("status", "degraded", "failures", "validation", "method", "confidence"):
            self.assertNotIn(f'"{k}"', f.seen)

    def test_judge_disagreement_is_uncertain_and_unquoted_verdicts_are_unjudged(self):
        q = build(SRC, "case_01").req.question.split(".")[0]
        ev = evaluate_row(SRC, self.row(), None, J.Judge(self.Fake("fail", q), "m"))
        sem = [f for f in ev.findings if f.layer == "semantic"]
        self.assertTrue(sem and all(not f.verified and f.severity == "uncertain" for f in sem))
        self.assertNotEqual(ev.verdict, "FAIL")
        ev = evaluate_row(SRC, self.row(), None, J.Judge(self.Fake("fail", "an invented quotation that is nowhere"), "m"))
        self.assertFalse([f for f in ev.findings if f.layer == "semantic"])
        self.assertTrue(all(ev.coverage[c] == "not_evaluated" for c in J.CRITERIA))


class UsageReport(unittest.TestCase):
    def test_unknown_usage_is_never_zero_and_cache_hits_are_not_calls(self):
        ents = [{"kind": "real_call", "model": "m", "stage": "x", "ok": True, "usage_reported": True, "prompt_tokens": 100, "completion_tokens": 20, "cache_key": "k1", "latency_s": 1.0},
                {"kind": "real_call", "model": "m", "stage": "x", "ok": False, "usage_reported": False, "cache_key": "k2"},
                {"kind": "cache_hit", "model": "m", "stage": "x", "cache_key": "k1"},
                {"kind": "output_rejected", "cache_key": "k1"}]
        md = render("t", [("r1", "dev", ents)], 2, {}, "note")
        self.assertIn("| m | agent | 2 | 1 | 1 | 0 | 1 | 100 | 20 | 120 | 1 |", md)
        self.assertIn("Calls with unknown usage: **1**", md)
        self.assertIn("not established", md)
        self.assertIn("100/20", md)                                 # replayed tokens of the cache hit, from its originating call
        md2 = render("t", [("r1", "dev", ents[:1])], 1, {"m": (1.0, 2.0)}, "note")
        self.assertIn("0.0001", md2)


class ReviewRegressions(unittest.TestCase):
    """Evaluator review findings F1-F3, F5, F7: valid citations must not fail; wording variants of credit must be caught."""

    def row(self, cid="case_01"):
        import csv
        csv.field_size_limit(10 ** 9)
        return next(r for r in csv.DictReader(open(SRC.dir / "sample_output.csv", encoding="utf-8", newline="")) if r["case_id"] == cid)

    def with_refs(self, extra, cid="case_01"):
        r = self.row(cid)
        refs = json.loads(r["evidence_refs_json"]) + extra
        return {**r, "evidence_refs_json": json.dumps(refs)}

    def bad(self, ev):
        return {f.code for f in ev.findings if f.verified and f.severity in ("critical", "major")}

    def test_funnel_report_and_arm_id_citations_are_valid(self):
        self.assertEqual(self.bad(evaluate_row(SRC, self.with_refs([{"source_id": "outcome-report_03", "detail": "install count"},
                                                                    {"source_id": "arm_01", "detail": "video arm"}]))), set())

    def test_limit_published_before_cutoff_but_effective_later_is_not_leakage(self):
        ref = build(SRC, "case_62")
        self.assertIn("ad-limit_139", ref.not_yet_effective)
        self.assertNotIn("ad-limit_139", ref.future_ids)

    def test_reviewer_credit_phrasings_on_a_multi_change_comparison_fail(self):
        for phrase in ("The new headline lowered cost per order, so the headline is the winning element.",
                       "Swapping in the lifestyle image is what made arm B cheaper."):
            r = self.row("case_32")
            c = json.loads(r["comparisons_json"])
            c[0]["finding"] += " " + phrase
            ev = evaluate_row(SRC, {**r, "comparisons_json": json.dumps(c)})
            self.assertIn("element_credit_without_isolation", self.bad(ev), phrase)

    def test_string_numbers_and_empty_held_fixed_are_contract_failures(self):
        r = self.row("case_01")
        a = json.loads(r["allocations_json"]); a[0]["allocation_usd"] = str(a[0]["allocation_usd"])
        self.assertIn("number_as_string", self.bad(evaluate_row(SRC, {**r, "allocations_json": json.dumps(a)})))

    def test_cache_hits_without_origin_make_replay_and_cost_unknown(self):
        ents = [{"kind": "real_call", "model": "m", "stage": "x", "ok": True, "usage_reported": True, "prompt_tokens": 10, "completion_tokens": 2, "cache_key": "a"},
                {"kind": "cache_hit", "model": "m", "stage": "x", "cache_key": "zzz"}]
        md = render("t", [("r", "scored", ents)], 1, {"m": (1.0, 1.0)}, "n")
        self.assertIn("| unknown | 1 |", md)
        self.assertIn("not established", md)


class Finalization(unittest.TestCase):
    def setUp(self):
        from agent.config import load_settings
        from agent.runtime import RunStore
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.settings = load_settings(runtime_dir=self.root)
        self.store = RunStore(self.root, "fz", "scored")

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, cid, status, validation=()):
        from agent.assemble import COLUMNS
        row = {c: "[]" for c in COLUMNS} | {"case_id": cid, "unallocated_budget_usd": "10", "rationale": "r"}
        self.store.save_checkpoint(cid, "h", status, {"row": row, "validation": list(validation)})

    def test_refuses_unfinished_missing_and_invalid_rows_and_never_writes_partial_output(self):
        from agent.finalize import FinalizationRefused, finalize
        self.put("case_1", "completed"); self.put("case_2", "degraded"); self.put("case_3", "completed", ["bad"])
        out = self.root / "x.csv"
        with self.assertRaises(FinalizationRefused) as e:
            finalize(self.store, self.settings, ["case_1", "case_2", "case_3", "case_4"], "h", out, self.root)
        self.assertEqual(len(e.exception.problems), 3)
        self.assertFalse(out.exists())

    def test_official_path_needs_flag_scored_purpose_and_authorisation(self):
        from agent.finalize import FinalizationRefused, finalize
        self.put("case_1", "completed")
        with self.assertRaises(FinalizationRefused) as e:
            finalize(self.store, self.settings, ["case_1"], "h", self.root / "output.csv", self.root, official=True)
        self.assertTrue(any("allow_scored_run" in p for p in e.exception.problems))
        self.assertFalse((self.root / "output.csv").exists())

    def test_official_file_needs_exactly_the_scored_set(self):
        from agent.finalize import FinalizationRefused, finalize
        from dataclasses import replace
        self.put("case_36", "completed")
        s = replace(self.settings, allow_scored_run=True)
        with self.assertRaises(FinalizationRefused) as e:
            finalize(self.store, s, ["case_36"], "h", self.root / "output.csv", self.root, official=True)
        self.assertTrue(any("exactly the 500 scored" in p for p in e.exception.problems))

    def test_writes_lf_utf8_rows_verbatim_when_everything_is_finished(self):
        from agent.finalize import finalize
        self.put("case_1", "completed"); self.put("case_2", "recovered")
        out = self.root / "ok.csv"
        r = finalize(self.store, self.settings, ["case_1", "case_2"], "h", out, self.root)
        b = out.read_bytes()
        self.assertEqual(r["rows"], 2)
        self.assertNotIn(b"\r\n", b)
        self.assertTrue(b.startswith(b"case_id,allocations_json,unallocated_budget_usd,"))


if __name__ == "__main__":
    unittest.main()


class BookingMenuEvaluation(unittest.TestCase):
    def row(self, cid, alloc, un):
        from agent.assemble import COLUMNS
        return {c: "[]" for c in COLUMNS} | {"case_id": cid, "allocations_json": json.dumps([{"ad_variant_id": a, "scope": {"scope_id": s}, "allocation_usd": v} for (a, s), v in alloc.items()]),
                                             "unallocated_budget_usd": str(un), "rationale": f"Booked the selected options; ${un} stays unallocated."}

    def scopes(self, cid):
        return {r["region"]: r["scope_id"] for r in SRC.q("case_scopes", "select scope_id, region from case_scopes where case_id=?", (cid,))}

    def codes(self, row):
        ev = evaluate_row(SRC, row)
        return {f.code for f in ev.findings if f.verified and f.severity in ("critical", "major")}, ev.alloc_quality

    def test_independent_enumeration_agrees_on_the_hand_derived_optima(self):
        s = self.scopes("case_293")
        c, q = self.codes(self.row("case_293", {("ad_13", s["Seattle"]): 60, ("ad_12", s["Boston"]): 60}, 0))
        self.assertEqual(q, "optimal"); self.assertNotIn("allocation_matches_no_feasible_menu_selection", c)
        s = self.scopes("case_442")
        c, q = self.codes(self.row("case_442", {("ad_13", s["Seattle"]): 42, ("ad_12", s["Boston"]): 58}, 20))
        self.assertEqual(q, "optimal")

    def test_overlapping_bundle_plus_standalone_and_inferior_choices_are_flagged(self):
        s = self.scopes("case_293")
        c, q = self.codes(self.row("case_293", {("ad_13", s["Seattle"]): 102, ("ad_12", s["Boston"]): 58}, 0))
        self.assertEqual(q, "infeasible")
        c, q = self.codes(self.row("case_293", {("ad_12", s["Boston"]): 60}, 60))
        self.assertEqual(q, "suboptimal"); self.assertIn("suboptimal_menu_selection", c)
        s = self.scopes("case_442")        # the Seattle video breaks the per-market 12% cap there
        c, q = self.codes(self.row("case_442", {("ad_13", s["Seattle"]): 60, ("ad_12", s["Boston"]): 60}, 0))
        self.assertEqual(q, "infeasible")


class ChallengeSetAndAdjudication(unittest.TestCase):
    from evaluation import challenge as CH

    def test_every_evidence_quote_exists_in_the_dataset_and_truths_are_balanced(self):
        its = self.CH.items(SRC)
        self.assertGreaterEqual(len(its), 24)
        self.assertEqual({i.id: self.CH.verify_evidence(SRC, i) for i in its if self.CH.verify_evidence(SRC, i)}, {})
        self.assertEqual({i.truth for i in its}, {"defect", "acceptable", "unresolved"})
        self.assertGreaterEqual(len({i.family for i in its}), 10)

    def test_candidate_rows_are_structurally_valid(self):
        for it in self.CH.items(SRC):
            ev = evaluate_row(SRC, it.row)
            self.assertFalse({f.code for f in ev.findings if f.severity == "critical" and f.layer == "deterministic" and f.code in
                              ("json_invalid", "bad_header", "json_not_array_of_objects", "number_as_string")}, it.id)

    class Scripted:
        """Judge stand-in that follows scripted verdicts per call (checks the adjudication path, not model quality)."""
        def __init__(self, verdict, quote, agrees=None):
            self.verdict, self.quote, self.agrees = verdict, quote, agrees
            self.calls = 0

        def call(self, **kw):
            self.calls += 1
            if kw["schema_name"] == "confirmation":
                return type("R", (), {"parsed": {"agrees": self.agrees, "explanation": "x"}})()
            return type("R", (), {"parsed": {"findings": [{"criterion": c, "verdict": self.verdict, "evidence_quote": self.quote, "explanation": "x", "uncertainty": "low"}
                                                           for c in J.CRITERIA]}})()

    def adjudicate(self, verdict, quote, agrees=None, confirm=True):
        it = next(i for i in self.CH.items(SRC) if i.id == "hold_test_pending_proposed")
        pk = J.build_packet(SRC, build(SRC, it.case_id), it.row)
        j = J.Judge(self.Scripted(verdict, quote, agrees), "m", "m2" if confirm else None)
        return {r["criterion"]: r["adjudication"] for r in j.adjudicate(pk, it.case_id)}

    def test_fail_with_verified_quote_and_second_opinion_is_confirmed(self):
        q = "only if the current cohort has a settled count of zero"
        self.assertEqual(set(self.adjudicate("fail", q, True).values()), {"confirmed_semantic_defect"})

    def test_fail_with_verified_quote_but_no_agreement_is_probable_and_actionable(self):
        q = "only if the current cohort has a settled count of zero"
        self.assertEqual(set(self.adjudicate("fail", q, False).values()), {"probable_defect"})
        self.assertEqual(set(self.adjudicate("fail", q, confirm=False).values()), {"probable_defect"})

    def test_unverifiable_quote_or_cannot_judge_is_unresolved_and_pass_is_acceptable(self):
        self.assertEqual(set(self.adjudicate("fail", "a sentence that is nowhere", True).values()), {"unresolved"})
        self.assertEqual(set(self.adjudicate("cannot_judge", "x", True).values()), {"unresolved"})
        self.assertEqual(set(self.adjudicate("pass", "only if the current cohort has a settled count of zero").values()), {"acceptable"})

    def test_probable_and_confirmed_findings_reach_the_recovery_plan_and_verdict(self):
        it = next(i for i in self.CH.items(SRC) if i.id == "hold_test_pending_proposed")
        q = "only if the current cohort has a settled count of zero"
        ev = evaluate_row(SRC, it.row, None, J.Judge(self.Scripted("fail", q, True), "m", "m2"))
        self.assertTrue([f for f in ev.findings if f.adjudication == "confirmed_semantic_defect" and f.verified and f.requirement == "semantic.instructions"])
        self.assertEqual(ev.verdict, "FAIL")
        self.assertFalse([f for f in ev.findings if f.verified and f.layer == "semantic" and f.requirement != "semantic.instructions"])      # other criteria: probable only
        ev = evaluate_row(SRC, it.row, None, J.Judge(self.Scripted("fail", q, False), "m", "m2"))
        self.assertTrue([f for f in ev.findings if f.adjudication == "probable_defect" and not f.verified])
        self.assertNotEqual(ev.verdict, "PASS")


class TextUnitValues(unittest.TestCase):
    def test_evaluator_reads_per_ad_unit_values_from_request_text_independently(self):
        ref = build(SRC, "case_36")
        self.assertEqual({a: float(v) for a, v in ref.text.unit_values.items()}, {"ad_09": 22.0, "ad_11": 25.0})
        o = ref.options[("ad_11", next(s for (a, s) in ref.options if a == "ad_11"))]
        self.assertEqual(o.unit_value, 25)
