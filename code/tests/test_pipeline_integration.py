"""End-to-end orchestration tests with a scripted stand-in for the model provider.

The stand-in's answers are AUTHOR-WRITTEN fixtures that read like a model's reasoning about the request text; they are not
model output and do not show model quality (see the live smoke test for that). What is verified here is the agent's own
machinery: validation of model output against text and records, evidence tooling, constraint handling, state classification,
trace and ledger authenticity, and checkpoint resume. Expected allocations are derived by hand from the stated rules and the
records, not taken from the optimizer under test."""
import json
import math
import re
import tempfile
import threading
import unittest
from fractions import Fraction
from pathlib import Path

from agent.config import load_settings
from agent.errors import InferenceUnavailable
from agent.llm import LLMClient, ProviderResponse, RateLimiter
from agent.pipeline import COMPLETED, DEGRADED, FAILED, RECOVERED, RETRYABLE, Runner, config_hash
from agent.runtime import BudgetTracker, ContentCache, RunStore
from tests.helpers import DS, request


def reply(obj, pt=100, ct=40):
    return ProviderResponse(200, {"choices": [{"message": {"content": json.dumps(obj)}, "finish_reason": "stop"}],
                                  "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct}})


EMPTY_EXTRACTION = {"tasks": ["allocation"], "counting_rule": None, "stated_budget": None, "stated_secondary": None, "required_window_days": None,
                    "shared_caps": [], "unit_values": [], "min_evidence": None, "block_rule": None, "room_instruction": None, "booking_menu": None, "extra_gates": [], "conditions": [],
                    "test": None, "creative_targets": [], "reference_delivery": None, "comparison_objective": None, "ambiguities": []}


def extraction(**kw):
    return {**EMPTY_EXTRACTION, **kw}


class StandIn:
    """Dispatches on the requested schema name. `extractions` maps a marker found in the prompt to the extraction to return."""

    def __init__(self, extractions=None, limit_contrib=None, fail_with=None, resolver=None, kill_after=None, loop_models=()):
        self.extractions, self.limit_contrib, self.fail_with = extractions or {}, limit_contrib or {}, fail_with
        self.resolver, self.kill_after, self.loop_models = resolver, kill_after, set(loop_models)
        self.calls, self.by_schema, self.lock = 0, {}, threading.Lock()

    def complete(self, payload, timeout):
        name = payload["response_format"]["json_schema"]["name"]
        user = payload["messages"][-1]["content"]
        with self.lock:
            self.calls += 1
            self.by_schema[name] = self.by_schema.get(name, 0) + 1
            n = self.calls
        if self.kill_after is not None and n > self.kill_after:
            raise SystemExit("simulated interruption")          # BaseException: not swallowed by the pipeline
        if self.fail_with is not None:
            raise self.fail_with
        if name == "extraction" and payload["model"] in self.loop_models:      # degenerate looping output cut off by max_tokens
            return ProviderResponse(200, {"choices": [{"message": {"content": '{"tasks": ["allocation"], "shared_caps": [{"ads": ["ad_1"'}, "finish_reason": "length"}],
                                          "usage": {"prompt_tokens": 100, "completion_tokens": 1400, "total_tokens": 1500}})
        if name == "extraction":
            for marker, ex in self.extractions.items():
                if marker in user:
                    return reply(ex)
            return reply(EMPTY_EXTRACTION)
        if name == "definition_assessment":
            defs = re.findall(r"^(\d+)\. (.*)$", user, re.M)
            def cls(d):
                if re.search(r"rolling|placeholder|operational|export", d, re.I) and not re.search(r"signed|reconcil", d, re.I):
                    return "non_qualifying"
                return "pending" if re.search(r"still open|awaiting|not yet", d, re.I) else "qualifying"
            return reply({"items": [{"index": int(i), "class": cls(d), "reason": "scripted judgement"} for i, d in defs]})
        if name == "limit_interpretation":
            items = []
            for m in re.finditer(r"^(ad-limit_\d+) \| max_spend_usd=\S+ \| effective_on=\S+ \| reason: (.*)$", user, re.M):
                lid, reason = m.groups()
                c = self.limit_contrib.get(lid)
                items.append({"limit_id": lid, "applies": not re.search(r"supersede|earlier provisional", reason, re.I), "limits_spend": True,
                              "is_indivisible_block": bool(re.search(r"indivisible|no partial", reason, re.I)),
                              "contribution_per_outcome_usd": c[0] if c else None, "quote": c[1] if c else reason[:30]})
            return reply({"items": items})
        if name == "resolution":
            if isinstance(self.resolver, list):
                return reply(self.resolver.pop(0))
            return reply(self.resolver or {"action": "give_up", "requests": [], "extraction": None, "unresolved": ["scripted: cannot resolve"]})
        if name == "observation":                       # an author-written observation of the sampled frames (not model output)
            from tests.test_media_creative import obs_json
            n = sum(1 for p in payload["messages"][-1]["content"] if isinstance(p, dict) and p.get("type") == "image_url") if isinstance(payload["messages"][-1]["content"], list) else 1
            return reply(obs_json(max(1, n)))
        if name == "comparison_facts":                   # read the record text it is given (author-written reading, not model output)
            data = json.loads(user[len("<data>"):-len("</data>")])
            out = []
            for c in data:
                a0 = c["arms"][0]
                m = re.search(r"[^.]*\brandom[^.]*", " ".join(a["assignment_method"] for a in c["arms"]))
                out.append({"comparison_id": c["comparison_id"], "randomization": {"randomized": True, "quote": m.group(0).strip()} if m else None,
                            "changed": [{"attribute": "presentation_general", "description": "the presentation", "quote": a0["changed_element"][:40]}],
                            "held_fixed": [], "contamination": [], "unplanned_changes": [], "records_conflict": False, "copy_language": [], "visual_differences": []})
            return reply({"comparisons": out})
        if name == "test_terms":
            return reply({"rows": []})
        if name == "experiment_design":
            return reply({"needed": False, "why_not_needed": "scripted", "hypothesis": "", "control_label": "", "treatment_label": "", "base_ad_id": None, "scope_id": None,
                          "varied": [], "held_fixed": [], "outcome_phrase": "", "would_change_decision": False, "decision_relevance": ""})
        if name == "creative_recs":
            return reply({"recommendations": []})
        if name == "rationale":
            return reply({"rationale": "Funded the options whose results are confirmed and within the limit; the remaining budget stays unallocated."})
        raise AssertionError(f"unexpected schema {name}")


class Harness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def runner(self, standin, run_id="t1", cache=True):
        self.settings = load_settings(runtime_dir=self.root, max_concurrency=2, max_attempts=2)
        self.store = RunStore(self.root, run_id, "dev")
        cache_dir = self.root / "cache" / run_id            # per-run cache so a reference run cannot pre-warm another
        self.llm = LLMClient(standin, self.settings, ContentCache(cache_dir), self.store.ledger, BudgetTracker(1000, 10**7, 10**6, 20),
                             limiter=RateLimiter(10**6, 2), sleep=lambda s: None) if standin is not None else None
        return Runner(DS, self.settings, self.store, self.llm)

    def trace(self, case_id):
        p = self.store.root / "traces" / f"{case_id}.jsonl"
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]


CAP_EXTRACTION = extraction(shared_caps=[{"ads": ["ad_135", "ad_136"], "basis": "explicit", "versions": [
    {"amount_usd": 133, "effective_on": "2026-09-29", "quote": "The shared cap published and effective on 2026-09-29 was $133."},
    {"amount_usd": 110, "effective_on": "2026-10-05", "quote": "The shared cap published and effective on 2026-10-05 is $110."}]}])


class SharedCapAndBlocks(Harness):
    def test_shared_cap_with_effective_dated_versions_uses_the_latest(self):
        q82 = request("case_82").question
        r = self.runner(StandIn({"shared cap": CAP_EXTRACTION})).run_one("case_82")
        self.assertEqual(r.status, COMPLETED, r.failures)
        d = r.decision
        # hand derivation: per-ad caps 72 and 53 (latest rows), ad_135 is cheaper per outcome so it is filled first;
        # the latest shared cap (110, effective 10-05, supersedes 133) leaves 110-72=38 for ad_136; 15 stays unallocated
        self.assertEqual({(a["ad_variant_id"], a["allocation_usd"]) for a in d["allocations"]}, {("ad_135", 72), ("ad_136", 38)})
        self.assertEqual(d["unallocated_budget_usd"], 15)
        self.assertTrue(any(g["limit"] == 110 and sorted(g["members"]) == ["ad_135@scope_1381", "ad_136@scope_1382"] for g in d["groups"]))
        self.assertEqual(d["optimizer"]["optimal"], True)

    def test_model_repeating_the_cap_in_fragments_still_yields_the_correct_allocation(self):
        v133 = CAP_EXTRACTION["shared_caps"][0]["versions"][0]
        v110 = CAP_EXTRACTION["shared_caps"][0]["versions"][1]
        ent = lambda *vs: {"ads": ["ad_135", "ad_136"], "basis": "inferred", "versions": list(vs)}
        ex = extraction(shared_caps=[ent(v133, v110), ent(v110), ent(v133), ent(v110)])      # observed live: this made the first build double-count room
        r = self.runner(StandIn({"shared cap": ex})).run_one("case_82")
        self.assertEqual(r.status, COMPLETED, r.failures)
        self.assertEqual({(a["ad_variant_id"], a["allocation_usd"]) for a in r.decision["allocations"]}, {("ad_135", 72), ("ad_136", 38)})
        self.assertEqual(len([g for g in r.decision["groups"] if g["id"].startswith("shared:")]), 1)

    def test_independent_post_check_catches_a_violated_shared_cap(self):
        from types import SimpleNamespace as NS
        from datetime import date
        from agent.pipeline import _verify_shared_caps
        from agent.spec import CapVersion, SharedCap
        cap = SharedCap(("a", "b"), (CapVersion(133, date(2026, 9, 29), "q"), CapVersion(110, date(2026, 10, 5), "q")), "explicit")
        mk = lambda alloc: NS(spec=NS(shared_caps=(cap,)), request=NS(as_of=date(2026, 10, 10)), solution=NS(allocations=alloc))
        _verify_shared_caps(mk({("a", "s1"): 72, ("b", "s2"): 38}))
        with self.assertRaises(AssertionError):
            _verify_shared_caps(mk({("a", "s1"): 72, ("b", "s2"): 53}))

    def test_unsupported_quote_is_rejected_and_disclosed_not_applied(self):
        ex = extraction(shared_caps=[{"ads": ["ad_135", "ad_136"], "basis": "explicit", "versions": [
            {"amount_usd": 90, "effective_on": "2026-10-05", "quote": "The shared cap was lowered to $90 by the client."}]}])
        r = self.runner(StandIn({"shared cap": ex})).run_one("case_82")
        self.assertEqual(sum(a["allocation_usd"] for a in r.decision["allocations"]) + r.decision["unallocated_budget_usd"], 125)
        self.assertFalse(any(g["limit"] == 90 for g in r.decision["groups"]))
        self.assertTrue(r.decision["spec"]["rejected"], "an invented cap must appear in spec.rejected")
        self.assertTrue(r.decision["spec"]["ambiguities"] or r.decision["degraded"])

    def test_indivisible_signed_block_booking_and_projection_floor(self):
        ex = extraction(block_rule={"max_blocks": 1, "partial_allowed": False, "quote": "Book at most one complete block at its signed amount."})
        r = self.runner(StandIn({"complete block": ex})).run_one("case_54")
        d = r.decision
        # hand derivation: floor(150*108/1453.08)=11 vs floor(71*156/1453.08)=7 -> book the $150 block; $10 left cannot fund the other block
        self.assertEqual([(a["ad_variant_id"], a["allocation_usd"]) for a in d["allocations"]], [("ad_41", 150)])
        self.assertEqual(d["unallocated_budget_usd"], 10)
        proj = {p["ad_variant_id"]: p["projected_outcomes"] for p in d["projections"]}
        self.assertEqual(proj, {"ad_41": math.floor(Fraction(150 * 108) / Fraction("1453.08")), "ad_42": math.floor(Fraction(71 * 156) / Fraction("1453.08"))})
        self.assertTrue(all(p["status"] == "projected" for p in d["projections"]))


class NetValueAndConditions(Harness):
    def test_contribution_from_limit_text_drives_net_value_and_may_leave_budget_unallocated(self):
        req = request("case_59")
        contrib = {"ad-limit_737": (9.2, "Contribution is $9.20 per qualifying order"), "ad-limit_739": (6.3, "Contribution is $6.30 per qualifying order")}
        r = self.runner(StandIn(limit_contrib=contrib)).run_one("case_59")
        self.assertEqual(r.status, COMPLETED, r.failures)
        d = r.decision
        m = {x["ad_variant_id"]: x for x in d["decision_metrics"]}
        inc = Fraction(str(req.incentive_cost_usd))
        net = {}
        for ad, c in (("ad_101", Fraction("9.20")), ("ad_102", Fraction("6.30"))):
            y, spend = Fraction(str(m[ad]["qualifying_outcomes"])), Fraction(str(m[ad]["spend_usd"]))
            proj = math.floor(Fraction(135) * y / spend)
            net[ad] = proj * (c - inc) - 135
        best = max(net, key=lambda a: net[a])
        got = {a["ad_variant_id"]: a["allocation_usd"] for a in d["allocations"]}
        if net[best] > 0:
            self.assertEqual(got, {best: 135})
        else:
            self.assertEqual(got, {})
            self.assertEqual(d["unallocated_budget_usd"], 135)
        self.assertTrue(all(x["primary"]["name"] == "net_value" for x in d["decision_metrics"]))

    def test_unsupported_contribution_is_not_trusted(self):
        contrib = {"ad-limit_737": (99.0, "Contribution is $9.20 per qualifying order"), "ad-limit_739": (6.3, "Contribution is $6.30 per qualifying order")}
        r = self.runner(StandIn(limit_contrib=contrib)).run_one("case_59")
        # the invented 99.0 is rejected and disclosed in the trace (not a stage failure: nothing was lost, the quote check did its job) and never used
        ev = [e for e in self.trace("case_59") if e.get("name") == "limit_interpretation"]
        self.assertTrue(ev and any(x["kind"] == "unsupported_contribution" for x in ev[0]["rejected"]))
        self.assertFalse([m for m in r.decision["decision_metrics"] if m["primary"]["value"] is not None and "99.0" in json.dumps(r.decision["notes"])])

    def test_conditional_test_gate_is_evaluated_from_records(self):
        ex = extraction(conditions=[{"kind": "settled_count_is_zero", "target_ad": "ad_46", "consequence": "propose_test",
                                     "quote": "Recommend a follow-up creative test for ad_46 only if the current cohort has a settled count of zero"}])
        r = self.runner(StandIn({"settled count of zero": ex})).run_one("case_55")
        gate = r.decision["test_gate"]["conditions"]
        self.assertEqual([(g["target_ad"], g["state"]) for g in gate], [("ad_46", "met")])
        self.assertEqual({a["ad_variant_id"]: a["allocation_usd"] for a in r.decision["allocations"]}, {"ad_47": 60})
        self.assertEqual(r.decision["unallocated_budget_usd"], 60)


class RecoveryRoutes(Harness):
    def test_extraction_loop_on_primary_model_is_recovered_by_the_fallback_model_and_disclosed(self):
        primary = load_settings().roles.extraction
        r = self.runner(StandIn({"shared cap": CAP_EXTRACTION}, loop_models={primary})).run_one("case_82")
        self.assertEqual(r.status, RECOVERED, r.failures)
        self.assertTrue(any(f["stage"] == "extract" and f.get("recovered") for f in r.failures))
        self.assertEqual({(a["ad_variant_id"], a["allocation_usd"]) for a in r.decision["allocations"]}, {("ad_135", 72), ("ad_136", 38)})
        self.assertTrue(any("recovered" in n for n in r.decision["notes"]))
        led = self.store.ledger.read()
        self.assertEqual([e["error_kind"] for e in led if e["kind"] == "real_call" and not e.get("ok")], ["schema_invalid", "schema_invalid"])

    def test_resolver_requests_evidence_through_a_whitelisted_tool_then_corrects_the_extraction(self):
        """first extraction misses the shared cap; the resolver asks for the limit rows (traced with its result reaching the next prompt) and returns the corrected extraction"""
        steps = [{"action": "request_evidence", "requests": [{"tool": "get_limits", "ad_id": "ad_135"}], "extraction": None, "unresolved": []},
                 {"action": "final", "requests": [], "extraction": CAP_EXTRACTION, "unresolved": []}]
        s = StandIn(resolver=steps)                                     # empty first extraction -> detector mismatch ("shared cap" in text)
        r = self.runner(s).run_one("case_82")
        self.assertEqual(r.status, COMPLETED, r.failures)
        self.assertEqual(s.by_schema.get("resolution"), 2)
        self.assertEqual({(a["ad_variant_id"], a["allocation_usd"]) for a in r.decision["allocations"]}, {("ad_135", 72), ("ad_136", 38)})
        tools = [e for e in self.trace("case_82") if e["type"] == "tool" and e["name"] == "get_limits"]
        self.assertTrue(tools and tools[0]["args"] == {"ad_id": "ad_135"})

    def test_resolver_cannot_call_tools_outside_the_whitelist(self):
        from agent.interpret import Toolbox
        from agent.retrieval import Retriever
        req = request("case_82")
        rt = Retriever(DS, req, None)
        self.assertEqual(Toolbox(rt).run("delete_everything", None), {"error": "unknown tool"})
        got = Toolbox(rt).run("get_deliveries", None)["deliveries"]
        self.assertTrue(got and all(d["date"] <= req.as_of.isoformat() for d in got))

    def test_both_models_looping_is_degraded_never_completed(self):
        s = load_settings().roles
        r = self.runner(StandIn(loop_models={s.extraction, s.resolver})).run_one("case_82")
        self.assertEqual(r.status, DEGRADED)
        self.assertTrue(any(d.startswith("extract") for d in r.decision["degraded"]))
        self.assertIn("extraction:not_llm", r.decision["degraded"])


class StatesTracesAndResume(Harness):
    def test_provider_down_gives_retryable_degraded_decision_never_completed(self):
        r = self.runner(StandIn(fail_with=InferenceUnavailable("down"))).run_one("case_82")
        self.assertEqual(r.status, RETRYABLE)
        self.assertIsNotNone(r.decision)
        self.assertTrue(r.decision["degraded"])
        self.assertTrue(any(f.get("retryable") for f in r.failures))

    def test_offline_mode_is_always_degraded(self):
        r = self.runner(None).run_one("case_01")
        self.assertEqual(r.status, DEGRADED)
        self.assertIn("extraction", " ".join(map(str, r.degraded)))

    def test_unknown_case_fails_cleanly(self):
        self.assertEqual(self.runner(None).run_one("case_does_not_exist").status, FAILED)

    def test_trace_is_live_complete_and_ledger_matches_provider(self):
        s = StandIn()
        r = self.runner(s).run_one("case_82")
        ev = self.trace("case_82")
        stages = [e["name"] for e in ev if e["type"] == "stage"]
        self.assertEqual(stages[0], "start")
        self.assertIn("interpret", stages); self.assertIn("evidence", stages); self.assertEqual(stages[-1], "done")
        self.assertEqual([e["seq"] for e in ev], list(range(1, len(ev) + 1)))
        llm_events = [e for e in ev if e["type"] == "llm"]
        self.assertEqual(len(llm_events), s.calls)                       # one trace event per real provider call
        summary = self.store.ledger.summary()
        tot = {k: sum(m[k] for m in summary.values()) for k in ("real_calls", "prompt_tokens", "completion_tokens", "cache_hits")}
        self.assertEqual(tot["real_calls"], s.calls)
        self.assertEqual(tot["prompt_tokens"], 100 * s.calls)            # provider-reported usage only
        self.assertEqual(tot["cache_hits"], 0)
        self.assertTrue(any(e["type"] == "tool" for e in ev), "retrieval tool calls must be traced with source ids")
        self.assertTrue(any(e.get("source_ids") for e in ev if e["type"] == "tool"))

    def test_checkpoint_resume_does_not_repeat_completed_work(self):
        s1 = StandIn()
        self.runner(s1).run(["case_82", "case_55"])
        first = s1.calls
        self.assertGreater(first, 0)
        s2 = StandIn()
        r2 = self.runner(s2).run(["case_82", "case_55"])
        self.assertEqual(s2.calls, 0, "completed cases must be served from checkpoints")
        self.assertTrue(all(x.decision is not None for x in r2))

    def test_interrupted_run_resumes_without_duplicating_provider_calls(self):
        ids = ["case_82", "case_55", "case_54"]
        full = StandIn()
        self.runner(full, "ref").run(ids)
        total_needed = full.calls
        # interrupted run: dies after some calls (sequential so the cut point is deterministic)
        self.settings = None
        dying = StandIn(kill_after=total_needed // 2)
        r = self.runner(dying, "resume")
        with self.assertRaises(SystemExit):
            for c in ids:
                r.run_one(c)
        done_before = dying.calls - 1                                    # the last call raised before completing
        resumed = StandIn()
        res = self.runner(resumed, "resume").run(ids)
        self.assertEqual(len(res), 3)
        # real calls over both runs must not exceed what one uninterrupted run needs (cache + checkpoints absorb repeats)
        self.assertLessEqual(done_before + resumed.calls, total_needed)
        led = self.store.ledger.read()
        keys = [e["cache_key"] for e in led if e["kind"] == "real_call" and e.get("ok")]
        self.assertEqual(len(keys), len(set(keys)), "an identical request was paid for twice")

    def test_config_change_invalidates_checkpoints(self):
        r = self.runner(None)
        r.run_one("case_01")
        h1 = config_hash(self.settings)
        h2 = config_hash(load_settings(runtime_dir=self.root, requests_per_minute=7))
        self.assertNotEqual(h1, h2)
        self.assertIsNone(self.store.load_checkpoint("case_01", h2))

    def test_retryable_is_always_rerun_and_degraded_only_on_explicit_recovery(self):
        self.runner(StandIn(fail_with=InferenceUnavailable("down"))).run_one("case_82")
        good = StandIn({"shared cap": CAP_EXTRACTION})
        r = self.runner(good, "t1")
        again = r.run_one("case_82")                                      # a plain run reruns RETRYABLE (model stages replay from the cache)
        self.assertGreater(good.calls, 0)
        self.assertEqual(again.status, COMPLETED, again.failures)
        again2 = r.run_one("case_82")                                     # COMPLETED is final: no new calls
        self.assertEqual(again2.status, COMPLETED)
        # DEGRADED (offline: no model reasoning) is kept by a plain run and rerun only by recover
        off = self.runner(None, "t2")
        self.assertEqual(off.run_one("case_82").status, DEGRADED)
        good2 = StandIn({"shared cap": CAP_EXTRACTION})
        r2 = self.runner(good2, "t2")
        self.assertEqual(r2.run_one("case_82").status, DEGRADED)
        self.assertEqual(good2.calls, 0)
        self.assertEqual(r2.run_one("case_82", recover=True).status, COMPLETED)


if __name__ == "__main__":
    unittest.main()
