"""Peer-benchmark comparability (problem_statement.md: "Use supplied peer performance as a benchmark only when the goal, audience, and
measurement window are comparable").

Deterministic: every peer delivery visible at as_of is compared with the client's eligible scopes and qualifying-outcome definition on
objective/outcome event, measurement definition, market, audience, placement and reporting window. A peer that differs on any of these is
context only (creative inspiration) and its numbers never enter metrics, eligibility, allocation or a benchmark claim."""
from __future__ import annotations

from datetime import date
from typing import Optional

WINDOW_DAYS = 21          # a peer flight further than this from every client delivery is a different measurement window


def _defs(rt, delivery_ids: list, event: str, as_of: str) -> set:
    if not delivery_ids:
        return set()
    q = ",".join("?" * len(delivery_ids))
    rows = rt.ds.query("outcome_reports", f"select measurement_definition from outcome_reports where delivery_id in ({q}) and event=? and reported_on<=?",
                       (*delivery_ids, event, as_of))
    return {(r["measurement_definition"] or "").strip().lower() for r in rows if r["measurement_definition"]}


def assess(rt, req, ev) -> list:
    A = req.as_of.isoformat()
    peers = rt.ds.query("ads", "select ad_id, brand, ad_copy, cta, media_path from ads where ad_source='peer' and campaign_id=?", (req.campaign_id,))
    if not peers:
        return []
    elig = [s for s in ev.scopes if s.eligible]
    client_dates = [d.delivery_date for d in ev.deliveries]
    client_defs = _defs(rt, [d.delivery_id for d in ev.deliveries], req.success_event, A)
    client_windows = {r.window_days for r in getattr(ev, "secondary_rows", [])} if hasattr(ev, "secondary_rows") else set()
    out = []
    for p in peers:
        for d in rt.ds.query("delivery_report", "select * from delivery_report where ad_id=? and delivery_date<=?", (p["ad_id"], A)):
            sc = rt.ds.query("case_scopes", "select * from case_scopes where scope_id=?", (d["scope_id"],))
            sc = sc[0] if sc else {}
            mism: list = []
            orow = rt.ds.query("outcome_reports", "select * from outcome_reports where delivery_id=? and reported_on<=? order by reported_on desc, report_id desc",
                               (d["delivery_id"], A))
            ev_rows = [r for r in orow if r["event"] == req.success_event]
            if not ev_rows:
                mism.append("goal: no report of the client's qualifying outcome event")
            else:
                pdef = (ev_rows[0]["measurement_definition"] or "").strip().lower()
                if client_defs and pdef and pdef not in client_defs:
                    mism.append("qualifying-outcome definition differs")
            for f, label in (("country", "market"), ("region", "market"), ("audience", "audience"), ("platform", "placement"), ("channel", "placement"),
                             ("language", "audience language")):
                pv = sc.get(f)
                if pv is not None and elig and all(getattr(s, f) != pv for s in elig):
                    mism.append(f"{label} differs ({f}: {pv})")
            pdate = date.fromisoformat(d["delivery_date"])
            if client_dates and min(abs((pdate - c).days) for c in client_dates) > WINDOW_DAYS:
                mism.append(f"measurement window differs (peer flight {d['delivery_date']})")
            srow = rt.ds.query("secondary_reports", "select window_days from secondary_reports where delivery_id=? and metric=? and reported_on<=?",
                               (d["delivery_id"], req.secondary_metric, A))
            if client_windows and srow and srow[0]["window_days"] not in client_windows:
                mism.append("secondary review window differs")
            count = ev_rows[0]["count"] if ev_rows else None
            out.append({"ad_id": p["ad_id"], "brand": p["brand"], "delivery_id": d["delivery_id"], "scope_id": d["scope_id"],
                        "outcome_report": ev_rows[0]["report_id"] if ev_rows else None, "spend_usd": d["spend_usd"], "outcomes": count,
                        "comparable": not mism, "mismatches": list(dict.fromkeys(mism))})
    rt._note("get_peer_benchmarks", {"campaign_id": req.campaign_id},
             sorted({x for o in out for x in (o["ad_id"], o["delivery_id"], o["scope_id"], o["outcome_report"]) if x}), {"n": len(out)})
    return out


def evidence_detail(p: dict) -> str:
    if p["comparable"]:
        return (f"Peer {p['brand']} {p['ad_id']}: comparable goal, audience, placement and window; "
                f"{p['outcomes'] if p['outcomes'] is not None else 'no settled'} qualifying outcomes on ${p['spend_usd']:g} (benchmark only, never funded)")
    return f"Peer {p['brand']} {p['ad_id']}: not a fair benchmark ({'; '.join(p['mismatches'][:3])}); creative context only"
