"""Text-defined booking menus: fixed, non-proratable bookings listed in the request, each with spend and projected counts.

The solver enumerates every subset of options (a menu has a handful) and keeps the best feasible one. Feasibility, all checked in code:
- total spend <= budget; each option at most once; options sharing an (ad, scope) component, or listed as overlapping, are mutually exclusive;
- every (ad, scope) component stays within its recorded cap (scope cap and current ad limit) and every scope within its scope cap, plus shared caps;
- the request's secondary limit holds for the ROLLOUT, computed from the pooled projected numerator and denominator of the chosen options;
- an optional per-market limit holds in every funded market (pooled per scope).
Objective: max_confirmed_outcomes -> most projected outcomes; net_value -> outcomes x unit value - spend; cost_per_outcome -> lowest spend per outcome.
Ties go to the lower spend (cost_per_outcome: equal ratio -> more outcomes). Projected counts are PROJECTIONS: they appear in the rationale/evidence, never in decision_metrics (R18)."""
from __future__ import annotations

import itertools
from decimal import Decimal
from fractions import Fraction
from typing import Optional


def _ok(op: str, value: Fraction, limit: Fraction) -> bool:
    return value <= limit if op == "<=" else value >= limit


def solve_menu(menu, budget: int, objective: str, op: str, limit_pct, caps: dict, groups: list, eligible_keys: set,
               unit_values: Optional[dict] = None) -> dict:
    """caps: (ad, scope) -> int cap or None; groups: [(frozenset(keys), limit)] scope and shared caps. Returns the chosen selection and a trace."""
    lim = Fraction(str(limit_pct))
    mlim = None if menu.market_limit is None else Fraction(str(menu.market_limit))
    opts = list(menu.options)
    keys_of = [{(p.ad_id, p.scope_id) for p in o.parts} for o in opts]
    rejected: list = []
    best, best_sel = None, ()
    for r in range(0, len(opts) + 1):
        for sel in itertools.combinations(range(len(opts)), r):
            why = None
            chosen = [opts[i] for i in sel]
            spend = sum(p.usd for o in chosen for p in o.parts)
            if spend > budget:
                why = "over budget"
            for i, j in itertools.combinations(sel, 2):
                if keys_of[i] & keys_of[j] or frozenset((opts[i].label, opts[j].label)) in menu.overlaps:
                    why = why or f"{opts[i].label} overlaps {opts[j].label}"
            by_key: dict = {}
            for o in chosen:
                for p in o.parts:
                    by_key[(p.ad_id, p.scope_id)] = by_key.get((p.ad_id, p.scope_id), 0) + p.usd
            for k, v in by_key.items():
                if k not in eligible_keys:
                    why = why or f"{k[0]}@{k[1]} is not an eligible delivered option"
                elif caps.get(k) is not None and v > caps[k]:
                    why = why or f"{k[0]}@{k[1]} {v} exceeds its cap {caps[k]}"
            for keys, glim in groups:
                if sum(v for k, v in by_key.items() if k in keys) > glim:
                    why = why or "a scope or shared cap is exceeded"
            num = sum(p.numerator for o in chosen for p in o.parts)
            den = sum(p.denominator for o in chosen for p in o.parts)
            if chosen and (den == 0 or not _ok(op, Fraction(100 * num, den), lim)):
                why = why or f"rollout secondary {num}/{den} fails the {op}{lim}% limit"
            if mlim is not None:
                for sc in {k[1] for k in by_key}:
                    n2 = sum(p.numerator for o in chosen for p in o.parts if p.scope_id == sc)
                    d2 = sum(p.denominator for o in chosen for p in o.parts if p.scope_id == sc)
                    if d2 == 0 or not _ok(menu.market_op, Fraction(100 * n2, d2), mlim):
                        why = why or f"market {sc} secondary {n2}/{d2} fails the per-market {menu.market_op}{mlim}% limit"
            out = sum(p.outcomes for o in chosen for p in o.parts)
            if why:
                if chosen:
                    rejected.append({"options": [o.label for o in chosen], "why": why})
                continue
            if not chosen:
                continue
            if objective == "max_confirmed_outcomes":
                score = (Fraction(out), -spend)
            elif objective == "net_value":
                uv = unit_values or {}
                if any(k not in uv or uv[k] is None for k in by_key):
                    return {"unsupported": "net_value menu without a unit value for every booked option"}
                score = (sum(p.outcomes * uv[(p.ad_id, p.scope_id)] for o in chosen for p in o.parts) - spend, -spend)
            else:                                           # cost_per_outcome
                if out == 0:
                    continue
                score = (-Fraction(spend, out), out)
            if best is None or score > best:
                best, best_sel = score, sel
    chosen = [opts[i] for i in best_sel]
    if best is not None and objective == "net_value" and best[0] <= 0:
        chosen, best_sel = [], ()                           # nothing positive: leave the budget open
    alloc: dict = {}
    for o in chosen:
        for p in o.parts:
            alloc[(p.ad_id, p.scope_id)] = alloc.get((p.ad_id, p.scope_id), 0) + p.usd
    return {"chosen": [o.label for o in chosen], "allocations": alloc, "outcomes": sum(p.outcomes for o in chosen for p in o.parts),
            "numerator": sum(p.numerator for o in chosen for p in o.parts), "denominator": sum(p.denominator for o in chosen for p in o.parts),
            "spend": sum(alloc.values()), "rejected_selections": rejected[:12]}
