"""Deterministic metric engine. Exact rational arithmetic internally; rounding only in `to_output()`.

Pooled ratios: sums of numerators and denominators across an option's deliveries, never a mean of ratios.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from fractions import Fraction
from typing import Optional

from .models import Objective, Observation, Request, Scope, Status

OPERATORS = {"<=": lambda v, lim: v <= lim, ">=": lambda v, lim: v >= lim}


def frac(d) -> Fraction:
    return Fraction(str(d)) if not isinstance(d, Fraction) else d


def round_half_even(x: Fraction, places: int = 2) -> float:
    """Round an exact rational to `places` decimals, ties to even (the rule the 270 worked sample values follow:
    e.g. 82/16 = 5.125 -> 5.12, 65/8 = 8.125 -> 8.12). Applied only at the output boundary."""
    return round(x * 10 ** places) / 10 ** places    # Fraction.__round__ is exact and ties-to-even


def _num(x: Optional[Fraction], places: int = 2):
    if x is None:
        return None
    if x.denominator == 1:
        return int(x)
    return round_half_even(x, places)


@dataclass(frozen=True)
class UnitValue:
    amount: Fraction
    source: str                      # 'request_column' | 'record:<id>' | 'case_text'
    effective_on: Optional[date] = None
    ad_id: Optional[str] = None


@dataclass
class OptionMetrics:
    ad_id: str
    scope_id: str
    scope_eligible: bool
    delivery_ids: tuple
    spend: Fraction
    outcome: Observation                       # pooled count
    primary_name: str
    primary: Observation                       # value in USD (cpo / net) or count
    secondary_name: str
    secondary: Observation                     # pooled percent
    numerator: Optional[int]
    denominator: Optional[int]
    operator: str
    limit: Fraction
    meets_limit: Optional[bool]
    unit_value: Optional[Fraction]
    net_value: Optional[Fraction]
    marginal_rate: Optional[Fraction]          # objective value per additional dollar at historical efficiency
    inputs: list = field(default_factory=list)
    sources: tuple = ()
    flags: tuple = ()

    @property
    def key(self):
        return (self.ad_id, self.scope_id)

    def to_output(self) -> dict:
        """decision_metrics_json element (historical observation; projections are a separate record)."""
        unit = {"cost_per_outcome": "USD", "net_value": "USD", "max_confirmed_outcomes": "count"}[self.primary_name]
        p, s = self.primary, self.secondary
        return {
            "ad_variant_id": self.ad_id,
            "scope": {"scope_id": self.scope_id},
            "spend_usd": _num(self.spend),
            "qualifying_outcomes": _num(self.outcome.value) if self.outcome.status in (Status.CONFIRMED, Status.PARTIAL_WINDOW) else None,
            "primary": {"name": self.primary_name, "value": _num(p.value), "unit": unit, "status": p.status.value},
            "secondary": {"name": self.secondary_name, "value": _num(s.value), "unit": "percent", "status": s.status.value,
                          "numerator": self.numerator, "denominator": self.denominator,
                          "operator": self.operator, "limit": _num(self.limit), "meets_limit": self.meets_limit},
        }


def _pool(obs: list) -> tuple:
    """Pool per-delivery observations of an additive count. Worst state wins; value only when fully known."""
    if not obs:
        return Observation(Status.UNAVAILABLE, None, (), "no deliveries"), False
    st = {o.status for o in obs}
    src = tuple(s for o in obs for s in o.sources)
    for bad in (Status.PENDING, Status.UNAVAILABLE):
        if bad in st:
            return Observation(bad, None, src, "; ".join(sorted({o.reason for o in obs if o.status is bad and o.reason}))), False
    total = sum((o.value for o in obs), Fraction(0))
    status = Status.PARTIAL_WINDOW if Status.PARTIAL_WINDOW in st else Status.CONFIRMED
    return Observation(status, total, src), True


def compute_option(req: Request, scope: Scope, ad_id: str, deliveries: list, outcomes: dict, secondaries: dict,
                   unit_value: Optional[UnitValue] = None, required_window_days: Optional[int] = None) -> OptionMetrics:
    ids = tuple(d.delivery_id for d in deliveries)
    spend = sum((frac(d.spend_usd) for d in deliveries), Fraction(0))
    flags = []

    outs = [outcomes[i].observation for i in ids]
    y, y_ok = _pool(outs)

    # secondary: pooled numerator / pooled denominator
    sec_sel = [secondaries[i] for i in ids]
    s_obs, s_ok = _pool([x.observation for x in sec_sel])
    num = sum(x.numerator for x in sec_sel) if s_ok else None
    den = sum(x.denominator for x in sec_sel) if s_ok else None
    pct = None
    limit = frac(req.secondary_limit_pct)
    meets = None
    if s_ok and den == 0:
        s_obs = Observation(Status.UNAVAILABLE, None, s_obs.sources, "denominator is zero")
    elif s_ok:
        pct = Fraction(100 * num, den)
        status = s_obs.status
        if required_window_days is not None and any((x.window_days or 0) < required_window_days for x in sec_sel):
            status = Status.PARTIAL_WINDOW; flags.append("secondary_window_shorter_than_required")
        s_obs = Observation(status, pct, s_obs.sources, s_obs.reason)
        if status is Status.CONFIRMED:
            meets = OPERATORS[req.secondary_operator](pct, limit)

    # primary
    uv = unit_value.amount if unit_value else None
    inc = frac(req.incentive_cost_usd) if req.incentive_cost_usd is not None else Fraction(0)
    net = None
    rate = None
    obj = req.objective
    if obj is Objective.COST_PER_OUTCOME:
        if y_ok and y.status is Status.CONFIRMED and y.value > 0:
            p = Observation(Status.CONFIRMED, spend / y.value, y.sources)
        elif y_ok and y.value == 0:
            p = Observation(Status.UNAVAILABLE, None, y.sources, "zero qualifying outcomes: cost per outcome undefined")
        else:
            p = Observation(y.status if y.status is not Status.CONFIRMED else Status.UNAVAILABLE, None, y.sources, y.reason)
    elif obj is Objective.MAX_CONFIRMED_OUTCOMES:
        p = Observation(y.status, y.value, y.sources, y.reason)
    else:  # NET_VALUE
        if uv is None:
            p = Observation(Status.UNAVAILABLE, None, y.sources, "unit value not established")
            flags.append("unit_value_missing")
        elif y_ok:
            net = y.value * (uv - inc) - spend
            p = Observation(y.status, net, y.sources)
        else:
            p = Observation(y.status, None, y.sources, y.reason)
    # marginal objective value per dollar at historical efficiency (undefined unless fully established)
    if y_ok and y.status is Status.CONFIRMED and spend > 0:
        if obj is Objective.NET_VALUE:
            rate = (y.value * (uv - inc) / spend - 1) if uv is not None else None
        else:
            rate = y.value / spend
    inputs = [{"delivery_id": d.delivery_id, "spend_usd": str(d.spend_usd), "outcome_report": outcomes[d.delivery_id].report_id,
               "outcome_status": outcomes[d.delivery_id].observation.status.value,
               "outcome_count": None if outcomes[d.delivery_id].observation.value is None else int(outcomes[d.delivery_id].observation.value),
               "secondary_report": secondaries[d.delivery_id].report_id, "numerator": secondaries[d.delivery_id].numerator,
               "denominator": secondaries[d.delivery_id].denominator, "window_days": secondaries[d.delivery_id].window_days} for d in deliveries]
    sources = tuple(dict.fromkeys(list(ids) + [x for x in y.sources] + [x for x in s_obs.sources]))
    return OptionMetrics(ad_id, scope.scope_id, scope.eligible, ids, spend, y, obj.value, p, req.secondary_metric, s_obs, num, den,
                         req.secondary_operator, limit, meets, uv, net, rate, inputs, sources, tuple(flags))


def project_block_outcomes(price: int, m: OptionMetrics) -> Observation:
    """Projected (not historical) outcomes for an indivisible block: floor(price / spend * outcomes)."""
    if m.outcome.status is not Status.CONFIRMED or m.spend <= 0:
        return Observation(Status.UNAVAILABLE, None, m.sources, "no confirmed history to project from")
    return Observation(Status.PROJECTED, Fraction(math.floor(Fraction(price) * m.outcome.value / m.spend)), m.sources)


def fundability(m: OptionMetrics, min_confirmed_outcomes: Optional[int] = None) -> list:
    """Return the list of reasons an option may NOT be funded (empty list = fundable on evidence)."""
    why = []
    if not m.scope_eligible:
        why.append("ineligible_scope")
    if m.outcome.status is not Status.CONFIRMED:
        why.append(f"outcomes_{m.outcome.status.value}")
    if m.secondary.status is not Status.CONFIRMED:
        why.append(f"secondary_{m.secondary.status.value}")
    elif m.meets_limit is not True:
        why.append("secondary_limit_failed")
    if m.marginal_rate is None:
        why.append("objective_value_undefined")
    elif m.marginal_rate <= 0:
        why.append("non_positive_marginal_value")
    if min_confirmed_outcomes is not None and (m.outcome.value is None or m.outcome.value < min_confirmed_outcomes):
        why.append("below_minimum_evidence")
    return why
