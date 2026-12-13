"""Multi-provider routing: prefix routing, payload adaptation, per-provider limiters, circuit-breaker chains. Stand-ins only (no network)."""
import json
import tempfile
import unittest
from pathlib import Path

from agent.config import load_settings
from agent.llm import LLMClient, OpenAICompatProvider, ProviderResponse, RateLimiter, RoutingProvider
from agent.runtime import BudgetTracker, ContentCache, Ledger

SCHEMA = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"], "additionalProperties": False}


def ok(x=1):
    return ProviderResponse(200, {"choices": [{"message": {"content": json.dumps({"x": x})}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 3, "total_tokens": 13}})


class Rec:
    def __init__(self, status=200):
        self.status, self.seen = status, []

    def complete(self, payload, timeout):
        self.seen.append(payload)
        return ok() if self.status == 200 else ProviderResponse(self.status, {})


class Multi(unittest.TestCase):
    def client(self, nv, groq):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        s = load_settings(runtime_dir=root, max_attempts=1)
        led = Ledger(root / "u.jsonl", "r")
        c = LLMClient(RoutingProvider(nv, {"groq": groq}), s, ContentCache(root / "c"), led, BudgetTracker(100, 10**6, 10**6, 50), limiter=RateLimiter(10**6, 2), sleep=lambda x: None)
        c.limiters["groq"] = RateLimiter(10**6, 2)
        return c, led

    def call(self, c, model, n=1):
        return c.call(role="r", model=model, system="s", user=f"u{n}", schema_name="t", schema=SCHEMA, prompt_version="v", max_tokens=50, case_id="case_1", stage="x")

    def test_prefix_routes_and_strips_and_adapts_the_payload(self):
        nv, gq = Rec(), Rec()
        c, led = self.client(nv, OpenAICompatProvider("groq", "https://x.invalid/v1", "k" * 12))
        gq = Rec(); c.provider.others["groq"] = gq
        self.call(c, "groq:llama-x")
        self.call(c, "nvidia/some-model", 2)
        self.assertEqual((len(gq.seen), len(nv.seen)), (1, 1))
        self.assertEqual(gq.seen[0]["model"], "llama-x")
        self.assertEqual([e["provider"] for e in led.read() if e["kind"] == "real_call"], ["groq", "nvidia"])

    def test_adapter_uses_json_mode_embeds_the_schema_and_drops_nvidia_only_fields(self):
        p = OpenAICompatProvider("openrouter", "https://x.invalid/v1", "k" * 12)
        out = p.adapt({"model": "m", "messages": [{"role": "system", "content": "S"}, {"role": "user", "content": "U"}], "chat_template_kwargs": {"enable_thinking": False},
                       "response_format": {"type": "json_schema", "json_schema": {"name": "t", "schema": SCHEMA, "strict": True}}}, "free-model:free")
        self.assertEqual(out["response_format"], {"type": "json_object"}); self.assertNotIn("chat_template_kwargs", out)
        self.assertIn('"required": ["x"]', out["messages"][0]["content"]); self.assertEqual(out["provider"]["allow_fallbacks"], False)

    def test_a_rate_limited_provider_cools_down_and_the_chain_falls_through_without_blocking_others(self):
        nv = Rec()
        c, led = self.client(nv, Rec(429))
        c.provider.others["groq"] = Rec(429)
        r = self.call(c, "groq:a|nvidia/b")
        self.assertEqual(r.model, "nvidia/b")
        self.assertTrue([e for e in led.read() if e["kind"] == "provider_cooldown" and e["provider"] == "groq"])
        n_groq = len(c.provider.others["groq"].seen)
        self.call(c, "groq:a|nvidia/b", 2)                      # cooling down: groq is not touched again
        self.assertEqual(len(c.provider.others["groq"].seen), n_groq)

    def test_unconfigured_provider_is_unavailable_not_a_crash(self):
        c, _ = self.client(Rec(), Rec())
        c.provider.others.pop("groq")
        r = self.call(c, "groq:a|nvidia/b")
        self.assertEqual(r.model, "nvidia/b")


if __name__ == "__main__":
    unittest.main()
