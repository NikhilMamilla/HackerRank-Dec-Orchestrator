"""Inference client, cache, ledger, budgets and run store, against a scripted mock provider (no network)."""
import json
import random
import tempfile
import threading
import unittest
from pathlib import Path

from agent.config import load_settings
from agent.errors import BudgetExceeded, InferenceRateLimited, InferenceSchemaError, InferenceTimeout, InferenceUnavailable
from agent.llm import LLMClient, NvidiaProvider, ProviderResponse, RateLimiter
from agent.runtime import BudgetTracker, ContentCache, Ledger, RunStore, atomic_write, canonical, sha256_hex

SCHEMA = {"type": "object", "properties": {"answer": {"type": "integer", "minimum": 0}}, "required": ["answer"], "additionalProperties": False}
SECRET = "FAKE-TEST-KEY-0123456789"


def ok(content, pt=10, ct=5):
    return ProviderResponse(200, {"choices": [{"message": {"content": content}, "finish_reason": "stop"}],
                                  "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct}})


class Scripted:
    """Plays a list of responses/exceptions in order; records every payload."""
    def __init__(self, script):
        self.script, self.payloads, self.lock = list(script), [], threading.Lock()

    def complete(self, payload, timeout):
        with self.lock:
            self.payloads.append(payload)
            item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.settings = load_settings(runtime_dir=self.root, max_attempts=4)
        self.sleeps = []

    def tearDown(self):
        self.tmp.cleanup()

    def client(self, script, **budget):
        self.provider = Scripted(script)
        self.ledger = Ledger(self.root / "usage.jsonl", "t")
        self.cache = ContentCache(self.root / "cache")
        b = dict(max_calls=100, max_tokens=10**6, max_seconds=1e6, max_calls_per_case=50)
        b.update(budget)
        self.budget = BudgetTracker(**b)
        return LLMClient(self.provider, self.settings, self.cache, self.ledger, self.budget, limiter=RateLimiter(10**6, 4),
                         sleep=self.sleeps.append, rng=random.Random(0))

    def call(self, c, user="q", **kw):
        return c.call(role="r", model="m", system="s", user=user, schema_name="t", schema=SCHEMA, prompt_version="v1", max_tokens=50,
                      case_id=kw.pop("case_id", "case_x"), stage="unit", **kw)


class ClientBehaviour(Base):
    def test_success_caches_and_second_call_is_a_cache_hit_without_provider(self):
        c = self.client([ok('{"answer": 3}')])
        r1, r2 = self.call(c), self.call(c)
        self.assertEqual((r1.parsed, r1.cache_hit), ({"answer": 3}, False))
        self.assertEqual((r2.parsed, r2.cache_hit), ({"answer": 3}, True))
        self.assertEqual(len(self.provider.payloads), 1)
        s = self.ledger.summary()["m"]
        self.assertEqual((s["real_calls"], s["cache_hits"], s["prompt_tokens"], s["completion_tokens"]), (1, 1, 10, 5))

    def test_cache_key_depends_on_every_input(self):
        base = ("m", "v1", SCHEMA, "s", "u", {"temperature": 0})
        k = LLMClient.cache_key(*base)
        self.assertNotEqual(k, LLMClient.cache_key("m2", *base[1:]))
        self.assertNotEqual(k, LLMClient.cache_key(base[0], "v2", *base[2:]))
        self.assertNotEqual(k, LLMClient.cache_key(*base[:2], {**SCHEMA, "title": "x"}, *base[3:]))
        self.assertNotEqual(k, LLMClient.cache_key(*base[:3], "s2", *base[4:]))
        self.assertNotEqual(k, LLMClient.cache_key(*base[:4], "u2", base[5]))

    def test_429_then_success_counts_a_retry_and_failed_call(self):
        c = self.client([ProviderResponse(429, {}, headers={"retry-after": "3"}), ok('{"answer": 1}')])
        r = self.call(c)
        self.assertEqual((r.parsed, r.attempts), ({"answer": 1}, 2))
        self.assertEqual(self.sleeps, [3.0])                       # Retry-After honoured
        s = self.ledger.summary()["m"]
        self.assertEqual((s["real_calls"], s["retries"], s["failed_calls"]), (2, 1, 1))

    def test_timeout_and_unavailable_are_retried_then_raise_retryable_error(self):
        c = self.client([InferenceTimeout("t")] * 4)
        with self.assertRaises(InferenceTimeout) as cm:
            self.call(c)
        self.assertTrue(cm.exception.retryable)
        self.assertEqual(len(self.provider.payloads), 4)
        self.assertEqual(len(self.sleeps), 3)                      # no sleep after the final attempt
        self.assertEqual(self.ledger.summary()["m"]["failed_calls"], 4)

    def test_persistent_429_raises_rate_limited(self):
        c = self.client([ProviderResponse(429, {})] * 4)
        with self.assertRaises(InferenceRateLimited):
            self.call(c)

    def test_non_retryable_http_error_fails_immediately(self):
        c = self.client([ProviderResponse(400, {"error": "bad"})])
        with self.assertRaises(Exception) as cm:
            self.call(c)
        self.assertFalse(getattr(cm.exception, "retryable", False))
        self.assertEqual(len(self.provider.payloads), 1)

    def test_schema_repair_succeeds_on_second_attempt(self):
        c = self.client([ok('{"answer": "three"}'), ok('{"answer": 3}')])
        r = self.call(c)
        self.assertTrue(r.repaired)
        self.assertEqual(r.parsed, {"answer": 3})
        self.assertIn("invalid", self.provider.payloads[1]["messages"][-1]["content"])

    def test_two_schema_failures_raise_and_are_not_cached(self):
        c = self.client([ok("not json"), ok('{"answer": -1}')])
        with self.assertRaises(InferenceSchemaError):
            self.call(c)
        self.assertEqual(list(self.cache.root.rglob("*.json")) if self.cache.root.exists() else [], [])

    def test_truncated_looping_reply_is_not_echoed_back_in_the_retry(self):
        cut = ProviderResponse(200, {"choices": [{"message": {"content": '{"answer": 1, "answer": 1, "ans'}, "finish_reason": "length"}], "usage": {"prompt_tokens": 9, "completion_tokens": 50, "total_tokens": 59}})
        c = self.client([cut, ok('{"answer": 4}')])
        self.assertEqual(self.call(c).parsed, {"answer": 4})
        retry_msgs = self.provider.payloads[1]["messages"]
        self.assertNotIn("assistant", [m["role"] for m in retry_msgs])
        self.assertIn("cut off", retry_msgs[-1]["content"])

    def test_code_fenced_json_is_accepted(self):
        c = self.client([ok('```json\n{"answer": 2}\n```')])
        self.assertEqual(self.call(c).parsed, {"answer": 2})

    def test_missing_usage_is_recorded_as_unreported_never_estimated(self):
        c = self.client([ProviderResponse(200, {"choices": [{"message": {"content": '{"answer": 1}'}}]})])
        self.call(c)
        s = self.ledger.summary()["m"]
        self.assertEqual((s["calls_without_usage"], s["prompt_tokens"], s["completion_tokens"]), (1, 0, 0))

    def test_call_budget_stops_before_the_provider_is_touched(self):
        c = self.client([ok('{"answer": 1}'), ok('{"answer": 2}')], max_calls=1)
        self.call(c, user="a")
        with self.assertRaises(BudgetExceeded):
            self.call(c, user="b")
        self.assertEqual(len(self.provider.payloads), 1)

    def test_per_case_and_token_budgets(self):
        c = self.client([ok('{"answer": 1}'), ok('{"answer": 2}')], max_calls_per_case=1)
        self.call(c, user="a", case_id="c1")
        with self.assertRaises(BudgetExceeded):
            self.call(c, user="b", case_id="c1")
        self.call(c, user="b", case_id="c2")                      # other case unaffected
        c2 = self.client([ok('{"answer": 1}')], max_tokens=10)    # reserve (max_tokens=50) would exceed
        with self.assertRaises(BudgetExceeded):
            self.call(c2)

    def test_payload_has_strict_schema_and_no_credentials(self):
        c = self.client([ok('{"answer": 1}')])
        self.call(c)
        p = self.provider.payloads[0]
        self.assertTrue(p["response_format"]["json_schema"]["strict"])
        self.assertEqual(p["temperature"], 0)
        self.assertNotIn("nvapi", json.dumps(p))


class CacheAndStore(Base):
    def test_corrupt_cache_entry_is_quarantined_and_treated_as_a_miss(self):
        cache = ContentCache(self.root / "c")
        cache.put("ab" + "0" * 62, {"parsed": {"answer": 1}}, {})
        p = cache._path("ab" + "0" * 62)
        rec = json.loads(p.read_text(encoding="utf-8"))
        rec["value"]["parsed"]["answer"] = 999                    # tamper without fixing the checksum
        p.write_text(json.dumps(rec), encoding="utf-8")
        self.assertIsNone(cache.get("ab" + "0" * 62))
        self.assertEqual(cache.corrupt, 1)
        self.assertTrue(p.with_suffix(".corrupt").is_file())
        p2 = cache._path("cd" + "1" * 62)
        cache.put("cd" + "1" * 62, {"x": 1}, {})
        p2.write_text("{truncated", encoding="utf-8")
        self.assertIsNone(cache.get("cd" + "1" * 62))

    def test_atomic_write_leaves_no_partial_file_and_replaces_whole(self):
        p = self.root / "a" / "f.json"
        atomic_write(p, "one")
        atomic_write(p, "two")
        self.assertEqual(p.read_text(encoding="utf-8"), "two")
        self.assertEqual([x.name for x in p.parent.iterdir()], ["f.json"])

    def test_checkpoint_roundtrip_hash_mismatch_and_torn_file(self):
        rs = RunStore(self.root, "r1", "dev")
        rs.save_checkpoint("c1", "h1", "completed", {"decision": {"a": 1}})
        self.assertEqual(rs.load_checkpoint("c1", "h1")["status"], "completed")
        self.assertIsNone(rs.load_checkpoint("c1", "OTHER"))      # config changed -> redo
        rs.checkpoint_path("c1").write_text("{torn", encoding="utf-8")
        self.assertIsNone(rs.load_checkpoint("c1", "h1"))
        self.assertIsNone(rs.load_checkpoint("never", "h1"))

    def test_scored_and_dev_stores_are_separate_directories(self):
        a, b = RunStore(self.root, "r", "dev"), RunStore(self.root, "r", "scored")
        self.assertNotEqual(a.root, b.root)
        with self.assertRaises(AssertionError):
            RunStore(self.root, "r", "other")

    def test_ledger_is_thread_safe_and_line_atomic(self):
        led = Ledger(self.root / "l.jsonl", "r")
        ts = [threading.Thread(target=lambda i=i: [led.record({"kind": "real_call", "model": "m", "ok": True, "i": i}) for _ in range(50)]) for i in range(8)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(len(led.read()), 400)

    def test_tracer_events_are_appended_live(self):
        rs = RunStore(self.root, "r", "dev")
        t = rs.tracer("case_1")
        t.stage("a", "ok")
        first = (rs.root / "traces" / "case_1.jsonl").read_text(encoding="utf-8").splitlines()
        t.tool("get_x", {"ad": "ad_1"}, ["delivery:1"], {"n": 1})
        second = (rs.root / "traces" / "case_1.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual((len(first), len(second)), (1, 2))
        self.assertEqual(json.loads(second[1])["source_ids"], ["delivery:1"])


class ProviderSecrecy(unittest.TestCase):
    def test_provider_scrubs_key_and_fails_closed_without_one(self):
        p = NvidiaProvider("https://example.invalid/v1", key=SECRET)
        self.assertEqual(p._scrub(f"oops {SECRET} leaked"), "oops *** leaked")
        with self.assertRaises(InferenceUnavailable):
            NvidiaProvider("https://example.invalid/v1", key="").complete({}, 1)

    def test_rate_limiter_blocks_when_window_is_full(self):
        now, slept = [0.0], []
        rl = RateLimiter(2, 1, clock=lambda: now[0], sleep=lambda s: (slept.append(s), now.__setitem__(0, now[0] + s)))
        for _ in range(3):
            rl.acquire()
        self.assertTrue(slept and sum(slept) >= 59.0)             # third request waited for the window to roll


if __name__ == "__main__":
    unittest.main()
