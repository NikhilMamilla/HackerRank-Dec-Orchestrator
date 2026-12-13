"""Execution order and scored-set guards (request characteristics only: no answers, no labels).

Cases are ordered by an inference-intensity score so the heaviest and riskiest cases run FIRST: if the run is stopped early, what remains is
the cheap, mostly deterministic tail, not the hard cases. The score counts request features that trigger extra model stages (tests, creative
inspection, peers, comparisons, conditions, menus, blocks, shared caps) and the amount of record text to read."""
from __future__ import annotations

import re

from .errors import ConfigError

FEATURES = [r"\btest\b|\bexperiment\b|\bA/B\b|\bcomparison\b", r"\bcreative\b|\btimestamp\b|\bimage\b|\bvideo\b|\bcaption\b", r"\bpeer\b|\bbenchmark",
            r"\bonly if\b|\bdefer\b|\bspend only\b|\bhold\b", r"\bbooking options?\b|\bblock\b|\bbundle\b", r"\bshared cap\b|\bcombined\b",
            r"\bper arm\b|\bsetup\b|\bdeadline\b|\bby (January|February|March|April|May|June|July|August|September|October|November|December)\b",
            r"\bat least \d+ confirmed\b|\baudited rate\b|\bseparate\b"]


def intensity(row: dict, n_deliveries: int, n_ab_rows: int, n_media: int) -> float:
    q = row["question"]
    s = sum(1 for p in FEATURES if re.search(p, q, re.I)) * 3 + len(q) / 400 + n_deliveries / 4 + n_ab_rows / 2 + n_media
    return round(s, 3)


def order_cases(ds, rows: list) -> list:
    """rows: request rows. Returns case ids, heaviest first; ties by case number (deterministic)."""
    ids = [r["case_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ConfigError("duplicate request ids in the input", n=len(ids) - len(set(ids)))
    scored = []
    for r in rows:
        sc = [x["scope_id"] for x in ds.query("case_scopes", "select scope_id from case_scopes where case_id=?", (r["case_id"],))]
        if sc:
            q = ",".join("?" * len(sc))
            dl = ds.query("delivery_report", f"select delivery_id, ad_id from delivery_report where scope_id in ({q})", tuple(sc))
        else:
            dl = []
        dids = [d["delivery_id"] for d in dl]
        ab = ds.query("ab_tests", f"select 1 from ab_tests where delivery_id in ({','.join('?' * len(dids))})", tuple(dids)) if dids else []
        ads = {d["ad_id"] for d in dl}
        media = 0
        if ads:
            media = sum(1 for a in ds.query("ads", f"select media_path from ads where ad_id in ({','.join('?' * len(ads))})", tuple(ads)) if a["media_path"])
        scored.append((-intensity(r, len(dl), len(ab), media), int(re.sub(r"\D", "", r["case_id"]) or 0), r["case_id"]))
    return [c for _, _, c in sorted(scored)]


def scored_ids(ds) -> list:
    return [r["case_id"] for r in ds.request_rows(include_samples=False)]


def assert_scored_selection(ds, ids: list, full: bool):
    """Scored/pilot runs may only name official scored requests, each once; a full scored run must name exactly all of them."""
    official = scored_ids(ds)
    if len(set(ids)) != len(ids):
        raise ConfigError("duplicate case ids requested", duplicates=sorted({i for i in ids if ids.count(i) > 1})[:10])
    unknown = sorted(set(ids) - set(official))
    if unknown:
        raise ConfigError("case ids that are not scored requests (samples or unknown) cannot be run in this mode", ids=unknown[:10])
    if full and sorted(ids) != sorted(official):
        raise ConfigError("a full scored run must cover exactly the official requests", requested=len(ids), official=len(official))
