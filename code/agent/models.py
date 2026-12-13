"""Typed domain models shared by retrieval, metrics, allocation and the pipeline."""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from fractions import Fraction
from typing import Optional

Key = tuple  # (ad_id, scope_id)


class Objective(str, enum.Enum):
    COST_PER_OUTCOME = "cost_per_outcome"
    NET_VALUE = "net_value"
    MAX_CONFIRMED_OUTCOMES = "max_confirmed_outcomes"


class Status(str, enum.Enum):
    """Observation states. 'measured zero' is CONFIRMED with value 0 (see Observation.is_measured_zero)."""
    CONFIRMED = "confirmed"
    PENDING = "pending"
    UNAVAILABLE = "unavailable"
    PARTIAL_WINDOW = "partial_window"
    PROJECTED = "projected"


@dataclass(frozen=True)
class Observation:
    status: Status
    value: Optional[Fraction] = None          # exact; None means "no value" (never silently 0)
    sources: tuple = ()
    reason: str = ""

    @property
    def is_measured_zero(self) -> bool:
        return self.status is Status.CONFIRMED and self.value is not None and self.value == 0


@dataclass(frozen=True)
class Request:
    case_id: str
    campaign_id: str
    question: str
    as_of: date
    decision_deadline: Optional[date]
    budget_usd: int
    objective: Objective
    success_event: str
    outcome_value_usd: Optional[Decimal]
    incentive_cost_usd: Optional[Decimal]
    secondary_metric: str
    secondary_operator: str                    # '<=' or '>='
    secondary_limit_pct: Decimal


@dataclass(frozen=True)
class Brief:
    campaign_id: str
    title: str
    path: str
    sections: dict                              # bold label -> text
    total_budget_usd: Optional[int]
    testing_allowance_usd: Optional[int]
    raw: str


@dataclass(frozen=True)
class Scope:
    scope_id: str
    case_id: Optional[str]
    country: str
    region: Optional[str]
    audience: str
    platform: str
    channel: str
    device: Optional[str]
    os: Optional[str]
    language: Optional[str]
    age_band: Optional[str]
    eligible: bool
    max_spend_usd: Optional[Decimal]


@dataclass(frozen=True)
class Delivery:
    delivery_id: str
    scope_id: str
    ad_id: str
    delivery_date: date
    impressions: int
    clicks: int
    spend_usd: Decimal


@dataclass(frozen=True)
class OutcomeSelection:
    """Result of choosing the admissible outcome report for one delivery."""
    delivery_id: str
    observation: Observation                   # value = count
    report_id: Optional[str] = None
    reported_on: Optional[date] = None
    definition: Optional[str] = None
    rejected: tuple = ()                       # ((report_id, reason), ...) semantic rejections
    assessment_methods: tuple = ()             # 'llm' | 'fallback' | 'cache' per assessed definition


@dataclass(frozen=True)
class SecondarySelection:
    delivery_id: str
    observation: Observation                   # value = numerator
    denominator: Optional[int] = None
    numerator: Optional[int] = None
    window_days: Optional[int] = None
    settles_on: Optional[date] = None
    report_id: Optional[str] = None
    reported_on: Optional[date] = None


@dataclass(frozen=True)
class LimitRow:
    limit_id: str
    scope_id: str
    ad_id: str
    max_spend_usd: Optional[Decimal]
    remaining_capacity: Optional[int]
    effective_on: date
    reported_on: date
    reason: str


@dataclass(frozen=True)
class LimitSelection:
    scope_id: str
    ad_id: str
    selected: Optional[LimitRow]
    superseded: tuple = ()                     # limit_ids of older admissible rows


@dataclass
class Evidence:
    """Everything retrieved for one case, all admissible at as_of."""
    request: Request
    brief: Optional[Brief]
    scopes: list
    deliveries: list
    outcomes: dict                             # delivery_id -> OutcomeSelection
    secondaries: dict                          # delivery_id -> SecondarySelection
    limits: dict                               # (scope_id, ad_id) -> LimitSelection
    all_limit_rows: list = field(default_factory=list)   # admissible limit rows incl. superseded
    source_ids: set = field(default_factory=set)
