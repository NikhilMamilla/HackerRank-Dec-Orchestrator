"""Construction of the audited inference stack. Every provider request in the project (pipeline, media, benchmarks, diagnostics)
must be made through the LLMClient returned here so that it reaches the usage ledger."""
from __future__ import annotations

from .config import Settings
from .llm import LLMClient, NvidiaProvider
from .runtime import BudgetTracker, ContentCache, RunStore


def build_client(settings: Settings, store: RunStore, provider=None, budgets=None) -> LLMClient:
    b = budgets or settings.budgets
    return LLMClient(provider or NvidiaProvider(settings.base_url), settings, ContentCache(settings.runtime_dir / "cache" / "llm"), store.ledger,
                     BudgetTracker(b.max_calls, b.max_tokens, b.max_seconds, b.max_calls_per_case))


def media_cache(settings: Settings) -> ContentCache:
    return ContentCache(settings.runtime_dir / "cache" / "media")
