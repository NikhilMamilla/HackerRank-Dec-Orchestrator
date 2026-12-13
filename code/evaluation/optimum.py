"""Independent allocation-quality check: an exact rational simplex (Bland's rule) plus enumeration of indivisible blocks.

The agent uses a greedy/DP solver; this module shares no code or method with it. The LP optimum is an UPPER BOUND on any integer
allocation. If the LP vertex is integral it is also an achievable integer allocation, so a lower agent value is demonstrably suboptimal.
If the vertex is fractional and the agent is below the bound, optimality is reported as NOT ESTABLISHED (never as a failure)."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from typing import Optional


def simplex_max(c: list, A: list, b: list) -> tuple:
    """max c.x s.t. A x <= b, x >= 0, with b >= 0. Returns (value, x). Exact (Fractions), Bland's rule (no cycling)."""
    m, n = len(A), len(c)
    T = [[Fraction(v) for v in A[i]] + [Fraction(int(i == j)) for j in range(m)] + [Fraction(b[i])] for i in range(m)]
    z = [Fraction(-v) for v in c] + [Fraction(0)] * m + [Fraction(0)]
    basis = [n + i for i in range(m)]
    while True:
        enter = next((j for j in range(n + m) if z[j] < 0), None)
        if enter is None:
            break
        ratios = [(T[i][-1] / T[i][enter], basis[i], i) for i in range(m) if T[i][enter] > 0]
        if not ratios:
            raise ValueError("unbounded")
        _, _, r = min(ratios)
        piv = T[r][enter]
        T[r] = [v / piv for v in T[r]]
        for i in range(m):
            if i != r and T[i][enter] != 0:
                f = T[i][enter]
                T[i] = [a - f * bb for a, bb in zip(T[i], T[r])]
        if z[enter] != 0:
            f = z[enter]
            z = [a - f * bb for a, bb in zip(z, T[r])]
        basis[r] = enter
    x = [Fraction(0)] * n
    for i, bv in enumerate(basis):
        if bv < n:
            x[bv] = T[i][-1]
    return z[-1], x


@dataclass
class Instance:
    budget: int
    linear: dict          # key -> (weight per $, cap or None)
    blocks: dict          # key -> (price, value)
    groups: list          # [(frozenset(keys), cap)]  scope and shared caps (apply to linear and block dollars)
    max_blocks: Optional[int] = None


@dataclass
class Optimum:
    value: Fraction
    integral: bool
    allocation: dict


def solve(inst: Instance) -> Optimum:
    best: Optional[Optimum] = None
    bkeys = sorted(inst.blocks)
    limit = len(bkeys) if inst.max_blocks is None else min(inst.max_blocks, len(bkeys))
    for r in range(limit + 1):
        for chosen in combinations(bkeys, r):
            spent = sum(inst.blocks[k][0] for k in chosen)
            if spent > inst.budget:
                continue
            gcap = []
            ok = True
            for keys, cap in inst.groups:
                rem = cap - sum(inst.blocks[k][0] for k in chosen if k in keys)
                if rem < 0:
                    ok = False
                    break
                gcap.append((keys, rem))
            if not ok:
                continue
            lin = [k for k in sorted(inst.linear) if inst.linear[k][0] > 0 and k not in chosen]
            c = [inst.linear[k][0] for k in lin]
            A, b = [[1] * len(lin)], [inst.budget - spent]
            for k_i, k in enumerate(lin):
                cap = inst.linear[k][1]
                if cap is not None:
                    A.append([int(j == k_i) for j in range(len(lin))])
                    b.append(cap)
            for keys, rem in gcap:
                row = [int(k in keys) for k in lin]
                if any(row):
                    A.append(row)
                    b.append(rem)
            val, x = simplex_max(c, A, b) if lin else (Fraction(0), [])
            total = val + sum(inst.blocks[k][1] for k in chosen)
            alloc = {k: v for k, v in zip(lin, x) if v} | {k: Fraction(inst.blocks[k][0]) for k in chosen}
            if best is None or total > best.value:
                best = Optimum(total, all(v.denominator == 1 for v in x), alloc)
    return best or Optimum(Fraction(0), True, {})


def value_of(inst: Instance, alloc: dict) -> Fraction:
    v = Fraction(0)
    for k, usd in alloc.items():
        if k in inst.blocks:
            v += inst.blocks[k][1] if usd == inst.blocks[k][0] else 0
        elif k in inst.linear:
            v += inst.linear[k][0] * usd
    return v
