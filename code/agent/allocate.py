"""Constrained whole-dollar allocation.

Formulation (derived from the problem statement and the worked samples; see design/allocation_engine.md):

    maximise   sum_i rate_i * x_i  +  sum_b value_b * z_b         (x_i integer dollars, z_b in {0,1})
    subject to sum x + sum price_b z_b <= budget
               x_i <= cap_i                                       (per-option cap)
               sum_{i in G} (x_i + parts) <= limit_G              (cap groups: scope caps, shared caps)
               sum z_b <= max_blocks

rate_i is the objective value per dollar at the option's historical efficiency:
  cost_per_outcome / max_confirmed_outcomes -> outcomes per dollar (maximising expected outcomes; minimising the
  *blended* cost ratio would degenerate to funding the single cheapest dollar, which contradicts the worked samples),
  net_value -> net value per spend dollar. Options with rate <= 0 are never funded: spending is not a goal.

Exactness: for a FIXED set of blocks the remaining problem is linear over a laminar capacity family (a polymatroid),
so best-first filling is exactly optimal; blocks are handled by enumerating subsets. If the cap family is not laminar
or there are too many blocks, an exact DP runs under a state limit; if even that is exceeded a feasible greedy is
returned with optimal=False (never claimed optimal).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Optional

from .errors import UnsupportedConstraintStructure

Key = tuple
MAX_BLOCKS_ENUM = 14
DP_STATE_LIMIT = 400_000


@dataclass(frozen=True)
class Block:
    price: int                      # total dollars charged if booked
    value: Fraction                 # objective value if booked (projected)
    parts: tuple = ()               # ((key, usd), ...) for bundles spanning options; empty -> single option


@dataclass
class Item:
    key: Key
    rate: Fraction = Fraction(0)    # value per dollar (linear item)
    cap: Optional[int] = None       # per-option cap; None = unknown (not fundable)
    block: Optional[Block] = None
    fundable: bool = True
    reasons: list = field(default_factory=list)   # reasons not fundable


@dataclass(frozen=True)
class CapGroup:
    gid: str
    members: frozenset
    limit: int
    source: str = ""


@dataclass
class Problem:
    budget: int
    items: dict
    groups: list = field(default_factory=list)
    max_blocks: Optional[int] = None

    def validate(self):
        assert isinstance(self.budget, int) and self.budget >= 0
        gids = [g.gid for g in self.groups]
        if len(gids) != len(set(gids)):                            # duplicate ids would double-count room in the per-group bookkeeping
            raise UnsupportedConstraintStructure("duplicate cap-group ids", ids=sorted({x for x in gids if gids.count(x) > 1}))
        for g in self.groups:
            assert isinstance(g.limit, int) and g.limit >= 0, g
            assert g.members <= set(self.items), f"group {g.gid} references unknown option"


@dataclass
class Solution:
    allocations: dict
    value: Fraction
    method: str
    optimal: Optional[bool]
    unallocated: int
    item_notes: dict
    binding: list
    unallocated_reason: str
    booked_blocks: tuple = ()
    notes: list = field(default_factory=list)


def is_laminar(groups) -> bool:
    ms = [g.members for g in groups]
    return all(a <= b or b <= a or not (a & b) for a, b in itertools.combinations(ms, 2))


def _groups_of(key, groups):
    return [g for g in groups if key in g.members]


def _greedy(linear: list, groups: list, room: dict, budget_left: int) -> dict:
    """Best-first fill. linear: [(key, rate, cap)]; room: gid -> remaining limit."""
    alloc = {}
    for key, rate, cap in sorted(linear, key=lambda t: (-t[1], t[0])):
        gs = _groups_of(key, groups)
        amt = min([cap, budget_left] + [room[g.gid] for g in gs])
        if amt > 0:
            alloc[key] = amt
            budget_left -= amt
            for g in gs:
                room[g.gid] -= amt
    return alloc


def _block_spend(b: Block, key: Key) -> tuple:
    return b.parts if b.parts else ((key, b.price),)


def _enumerate(p: Problem, linear: list, blocks: list, groups: list) -> tuple:
    best = None
    for r in range(len(blocks) + 1):
        if p.max_blocks is not None and r > p.max_blocks:
            break
        for chosen in itertools.combinations(sorted(blocks, key=lambda t: t[0]), r):
            spend, val = {}, Fraction(0)
            for key, b in chosen:
                val += b.value
                for k, usd in _block_spend(b, key):
                    spend[k] = spend.get(k, 0) + usd
            tot = sum(spend.values())
            room = {g.gid: g.limit - sum(spend.get(k, 0) for k in g.members) for g in groups}
            if tot > p.budget or any(v < 0 for v in room.values()):
                continue
            g = _greedy(linear, groups, room, p.budget - tot)
            alloc = dict(spend)
            for k, a in g.items():
                alloc[k] = alloc.get(k, 0) + a
            v = val + sum(Fraction(rate) * g.get(k, 0) for k, rate, _ in linear)
            cand = (v, -sum(alloc.values()), tuple(sorted((k, -a) for k, a in alloc.items())))
            # deterministic tie-break: higher value, then LESS spend, then lexicographically smaller plan
            if best is None or cand[:2] > best[0][:2] or (cand[:2] == best[0][:2] and cand[2] < best[0][2]):
                best = (cand, alloc, tuple(k for k, _ in chosen))
    return best


def _dp(p: Problem, linear: list, blocks: list, groups: list) -> Optional[tuple]:
    """Exact DP over (budget left, group room, blocks used). Returns None if the state limit is exceeded."""
    order = [("L", k, rate, cap) for k, rate, cap in sorted(linear, key=lambda t: t[0])] + [("B", k, b, None) for k, b in sorted(blocks, key=lambda t: t[0])]
    gidx = {g.gid: i for i, g in enumerate(groups)}
    memo, count = {}, [0]

    def members(k):
        return [gidx[g.gid] for g in groups if k in g.members]

    def rec(i, bud, room, nb):
        if i == len(order):
            return (Fraction(0), 0, ())
        st = (i, bud, room, nb)
        if st in memo:
            return memo[st]
        count[0] += 1
        if count[0] > DP_STATE_LIMIT:
            raise OverflowError
        kind, k, a, cap = order[i]
        best = rec(i + 1, bud, room, nb)                       # skip (x = 0 / no block)
        best = (best[0], best[1], best[2])
        if kind == "L":
            gi = members(k)
            hi = min([cap, bud] + [room[j] for j in gi])
            for x in range(1, hi + 1):
                count[0] += 1                                  # inner-loop work counts too, so the bound is on wall-clock work and not only on states
                if count[0] > DP_STATE_LIMIT:
                    raise OverflowError
                nr = list(room)
                for j in gi:
                    nr[j] -= x
                sub = rec(i + 1, bud - x, tuple(nr), nb)
                cand = (sub[0] + a * x, sub[1] - x, ((k, x),) + sub[2])
                if cand[:2] > best[:2]:
                    best = cand
        else:
            if p.max_blocks is None or nb < p.max_blocks:
                spend = _block_spend(a, k)
                tot = sum(u for _, u in spend)
                nr = list(room)
                ok = tot <= bud
                for kk, u in spend:
                    for j in members(kk):
                        nr[j] -= u
                if ok and all(v >= 0 for v in nr):
                    sub = rec(i + 1, bud - tot, tuple(nr), nb + 1)
                    cand = (sub[0] + a.value, sub[1] - tot, tuple((kk, u) for kk, u in spend) + sub[2] + (("__block__", k),))
                    if cand[:2] > best[:2]:
                        best = cand
        memo[st] = best
        return best

    try:
        res = rec(0, p.budget, tuple(g.limit for g in groups), 0)
    except OverflowError:
        return None
    alloc, booked = {}, []
    for k, x in res[2]:
        if k == "__block__":
            booked.append(x)
        else:
            alloc[k] = alloc.get(k, 0) + x
    return res[0], alloc, tuple(booked)


def _explain(p: Problem, alloc: dict, linear_keys: set) -> tuple:
    used_total = sum(alloc.values())
    gused = {g.gid: sum(alloc.get(k, 0) for k in g.members) for g in p.groups}
    binding = [g.gid for g in p.groups if gused[g.gid] >= g.limit]
    if used_total == p.budget:
        binding.append("budget")
    notes = {}
    for key, it in p.items.items():
        a = alloc.get(key, 0)
        if not it.fundable:
            notes[key] = {"allocated": a, "status": "excluded", "reasons": list(it.reasons)}
        elif it.cap is None and it.block is None:
            notes[key] = {"allocated": a, "status": "excluded", "reasons": ["cap_unknown"]}
        else:
            lim = []
            if it.block is None and a >= (it.cap or 0):
                lim.append("item_cap_reached")
            lim += [f"group_full:{g.gid}" for g in _groups_of(key, p.groups) if gused[g.gid] >= g.limit]
            if used_total == p.budget:
                lim.append("budget_exhausted")
            if a == 0 and not lim:
                lim.append("not_selected_lower_objective_value_or_block_choice")
            notes[key] = {"allocated": a, "status": "funded" if a else "unfunded", "reasons": lim}
    un = p.budget - used_total
    if un == 0:
        why = "budget_fully_allocated"
    elif not any(it.fundable and (it.block or (it.cap or 0) > 0) for it in p.items.values()):
        why = "no_fundable_option"
    elif all(a >= (p.items[k].cap or 0) for k, a in alloc.items() if p.items[k].block is None) and not [1 for k, it in p.items.items() if it.fundable and it.block is None and it.cap and alloc.get(k, 0) < it.cap]:
        why = "all_fundable_capacity_used"
    else:
        why = "remaining_capacity_blocked_by_group_limits_or_block_rules"
    return notes, binding, why


def solve(p: Problem) -> Solution:
    p.validate()
    linear, blocks = [], []
    for key, it in p.items.items():
        if not it.fundable:
            continue
        if it.block is not None:
            if it.block.value > 0 and it.block.price <= p.budget:
                blocks.append((key, it.block))
        elif it.cap and it.cap > 0 and it.rate > 0:
            linear.append((key, it.rate, it.cap))
    notes_extra = []
    # per-option caps become singleton groups so bundle parts / blocks on the same option respect them too
    groups = list(p.groups) + [CapGroup(f"item:{k!r}", frozenset([k]), it.cap, "per-option cap") for k, it in sorted(p.items.items()) if it.block is None and it.fundable and it.cap is not None]
    laminar = is_laminar(p.groups)
    if laminar and len(blocks) <= MAX_BLOCKS_ENUM:
        method, optimal = "block_enumeration_x_best_first", True
        best = _enumerate(p, linear, blocks, groups)
        val, alloc, booked = (best[0][0], best[1], best[2]) if best else (Fraction(0), {}, ())
    else:
        r = _dp(p, linear, blocks, groups)
        if r is not None:
            method, optimal = "exact_dp", True
            val, alloc, booked = r
            notes_extra.append("cap family not laminar or too many blocks: exact DP used")
        else:
            method, optimal = "feasible_greedy_not_guaranteed_optimal", False
            room = {g.gid: g.limit for g in groups}
            alloc = _greedy(linear, groups, room, p.budget)
            val, booked = sum((rate * alloc.get(k, 0) for k, rate, _ in linear), Fraction(0)), ()
            notes_extra.append("DP state limit exceeded: result is feasible but optimality is NOT claimed")
    alloc = {k: v for k, v in alloc.items() if v > 0}
    notes, binding, why = _explain(p, alloc, {k for k, _, _ in linear})
    sol = Solution(alloc, val, method, optimal, p.budget - sum(alloc.values()), notes, binding, why, tuple(booked), notes_extra)
    check_feasible(p, sol)
    return sol


def check_feasible(p: Problem, s: Solution):
    """Independent feasibility assertions; raises AssertionError if any constraint is violated."""
    assert all(isinstance(v, int) and v > 0 for v in s.allocations.values())
    assert sum(s.allocations.values()) + s.unallocated == p.budget, "budget must reconcile exactly"
    assert s.unallocated >= 0
    for g in p.groups:
        assert sum(s.allocations.get(k, 0) for k in g.members) <= g.limit, f"group {g.gid} exceeded"
    for k, a in s.allocations.items():
        it = p.items[k]
        assert it.fundable, f"{k} not fundable"
        if it.block is None:
            assert it.cap is not None and a <= it.cap, f"{k} exceeds cap"
    if p.max_blocks is not None:
        assert len(s.booked_blocks) <= p.max_blocks
