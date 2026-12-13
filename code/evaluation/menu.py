"""Evaluator-side reading and exhaustive check of text-defined booking menus (independent of agent/menu.py).

Reads the menu sentences with its own patterns (the generated requests use a small family of templates), resolves markets through
case_scopes.region, and enumerates every subset of options against the evaluator's own caps. A request whose menu sentences do not match
the patterns is reported as NOT EVALUATED, never as a pass."""
from __future__ import annotations

import itertools
import math
import re
from fractions import Fraction
from typing import Optional

STANDALONE = re.compile(r"([A-Z][\w\- ]*?): spend \$(\d+(?:\.\d+)?) on (ad_\d+) in ([A-Z][\w ]*?) for (\d+) qualifying \w+ from (\d+) \w+ with (\d+) expected \w+")
BUNDLE = re.compile(r"([A-Z][\w\- ]*?): spend \$(\d+(?:\.\d+)?) on ([A-Z][\w ]*?) (ad_\d+) for (\d+) qualifying \w+ and \$(\d+(?:\.\d+)?) on ([A-Z][\w ]*?) (ad_\d+) for (\d+)")
BUNDLE_RATE = re.compile(r"projects (\d+) \w+ from (\d+) ([A-Z][\w ]*?) \w+ and (\d+) from (\d+) ([A-Z][\w ]*?) \w+")
MARKET_CAP = re.compile(r"(\d+(?:\.\d+)?)% \w+ cap in every funded market")


def parse(question: str, region_scope: dict) -> Optional[list]:
    """-> [{label, parts:[(ad, scope, usd, outcomes, den, num)]}] or None if the sentences do not fit the evaluator's patterns."""
    opts = []
    for m in STANDALONE.finditer(question):
        label, usd, ad, region, out, den, num = m.groups()
        if region not in region_scope:
            return None
        opts.append({"label": label, "parts": [(ad, region_scope[region], Fraction(usd), int(out), int(den), int(num))]})
    b = BUNDLE.search(question)
    r = BUNDLE_RATE.search(question)
    if b and r:
        label, u1, reg1, ad1, o1, u2, reg2, ad2, o2 = b.groups()
        n1, d1, rg1, n2, d2, rg2 = r.groups()
        if {reg1, reg2} != {rg1, rg2} or reg1 not in region_scope or reg2 not in region_scope:
            return None
        rate = {rg1: (int(n1), int(d1)), rg2: (int(n2), int(d2))}
        opts.append({"label": label, "parts": [(ad1, region_scope[reg1], Fraction(u1), int(o1), rate[reg1][1], rate[reg1][0]),
                                               (ad2, region_scope[reg2], Fraction(u2), int(o2), rate[reg2][1], rate[reg2][0])]})
    elif b or r:
        return None
    if len(re.findall(r"spend \$", question)) != len(opts):      # a sentence that matched no pattern: not evaluated, never a partial menu
        return None
    return opts if len(opts) >= 2 else None


def market_cap(question: str) -> Optional[Fraction]:
    m = MARKET_CAP.search(question)
    return Fraction(m.group(1)) if m else None


def enumerate_best(opts: list, budget: int, op: str, limit: Fraction, caps: dict, scope_caps: dict, mcap: Optional[Fraction]) -> dict:
    """caps: (ad, scope) -> int or None; scope_caps: scope -> int or None. Overlap = shared (ad, scope) component. Max outcomes, tie lower spend."""
    best, sel_best, feasible = None, None, {}
    for r in range(1, len(opts) + 1):
        for sel in itertools.combinations(range(len(opts)), r):
            ch = [opts[i] for i in sel]
            parts = [p for o in ch for p in o["parts"]]
            keys = [(p[0], p[1]) for p in parts]
            if len(keys) != len(set(keys)):
                continue                                              # an (ad, scope) bought twice = overlapping bookings
            spend = sum(p[2] for p in parts)
            if spend > budget or any(caps.get(k) is not None and p[2] > caps[k] for k, p in zip(keys, parts)):
                continue
            if any(cap is not None and sum(p[2] for p in parts if p[1] == sc) > cap for sc, cap in scope_caps.items()):
                continue
            num, den = sum(p[5] for p in parts), sum(p[4] for p in parts)
            if den == 0 or not (Fraction(100 * num, den) <= limit if op == "<=" else Fraction(100 * num, den) >= limit):
                continue
            if mcap is not None and any(Fraction(100 * sum(p[5] for p in parts if p[1] == sc), sum(p[4] for p in parts if p[1] == sc)) > mcap for sc in {p[1] for p in parts}):
                continue
            out = sum(p[3] for p in parts)
            alloc = {}
            for p in parts:
                alloc[(p[0], p[1])] = alloc.get((p[0], p[1]), 0) + int(p[2])
            feasible[tuple(sorted(alloc.items()))] = (out, spend)
            if best is None or (out, -spend) > best:
                best, sel_best = (out, -spend), [o["label"] for o in ch]
    return {"best": best, "labels": sel_best, "feasible": feasible}
