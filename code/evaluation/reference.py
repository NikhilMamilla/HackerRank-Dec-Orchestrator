"""Independent reference facts for one request, recomputed from the raw dataset.

Written from the official text (problem_statement.md, README.md, dataset/output_json.md) and the record structure, NOT from the agent's code.
Where the evaluator must make an interpretive choice it records it in `Reference.assumptions`, and a check that depends on such a choice
reports disagreement as UNCERTAIN rather than as a verified failure."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from typing import Optional

from . import textreader
from .sources import Request, Sources, id_num, money

# A newer outcome row whose definition describes a different population cannot replace the qualifying count (problem statement:
# "Follow the available numbers from the first interaction to the client's qualifying outcome"). Written independently of the agent.
OTHER_POPULATION = re.compile(r"dashboard export|rolling \d+-day|includes repeated|placeholder|planning attribution|partial export|"
                              r"peer exercise|counts clicks", re.I)
NOT_CURRENT_LIMIT = re.compile(r"not approved for the current|next booking proposal|next allocation window|next release|next-cycle", re.I)
BLOCK_REASON = re.compile(r"indivisible|full block price|no partial placement|full \$\d+(?:\.\d+)? booking", re.I)
CONTRIBUTION = re.compile(r"contribution is \$(\d+(?:\.\d+)?) per", re.I)


def r2(x: Optional[Fraction]) -> Optional[Fraction]:
    """Round half-even to 2 decimals, exactly."""
    if x is None:
        return None
    q = x * 100
    f = math.floor(q)
    rem = q - f
    if rem > Fraction(1, 2) or (rem == Fraction(1, 2) and f % 2 == 1):
        f += 1
    return Fraction(f, 100)


@dataclass
class Option:
    ad: str
    scope: str
    eligible: bool
    deliveries: list
    spend: Fraction
    outcome_status: str                   # confirmed | pending | unavailable
    outcomes: Optional[int]
    outcome_reports: list
    sec_status: str
    sec_num: Optional[int]
    sec_den: Optional[int]
    sec_reports: list
    primary_value: Optional[Fraction] = None
    primary_status: str = "unavailable"
    sec_value: Optional[Fraction] = None
    meets: Optional[bool] = None
    cap: Optional[int] = None
    cap_source: str = ""
    block_price: Optional[int] = None
    limit_ids: list = field(default_factory=list)
    unit_value: Optional[Fraction] = None
    weight: Optional[Fraction] = None      # objective value per dollar (linear options)
    block_value: Optional[Fraction] = None
    not_fundable: list = field(default_factory=list)
    extra_gate_fail: bool = False

    @property
    def key(self):
        return (self.ad, self.scope)


@dataclass
class Reference:
    req: Request
    as_of: date
    text: textreader.TextConstraints
    scopes: dict
    options: dict                          # (ad, scope) -> Option
    shared_caps: list                      # [(frozenset(keys), amount, source)]
    admissible_ids: set                    # ids that exist, belong to the case (or its peers/campaign) and are visible at as_of
    future_ids: dict                       # id -> date it became visible (after as_of)
    comparisons: dict                      # comparison_id -> {arm_id: [delivery ids]}, visible at as_of
    future_comparisons: set
    campaign_ads: dict
    peer_ads: set
    segments: dict                         # segment id -> row
    assumptions: list = field(default_factory=list)
    not_yet_effective: dict = field(default_factory=dict)   # limit id -> effective date (published by as_of, not in force yet)

    @property
    def eligible_keys(self) -> set:
        return {k for k, o in self.options.items() if o.eligible}

    @property
    def fundable(self) -> dict:
        return {k: o for k, o in self.options.items() if o.eligible and not o.not_fundable}


def _latest(rows: list, date_key: str, id_key: str) -> list:
    return sorted(rows, key=lambda r: (r[date_key], id_num(r[id_key])), reverse=True)


def build(src: Sources, case_id: str) -> Reference:
    req = src.requests[case_id]
    as_of = date.fromisoformat(req.as_of)
    A = req.as_of
    text = textreader.read(req.question, as_of)
    scopes = {r["scope_id"]: r for r in src.q("case_scopes", "select * from case_scopes where case_id=?", (case_id,))}
    ads = {r["ad_id"]: r for r in src.q("ads", "select * from ads where campaign_id=?", (req.campaign_id,))}
    campaign_ads = {a: r for a, r in ads.items() if r["ad_source"] == "campaign"}
    peer_ads = {a for a, r in ads.items() if r["ad_source"] == "peer"}
    admissible: set = {case_id, req.campaign_id} | set(scopes) | set(ads)
    future: dict = {}
    options: dict = {}
    assumptions: list = []

    deliveries = []
    for sc in scopes:
        for d in src.q("delivery_report", "select * from delivery_report where scope_id=?", (sc,)):
            if d["delivery_date"] > A:
                future[d["delivery_id"]] = d["delivery_date"]
                continue
            deliveries.append(d)
            admissible.add(d["delivery_id"])
    by_opt: dict = {}
    for d in deliveries:
        if d["ad_id"] in campaign_ads:
            by_opt.setdefault((d["ad_id"], d["scope_id"]), []).append(d)

    def outcome_of(did: str) -> tuple:
        for r in src.q("outcome_reports", "select report_id, reported_on from outcome_reports where delivery_id=?", (did,)):
            (admissible.add(r["report_id"]) if r["reported_on"] <= A else future.__setitem__(r["report_id"], r["reported_on"]))
        rows = src.q("outcome_reports", "select * from outcome_reports where delivery_id=? and event=?", (did, req.success_event))
        vis = [r for r in rows if r["reported_on"] <= A]
        for r in _latest(vis, "reported_on", "report_id"):
            if r["measurement_definition"] and OTHER_POPULATION.search(r["measurement_definition"]):
                continue
            if r["count"] is None or (r["settles_on"] and r["settles_on"] > A):
                return "pending", None, r["report_id"]
            return "confirmed", r["count"], r["report_id"]
        return "unavailable", None, None

    def secondary_of(did: str) -> tuple:
        rows = src.q("secondary_reports", "select * from secondary_reports where delivery_id=?", (did,))
        vis = []
        for r in rows:
            if r["reported_on"] > A:
                future[r["report_id"]] = r["reported_on"]
            else:
                admissible.add(r["report_id"])
                if r["metric"] == req.secondary_metric:
                    vis.append(r)
        for r in _latest(vis, "reported_on", "report_id"):
            if r["numerator"] is None or (r["settles_on"] and r["settles_on"] > A):
                return "pending", None, None, r["report_id"]
            return "confirmed", r["numerator"], r["denominator"], r["report_id"]
        return "unavailable", None, None, None

    # limits visible at as_of
    limits: dict = {}
    not_yet_effective: dict = {}
    for sc in scopes:
        for r in src.q("ad_limits", "select * from ad_limits where scope_id=?", (sc,)):
            if r["reported_on"] > A:
                future[r["limit_id"]] = r["reported_on"]
                continue
            admissible.add(r["limit_id"])
            if r["effective_on"] > A:
                not_yet_effective[r["limit_id"]] = r["effective_on"]
                continue
            limits.setdefault((r["ad_id"], sc), []).append(r)

    for key, dl in sorted(by_opt.items()):
        ad, sc = key
        spend = sum((money(d["spend_usd"]) for d in dl), Fraction(0))
        ost, oc, orep = "confirmed", 0, []
        sst, sn, sd, srep = "confirmed", 0, 0, []
        for d in dl:
            st, c, rid = outcome_of(d["delivery_id"])
            orep.append(rid)
            if st == "pending":
                ost = "pending"
            elif st == "unavailable" and ost != "pending":
                ost = "unavailable"
            elif st == "confirmed" and oc is not None:
                oc += c
            s2, n, den, sid = secondary_of(d["delivery_id"])
            srep.append(sid)
            if s2 == "pending":
                sst = "pending"
            elif s2 == "unavailable" and sst != "pending":
                sst = "unavailable"
            elif s2 == "confirmed":
                sn += n
                sd += den
        o = Option(ad, sc, bool(scopes[sc]["eligible"]), [d["delivery_id"] for d in dl], spend, ost, oc if ost == "confirmed" else None,
                   orep, sst, sn if sst == "confirmed" else None, sd if sst == "confirmed" else None, srep)
        # secondary
        if sst == "confirmed":
            if sd == 0:
                o.sec_status = "unavailable"
            else:
                o.sec_value = Fraction(100 * sn, sd)
                lim = req.secondary_limit
                o.meets = o.sec_value <= lim if req.secondary_operator == "<=" else o.sec_value >= lim
        # limits and unit value
        lrows = _latest(limits.get(key, []), "effective_on", "limit_id")
        lrows = sorted(lrows, key=lambda r: (r["effective_on"], r["reported_on"], id_num(r["limit_id"])), reverse=True)
        cur = [r for r in lrows if not NOT_CURRENT_LIMIT.search(r["reason"])]
        if cur:
            r = cur[0]
            o.limit_ids.append(r["limit_id"])
            if r["max_spend_usd"] is not None and BLOCK_REASON.search(r["reason"]):
                o.block_price = int(money(r["max_spend_usd"])) if money(r["max_spend_usd"]).denominator == 1 else None
            elif r["max_spend_usd"] is not None:
                o.cap, o.cap_source = math.floor(money(r["max_spend_usd"])), r["limit_id"]
        scap = scopes[sc]["max_spend_usd"]
        if scap is not None and o.block_price is None:
            o.cap = math.floor(money(scap)) if o.cap is None else min(o.cap, math.floor(money(scap)))
            o.cap_source = o.cap_source or sc
        if req.outcome_value is not None:
            o.unit_value = req.outcome_value - (req.incentive_cost or 0)
        elif ad in text.unit_values:
            o.unit_value = text.unit_values[ad] - (req.incentive_cost or 0)
        else:
            for r in cur:
                m = CONTRIBUTION.search(r["reason"])
                if m:
                    o.unit_value = Fraction(m.group(1)) - (req.incentive_cost or 0)
                    break
        # primary
        if ost == "confirmed":
            if req.objective == "cost_per_outcome":
                if oc > 0:
                    o.primary_value, o.primary_status = spend / oc, "confirmed"
                    o.weight = Fraction(oc) / spend if spend else None
                else:
                    o.primary_status = "unavailable"
                    o.weight = Fraction(0)
            elif req.objective == "max_confirmed_outcomes":
                o.primary_value, o.primary_status = Fraction(oc), "confirmed"
                o.weight = Fraction(oc) / spend if spend else None
            elif req.objective == "net_value":
                if o.unit_value is not None:
                    o.primary_value, o.primary_status = oc * o.unit_value - spend, "confirmed"
                    o.weight = (oc * o.unit_value) / spend - 1 if spend else None
                else:
                    o.primary_status = "unavailable"
        else:
            o.primary_status = ost
        if o.block_price is not None and ost == "confirmed" and spend:
            proj = math.floor(Fraction(o.block_price) * oc / spend)
            o.block_value = Fraction(proj) if req.objective != "net_value" else (proj * o.unit_value - o.block_price if o.unit_value is not None else None)
        # fundability (the evaluator's own rule set)
        nf = o.not_fundable
        if not o.eligible:
            nf.append("ineligible_scope")
        if o.primary_status != "confirmed":
            nf.append(f"primary_{o.primary_status}")
        if o.sec_status != "confirmed":
            nf.append(f"secondary_{o.sec_status}")
        elif not o.meets:
            nf.append("secondary_fails_limit")
        val = o.block_value if o.block_price is not None else o.weight
        if o.primary_status == "confirmed" and (val is None or val <= 0):
            nf.append("non_positive_value")
        if o.block_price is None and o.cap is not None and o.cap <= 0:
            nf.append("cap_zero")
        if text.min_confirmed is not None and (o.outcomes or 0) < text.min_confirmed:
            nf.append("below_min_evidence")
        options[key] = o

    # extra gates named in the text (e.g. "Require zero live-mode misroutes in the separate ... review")
    for g in text.extra_gates:
        words = set(re.findall(r"[a-z]+", g["metric_words"].replace("-", " ")))
        for o in options.values():
            rows = [r for d in o.deliveries for r in src.q("secondary_reports", "select * from secondary_reports where delivery_id=? and reported_on<=?", (d, A))]
            rows = [r for r in rows if r["metric"] != req.secondary_metric and len(words & set(r["metric"].split("_"))) >= 2]
            if not rows:
                if o.eligible:
                    o.not_fundable.append("extra_gate_unavailable")
                continue
            latest = {}
            for r in _latest(rows, "reported_on", "report_id"):
                latest.setdefault(r["delivery_id"], r)
            if any(r["numerator"] is None for r in latest.values()):
                o.not_fundable.append("extra_gate_pending")
            elif sum(r["numerator"] for r in latest.values()) != 0:
                o.not_fundable.append("extra_gate_failed")
                o.extra_gate_fail = True

    # conditions "only if the current cohort has a settled count of zero" -> state per named ad
    # shared caps from the text: latest version effective by as_of
    shared = []
    for sc_ in text.shared_caps:
        vis = [(d, a) for d, a in sc_["versions"] if d <= as_of]
        if vis:
            d, a = max(vis)
            shared.append((frozenset(k for k in options if k[0] in sc_["ads"]), math.floor(a), f"text cap effective {d}"))
    # comparisons visible at as_of whose deliveries are this case's
    case_dl = {d["delivery_id"] for d in deliveries} | set(future)
    comps: dict = {}
    future_comps: set = set()
    for r in src.q("ab_tests", "select * from ab_tests"):
        if r["delivery_id"] in case_dl or r["delivery_id"] in admissible:
            if r["reported_on"] > A:
                future_comps.add(r["comparison_id"])
                future[r["comparison_id"]] = r["reported_on"]
                continue
            comps.setdefault(r["comparison_id"], {}).setdefault(r["arm_id"], []).append(r["delivery_id"])
            admissible.add(r["comparison_id"])
            admissible.add(r["arm_id"])
    # arms may reference deliveries in other (peer) scopes: make them admissible evidence of the comparison
    for cid, arms in comps.items():
        for dls in arms.values():
            for did in dls:
                if did not in admissible:
                    dd = src.q("delivery_report", "select * from delivery_report where delivery_id=?", (did,))
                    if dd and dd[0]["delivery_date"] <= A:
                        admissible.add(did)
    # peer deliveries and their reports (context only)
    for pa in peer_ads:
        for d in src.q("delivery_report", "select * from delivery_report where ad_id=? and delivery_date<=?", (pa, A)):
            admissible.add(d["delivery_id"])
            admissible.add(d["scope_id"])
            for r in src.q("outcome_reports", "select report_id, reported_on from outcome_reports where delivery_id=?", (d["delivery_id"],)):
                (admissible.add(r["report_id"]) if r["reported_on"] <= A else future.__setitem__(r["report_id"], r["reported_on"]))
            for r in src.q("secondary_reports", "select report_id, reported_on from secondary_reports where delivery_id=?", (d["delivery_id"],)):
                (admissible.add(r["report_id"]) if r["reported_on"] <= A else future.__setitem__(r["report_id"], r["reported_on"]))
    segs = {}
    for did in list(admissible):
        if did.startswith("delivery_"):
            for s in src.q("video_segment_metrics", "select * from video_segment_metrics where delivery_id=?", (did,)):
                if s["reported_on"] <= A:
                    segs[s["segment_report_id"]] = s
                    admissible.add(s["segment_report_id"])
                else:
                    future[s["segment_report_id"]] = s["reported_on"]
    if req.objective == "net_value" and req.outcome_value is None:
        assumptions.append("net value unit read from the latest current ad-limit contribution text")
    return Reference(req, as_of, text, scopes, options, shared, admissible, future, comps, future_comps, campaign_ads, peer_ads, segs, assumptions,
                     not_yet_effective)


def zero_condition_state(src: Sources, ref: Reference, ad: str) -> str:
    """Current cohort = the named ad's latest delivery (by date, then id) in an ELIGIBLE case scope, visible at as_of."""
    cands = []
    for o in ref.options.values():
        if o.ad == ad and o.eligible:
            for did in o.deliveries:
                d = src.q("delivery_report", "select delivery_date from delivery_report where delivery_id=?", (did,))[0]
                cands.append((d["delivery_date"], id_num(did), did))
    if not cands:
        return "no_eligible_cohort"
    did = max(cands)[2]
    rows = [r for r in src.q("outcome_reports", "select * from outcome_reports where delivery_id=? and event=?", (did, ref.req.success_event))
            if r["reported_on"] <= ref.req.as_of]
    for r in _latest(rows, "reported_on", "report_id"):
        if r["count"] is None or (r["settles_on"] and r["settles_on"] > ref.req.as_of):
            return "pending"
        return "met" if r["count"] == 0 else "not_met"
    return "unavailable"
