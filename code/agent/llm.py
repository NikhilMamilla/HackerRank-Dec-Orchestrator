"""Reusable inference client: schema-validated JSON, bounded retries with jittered backoff, structured errors,
provider-reported token accounting, content-addressed cache. Credentials never leave the Authorization header."""
from __future__ import annotations

import base64
import http.client
import json
import random
import re
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Optional, Protocol

from . import jsonschema_lite
from .config import Settings, api_key
from .errors import (InferenceError, InferenceRateLimited, InferenceSchemaError, InferenceTimeout, InferenceUnavailable)
from .runtime import BudgetTracker, ContentCache, Ledger, canonical, sha256_hex


@dataclass
class ProviderResponse:
    status: int
    body: dict
    latency_s: float = 0.0
    headers: dict = field(default_factory=dict)


class ChatProvider(Protocol):
    def complete(self, payload: dict, timeout: float) -> ProviderResponse: ...


class NvidiaProvider:
    """OpenAI-compatible chat completions on the NVIDIA hosted endpoint (stdlib urllib)."""

    def __init__(self, base_url: str, key: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self._key = key if key is not None else api_key()

    def _scrub(self, s: str) -> str:
        return s.replace(self._key, "***") if self._key else s

    def complete(self, payload: dict, timeout: float) -> ProviderResponse:
        if not self._key:
            raise InferenceUnavailable("no API key configured (set NVIDIA_API_KEY in the git-excluded .env)")
        req = urllib.request.Request(self.base_url + "/chat/completions", data=json.dumps(payload).encode("utf-8"), method="POST",
                                     headers={"Authorization": "Bearer " + self._key, "Content-Type": "application/json", "Accept": "application/json", "User-Agent": "campaign-agent/1.0"})
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                status, raw, hdr = r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            status, raw, hdr = e.code, e.read(), dict(e.headers)
        except TimeoutError as e:
            raise InferenceTimeout("provider timeout") from e
        except (http.client.HTTPException, ConnectionError) as e:
            raise InferenceUnavailable(self._scrub(f"connection error: {type(e).__name__}")) from e
        except urllib.error.URLError as e:
            if isinstance(getattr(e, "reason", None), TimeoutError):
                raise InferenceTimeout("provider timeout") from e
            raise InferenceUnavailable(self._scrub(f"network error: {e.reason}")) from e
        try:
            body = json.loads(raw.decode("utf-8", "replace")) if raw else {}
        except ValueError:
            body = {"_raw": self._scrub(raw.decode("utf-8", "replace")[:300])}
        keep = {k: self._scrub(v) for k, v in hdr.items() if re.search(r"ratelimit|retry-after", k, re.I)}
        return ProviderResponse(status, body, time.monotonic() - t0, keep)


class OpenAICompatProvider(NvidiaProvider):
    """Another OpenAI-compatible chat endpoint (Groq, OpenRouter). Same transport; only the key, base URL and payload adaptation differ."""

    def __init__(self, name: str, base_url: str, key: str):
        super().__init__(base_url, key)
        self.name = name

    def adapt(self, payload: dict, model: str) -> dict:
        p = {k: v for k, v in payload.items() if k not in ("chat_template_kwargs", "response_format")}
        p["model"] = model
        schema = ((payload.get("response_format") or {}).get("json_schema") or {}).get("schema")
        p["response_format"] = {"type": "json_object"}              # portable JSON mode; the strict schema is enforced locally by _parse (with a bounded repair round)
        if schema is not None:
            msgs = [dict(m) for m in p["messages"]]
            msgs[0] = {**msgs[0], "content": msgs[0]["content"] + "\nReply with ONE JSON object that validates against this JSON Schema (all required keys, no extra keys, no prose):\n" + json.dumps(schema)}
            p["messages"] = msgs
        if self.name == "groq":                                        # reasoning models would spend the small per-minute token budget on hidden reasoning
            if "gpt-oss" in model:
                p["reasoning_effort"] = "low"
            elif "qwen" in model:
                p["reasoning_effort"] = "none"
            p["max_tokens"] = min(int(p.get("max_tokens", 800)), 1200)
        if self.name == "openrouter":
            p["provider"] = {"allow_fallbacks": False, "data_collection": "deny"}
        return p

    def complete(self, payload: dict, timeout: float) -> ProviderResponse:
        return super().complete(self.adapt(payload, payload["model"]), timeout)


class RoutingProvider:
    """Routes a payload by its model prefix: 'groq:<id>' and 'openrouter:<id>' go to those endpoints (prefix stripped); anything else is NVIDIA."""

    def __init__(self, nvidia: ChatProvider, others: Optional[dict] = None):
        self.nvidia, self.others = nvidia, others or {}

    @staticmethod
    def key_of(model: str) -> str:
        return model.split(":", 1)[0] if model.split(":", 1)[0] in ("groq", "openrouter") else "nvidia"

    def complete(self, payload: dict, timeout: float) -> ProviderResponse:
        k = self.key_of(payload["model"])
        if k == "nvidia":
            return self.nvidia.complete(payload, timeout)
        prov = self.others.get(k)
        if prov is None:
            raise InferenceUnavailable(f"provider {k} is not configured")
        return prov.complete({**payload, "model": payload["model"].split(":", 1)[1]}, timeout)


class RateLimiter:
    """Sliding-window requests-per-minute limiter shared by all threads, plus an in-flight cap."""

    def __init__(self, rpm: int, max_inflight: int, clock=time.monotonic, sleep=time.sleep):
        self.rpm, self.clock, self.sleep = rpm, clock, sleep
        self._stamps: list = []
        self._lock = threading.Lock()
        self.inflight = threading.Semaphore(max_inflight)

    def acquire(self):
        while True:
            with self._lock:
                now = self.clock()
                self._stamps = [t for t in self._stamps if now - t < 60.0]
                if len(self._stamps) < self.rpm:
                    self._stamps.append(now)
                    return
                wait = 60.0 - (now - self._stamps[0])
            self.sleep(max(wait, 0.05))


@dataclass
class LLMResult:
    parsed: dict
    model: str
    cache_hit: bool
    attempts: int
    prompt_tokens: Optional[int]
    completion_tokens: Optional[int]
    cache_key: str
    repaired: bool = False


class LLMClient:
    def __init__(self, provider: ChatProvider, settings: Settings, cache: ContentCache, ledger: Ledger, budget: BudgetTracker,
                 limiter: Optional[RateLimiter] = None, sleep=time.sleep, rng: Optional[random.Random] = None):
        self.provider, self.s, self.cache, self.ledger, self.budget = provider, settings, cache, ledger, budget
        self.limiter = limiter or RateLimiter(settings.requests_per_minute, settings.max_concurrency)
        self.limiters = {"nvidia": self.limiter}                    # per-provider windows: a throttled provider never blocks another
        self.cooldown: dict = {}                                    # provider -> monotonic time until which it is skipped (circuit breaker)
        self._lim_lock = threading.Lock()
        self.sleep, self.rng = sleep, rng or random.Random()

    @staticmethod
    def cache_key(model, prompt_version, schema, system, user, params) -> str:
        return sha256_hex(canonical({"model": model, "prompt_version": prompt_version, "schema_version": sha256_hex(canonical(schema))[:16],
                                     "system": system, "user": user, "params": params}))

    def limiter_for(self, model: str) -> "RateLimiter":
        k = RoutingProvider.key_of(model)
        lk = "nvidia" if k == "nvidia" else model                       # extra providers meter tokens per model: one limiter per model id
        with self._lim_lock:
            if lk not in self.limiters:
                rpm, conc = (self.s.provider_limits or {}).get(k, (20, 2))
                self.limiters[lk] = RateLimiter(rpm, conc)
            return self.limiters[lk]

    def call(self, *, model: str, **kw) -> "LLMResult":
        """`model` may be a chain 'groq:a|nvidia/b': the first provider that is not cooling down is used; a rate-limited, unavailable or timed-out
        provider is put in a cooldown (circuit breaker) and the next one in the chain takes the call."""
        chain = [m for m in model.split("|") if m]
        last = None
        for i, m in enumerate(chain):
            k = "nvidia" if RoutingProvider.key_of(m) == "nvidia" else m       # circuit breaker per model for extra providers, per endpoint for NVIDIA
            if time.monotonic() < self.cooldown.get(k, 0) and i < len(chain) - 1:
                continue
            try:
                return self._call_one(model=m, attempts=(1 if i < len(chain) - 1 else None), **kw)
            except (InferenceRateLimited, InferenceUnavailable, InferenceTimeout) as e:
                last = e
                self.cooldown[k] = time.monotonic() + 90
                if self.ledger:
                    self.ledger.record({"kind": "provider_cooldown", "provider": RoutingProvider.key_of(m), "model": m, "case_id": kw.get("case_id"), "stage": kw.get("stage"), "reason": type(e).__name__})
        raise last if last else InferenceUnavailable("no provider available")

    def _call_one(self, *, role: str, model: str, system: str, user: str, schema_name: str, schema: dict, prompt_version: str,
             max_tokens: int, case_id: Optional[str] = None, stage: str = "", thinking: bool = False, tracer=None,
             images: Optional[list] = None, attempts: Optional[int] = None) -> LLMResult:
        """images: optional [(label, bytes, mime)] sent with the user text. Their sha256 is part of the cache key (never the bytes)."""
        params = {"temperature": 0, "max_tokens": max_tokens, "thinking": thinking}
        if images:
            params["images"] = [[lab, sha256_hex(b), mime] for lab, b, mime in images]
        key = self.cache_key(model, prompt_version, schema, system, user, params)
        hit = self.cache.get(key)
        if hit is not None:
            self.ledger.record({"kind": "cache_hit", "case_id": case_id, "stage": stage, "role": role, "model": model, "cache_key": key})
            if tracer:
                tracer.event("llm", stage=stage, role=role, model=model, cache_hit=True, cache_key=key, output=hit["value"]["parsed"])
            return LLMResult(hit["value"]["parsed"], model, True, 0, None, None, key)

        if images:
            parts = [{"type": "text", "text": user}]
            for lab, b, mime in images:
                parts.append({"type": "text", "text": f"[{lab}]"})
                parts.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64," + base64.b64encode(b).decode("ascii")}})
            messages = [{"role": "system", "content": system}, {"role": "user", "content": parts}]
        else:
            messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        repaired, last_err = False, None
        for attempt in range(1, (attempts or self.s.max_attempts) + 1):
            self.budget.before_call(case_id, max_tokens)
            payload = {"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens,
                       "chat_template_kwargs": {"enable_thinking": thinking},
                       "response_format": {"type": "json_schema", "json_schema": {"name": schema_name, "schema": schema, "strict": True}}}
            entry = {"kind": "real_call", "provider": RoutingProvider.key_of(model), "case_id": case_id, "stage": stage, "role": role, "model": model, "attempt_no": attempt,
                     "is_retry": attempt > 1, "cache_key": key}
            lim = self.limiter_for(model)
            lim.acquire()
            with lim.inflight:
                try:
                    resp = self.provider.complete(payload, self.s.http_timeout_s)
                except InferenceError as e:
                    self.ledger.record({**entry, "ok": False, "error_kind": e.kind, "usage_reported": False})
                    last_err = e
                    if not e.retryable:
                        raise
                    self._backoff(attempt)
                    continue
            usage = (resp.body or {}).get("usage") or {}
            reported = "prompt_tokens" in usage and "completion_tokens" in usage
            base = {**entry, "http_status": resp.status, "latency_s": round(resp.latency_s, 3), "usage_reported": reported,
                    "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens")}
            self.budget.after_call(usage.get("total_tokens") if reported else None)
            if resp.status == 429 or resp.status >= 500:
                kind = "inference_rate_limited" if resp.status == 429 else "inference_unavailable"
                self.ledger.record({**base, "ok": False, "error_kind": kind})
                last_err = (InferenceRateLimited if resp.status == 429 else InferenceUnavailable)(f"HTTP {resp.status}")
                self._backoff(attempt, resp.headers)
                continue
            if resp.status != 200:
                self.ledger.record({**base, "ok": False, "error_kind": "http_error"})
                raise InferenceError(f"HTTP {resp.status}", status=resp.status)
            content = ((resp.body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            finish = (resp.body.get("choices") or [{}])[0].get("finish_reason")
            parsed, errs = _parse(content, schema)
            if errs:
                self.ledger.record({**base, "ok": False, "error_kind": "schema_invalid", "finish_reason": finish})
                last_err = InferenceSchemaError("invalid structured output", errors=errs[:5], finish_reason=finish)
                if repaired:
                    raise last_err
                repaired = True                                   # one targeted repair attempt
                if finish == "length":                            # truncated/looping output is not echoed back; ask for a short reply
                    messages = messages + [{"role": "user", "content": "Your reply was cut off because it was too long or repeated itself. Reply again with ONLY valid JSON matching the schema; list each item once and keep every list short."}]
                else:
                    messages = messages + [{"role": "assistant", "content": content[:1500]},
                                           {"role": "user", "content": "Your reply was invalid: " + "; ".join(errs[:5]) + ". Reply again with ONLY valid JSON matching the schema."}]
                continue
            self.ledger.record({**base, "ok": True, "finish_reason": finish})
            self.cache.put(key, {"parsed": parsed}, {"model": model, "stage": stage, "prompt_version": prompt_version, "case_id": case_id,
                                                     "usage": {"prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens")}})
            if tracer:
                tracer.event("llm", stage=stage, role=role, model=model, cache_hit=False, cache_key=key, attempts=attempt,
                             prompt_tokens=usage.get("prompt_tokens"), completion_tokens=usage.get("completion_tokens"), output=parsed)
            return LLMResult(parsed, model, False, attempt, usage.get("prompt_tokens"), usage.get("completion_tokens"), key, repaired)
        raise last_err if last_err else InferenceUnavailable("no attempts made")

    def reject(self, cache_key: str, reason: str, case_id: Optional[str] = None, stage: str = ""):
        """Code rejected a schema-valid output: drop it from the cache so a later recovery asks again instead of replaying it.
        The original provider call stays in the ledger (it happened); the rejection is recorded next to it."""
        self.cache.discard(cache_key)
        self.ledger.record({"kind": "output_rejected", "case_id": case_id, "stage": stage, "cache_key": cache_key, "reason": reason[:160]})

    def _backoff(self, attempt: int, headers: Optional[dict] = None):
        if attempt >= self.s.max_attempts:
            return
        ra = None
        for k, v in (headers or {}).items():
            if k.lower() == "retry-after":
                try:
                    ra = float(v)
                except ValueError:
                    pass
        delay = ra if ra is not None else self.rng.uniform(0, min(60.0, 2.0 * 2 ** (attempt - 1)))   # full jitter
        self.sleep(min(delay, 60.0))


def _parse(content: str, schema: dict) -> tuple:
    txt = content.strip()
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt)
    try:
        obj = json.loads(txt)
    except ValueError as e:
        return None, [f"not valid JSON: {e}"]
    errs = jsonschema_lite.validate(obj, schema)
    return (obj if not errs else None), errs
