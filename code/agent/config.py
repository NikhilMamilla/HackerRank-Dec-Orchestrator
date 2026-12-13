"""Portable configuration. All paths derive from this file's location; nothing absolute is stored."""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .errors import ConfigError

CODE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = CODE_DIR.parent

# files production code may never open (validation labels / worked outputs)
FORBIDDEN_INPUTS = ("sample_output.csv", "output.csv")


@dataclass(frozen=True)
class Budgets:
    max_calls: int = 5000
    max_tokens: int = 8_500_000
    max_seconds: float = 4 * 3600.0
    max_calls_per_case: int = 40


@dataclass(frozen=True)
class Roles:
    """Smallest reliable model per role (design/model_selection_runtime.md). Overridable by env."""
    extraction: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    evidence: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    evidence_check: str = "nvidia/nemotron-3-ultra-550b-a55b"
    resolver: str = "nvidia/nemotron-3-ultra-550b-a55b"
    fallback: str = "nvidia/nemotron-3-ultra-550b-a55b"
    vision: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"       # asset observations (frames/images)
    comparison: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"   # atomic facts about recorded A/B designs
    creative: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"     # experiment design + creative recommendations
    synthesis: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"    # rationale text (numbers frozen by code)


@dataclass(frozen=True)
class Settings:
    dataset_dir: Path = REPO_ROOT / "dataset"
    runtime_dir: Path = REPO_ROOT / "runtime"            # caches, checkpoints, traces (git-excluded)
    base_url: str = "https://integrate.api.nvidia.com/v1"
    requests_per_minute: int = 35
    max_concurrency: int = 3
    http_timeout_s: float = 60.0
    max_attempts: int = 5
    budgets: Budgets = field(default_factory=Budgets)
    roles: Roles = field(default_factory=Roles)
    provider_limits: dict = field(default_factory=lambda: {"groq": (5, 1), "openrouter": (6, 1)})     # (requests per minute, concurrency) per extra provider
    allow_scored_run: bool = False                       # provider terms unresolved: scored run disabled
    # R24: an eligible scope with NULL max_spend_usd and no ad-limit row has no recorded limit. "budget" bounds it by the request
    # budget (and discloses it); "unfunded" is the stricter alternative (never fund an option whose cap is unknown).
    pilot_max_cases: int = 25
    null_cap_policy: str = "budget"

    def validate(self) -> "Settings":
        if not self.dataset_dir.is_dir():
            raise ConfigError("dataset directory not found", path=_rel(self.dataset_dir))
        for n in ("marketing_requests.csv", "case_scopes.sqlite", "outcome_reports.sqlite"):
            if not (self.dataset_dir / n).is_file():
                raise ConfigError("required dataset file missing", file=n)
        if not (1 <= self.requests_per_minute <= 200):
            raise ConfigError("requests_per_minute out of range", value=self.requests_per_minute)
        if not (1 <= self.max_concurrency <= 8):
            raise ConfigError("max_concurrency out of range", value=self.max_concurrency)
        if self.max_attempts < 1 or self.http_timeout_s <= 0:
            raise ConfigError("invalid retry/timeout settings")
        b = self.budgets
        if min(b.max_calls, b.max_tokens, b.max_calls_per_case) < 1 or b.max_seconds <= 0:
            raise ConfigError("budgets must be positive")
        if self.null_cap_policy not in ("budget", "unfunded"):
            raise ConfigError("null_cap_policy must be 'budget' or 'unfunded'", value=self.null_cap_policy)
        if not self.base_url.startswith("https://"):
            raise ConfigError("base_url must be https")
        return self

    def fingerprint(self) -> str:
        d = asdict(self)
        for k in ("dataset_dir", "runtime_dir", "requests_per_minute", "max_concurrency"):      # paths and throughput knobs do not change any decision
            d[k] = ""
        return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(REPO_ROOT))
    except ValueError:
        return p.name


def load_dotenv(path: Path | None = None) -> dict:
    """Read KEY=VALUE pairs from the git-excluded .env. Values are returned, never printed or logged."""
    p = path or (REPO_ROOT / ".env")
    out: dict[str, str] = {}
    if p.is_file():
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"\s*([A-Z_][A-Z0-9_]*)=(.*)$", line)
            if m:
                out[m.group(1)] = m.group(2).strip().strip("\"'")
    return out


def api_key() -> str:
    return os.environ.get("NVIDIA_API_KEY") or load_dotenv().get("NVIDIA_API_KEY", "")


def load_settings(**overrides) -> Settings:
    env = {**load_dotenv(), **os.environ}
    kw = {}
    if env.get("NVIDIA_BASE_URL"):
        kw["base_url"] = env["NVIDIA_BASE_URL"].rstrip("/")
    if env.get("AGENT_DATASET_DIR"):
        kw["dataset_dir"] = Path(env["AGENT_DATASET_DIR"])
    if env.get("AGENT_RUNTIME_DIR"):
        kw["runtime_dir"] = Path(env["AGENT_RUNTIME_DIR"])
    if env.get("AGENT_REQUESTS_PER_MINUTE"):
        kw["requests_per_minute"] = int(env["AGENT_REQUESTS_PER_MINUTE"])
    if env.get("AGENT_MAX_CONCURRENCY"):
        kw["max_concurrency"] = int(env["AGENT_MAX_CONCURRENCY"])
    roles = {k[len("AGENT_ROLE_"):].lower(): v for k, v in env.items() if k.startswith("AGENT_ROLE_") and v}      # e.g. AGENT_ROLE_EXTRACTION="groq:<id>|nvidia/<id>"
    if roles:
        kw["roles"] = Roles(**{**asdict(Roles()), **roles})
    if os.environ.get("AGENT_ALLOW_SCORED_RUN") == "authorised-2026-12-13":     # explicit, process-scoped switch (never read from .env or a file)
        kw["allow_scored_run"] = True
    kw.update(overrides)
    return Settings(**kw).validate()
