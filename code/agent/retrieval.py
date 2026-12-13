"""Authoritative evidence retrieval (read-only). Typed tools with provenance.

Invariants (enforced here, tested in tests/test_retrieval.py):
  * temporal admissibility is applied in SQL *before* any record leaves this module;
  * semantic admissibility (does a newer report measure the right population?) is a separate step,
    delegated to a DefinitionAssessor (LLM in production, keyword fallback otherwise);
  * a future record is never consulted, not even to invalidate an earlier one;
  * one report is selected per delivery before aggregation, so duplicates/joins cannot inflate counts;
  * peer data is returned only through peer_benchmarks() and has a distinct type.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from fractions import Fraction
from typing import Optional, Protocol

from .data import Dataset, parse_brief, parse_date
from .errors import LeakageError
from .models import (Brief, Delivery, Evidence, LimitRow, LimitSelection, Observation, OutcomeSelection, Request,
                     Scope, SecondarySelection, Status)


# ---------------------------------------------------------------------------------------------
# semantic admissibility of measurement definitions
# ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Assessment:
    cls: str          # qualifying | non_qualifying | pending | unclear
    reason: str
    method: str       # llm | fallback | trivial


class DefinitionAssessor(Protocol):
    def assess(self, definitions: list, counting_rule: str, event: str) -> dict: ...


_NONQUAL = re.compile(r"dashboard|rolling|placeholder|planning|partial export|peer exercise|includes? repeated|pending model checks|operational", re.I)
_PENDING = re.compile(r"still open|reconciliation pending|pending\b|not yet|awaiting", re.I)


class KeywordAssessor:
    """Deterministic fallback. Marked method='fallback' so callers can report a *degraded* decision."""

    def assess(self, definitions, counting_rule, event):
        out = {}
        for d in definitions:
            if _NONQUAL.search(d) and not re.search(r"signed|reconcil", d, re.I):
                out[d] = Assessment("non_qualifying", "keyword: operational/rolling/placeholder export", "fallback")
            elif _PENDING.search(d):
                out[d] = Assessment("pending", "keyword: review/reconciliation still open", "fallback")
            else:
                out[d] = Assessment("qualifying", "keyword: no exclusion marker", "fallback")
        return out


# ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class ComparisonArm:
    comparison_id: str
    arm_id: str
    delivery_id: str
    ad_id: str
    scope_id: str
    assignment_method: str
    changed_element: str
    held_fixed: str
    reported_on: date


@dataclass(frozen=True)
class PeerBenchmark:
    """Context only. Deliberately not interchangeable with campaign option data."""
    ad_id: str
    brand: str
    scope_id: str
    spend_usd: Decimal
    outcomes: Optional[int]
    status: str
    source_ids: tuple
    context_only: bool = True


class Retriever:
    def __init__(self, ds: Dataset, request: Request, assessor: Optional[DefinitionAssessor] = None, tracer=None):
        self.ds, self.req = ds, request
        self.assessor = assessor or KeywordAssessor()
        self.tracer = tracer
        self.sources: set = set()
        self._scopes: Optional[list] = None
        self._deliveries: Optional[list] = None
        self.assessments: dict = {}              # definition text -> Assessment (for trace/degraded accounting)
        self.counting_rule: Optional[str] = None  # quoted counting rule from interpretation (falls back to full request text)

    # -- helpers ---------------------------------------------------------------------------------
    @property
    def as_of(self) -> date:
        return self.req.as_of

    def _note(self, tool: str, args: dict, ids, summary: dict | None = None):
        ids = [i for i in ids if i]
        self.sources.update(ids)
        if self.tracer:
            self.tracer.tool(tool, args, sorted(set(ids)), summary or {})

    def _guard(self, d: Optional[date], what: str):
        if d is not None and d > self.as_of:
            raise LeakageError(f"{what} dated after as_of", date=d.isoformat(), as_of=self.as_of.isoformat())

    @staticmethod
    def _in(n: int) -> str:
        return ",".join("?" * n) or "NULL"

    # -- request / brief ---------------------------------------------------------------------------
    def brief(self) -> Optional[Brief]:
        b = self.ds.briefs().get(self.req.campaign_id)
        self._note("get_campaign_brief", {"campaign_id": self.req.campaign_id}, [b.path if b else None])
        return b

    # -- scopes -----------------------------------------------------------------------------------
    def scopes(self) -> list:
        if self._scopes is None:
            rows = self.ds.query("case_scopes", "select * from case_scopes where case_id=? order by scope_id", (self.req.case_id,))
            self._scopes = [Scope(r["scope_id"], r["case_id"], r["country"], r["region"], r["audience"], r["platform"], r["channel"],
                                  r["device"], r["os"], r["language"], r["age_band"], bool(r["eligible"]),
                                  None if r["max_spend_usd"] is None else Decimal(str(r["max_spend_usd"]))) for r in rows]
            self._note("get_scope_eligibility", {"case_id": self.req.case_id}, [s.scope_id for s in self._scopes],
                       {"eligible": sum(s.eligible for s in self._scopes), "total": len(self._scopes)})
        return self._scopes

    # -- deliveries ---------------------------------------------------------------------------------
    def deliveries(self) -> list:
        """Campaign-ad deliveries in this case's scopes, delivery identity preserved (one row per delivery_id)."""
        if self._deliveries is None:
            ids = [s.scope_id for s in self.scopes()]
            rows = self.ds.query("delivery_report", f"select * from delivery_report where scope_id in ({self._in(len(ids))}) and delivery_date<=? order by scope_id, ad_id, delivery_date, delivery_id", (*ids, self.as_of.isoformat()))
            peer_ads = {r["ad_id"] for r in self.ds.query("ads", "select ad_id from ads where ad_source='peer'")}
            out = []
            for r in rows:
                if r["ad_id"] in peer_ads:
                    continue                      # peer observations never enter campaign metrics
                out.append(Delivery(r["delivery_id"], r["scope_id"], r["ad_id"], parse_date(r["delivery_date"]), r["impressions"], r["clicks"], Decimal(str(r["spend_usd"]))))
            for d in out:
                self._guard(d.delivery_date, "delivery")
            self._deliveries = out
            self._note("get_delivery_records", {"case_id": self.req.case_id}, [d.delivery_id for d in out], {"n": len(out)})
        return self._deliveries

    def option_deliveries(self) -> dict:
        out: dict = {}
        for d in self.deliveries():
            out.setdefault((d.ad_id, d.scope_id), []).append(d)
        return out

    # -- outcomes -----------------------------------------------------------------------------------
    def outcomes(self, deliveries: Optional[list] = None) -> dict:
        deliveries = deliveries if deliveries is not None else self.deliveries()
        ids = [d.delivery_id for d in deliveries]
        rows = self.ds.query("outcome_reports",
                             f"select * from outcome_reports where delivery_id in ({self._in(len(ids))}) and event=? and reported_on<=? "
                             f"order by delivery_id, reported_on desc, report_id desc", (*ids, self.req.success_event, self.as_of.isoformat()))
        defs = sorted({r["measurement_definition"] for r in rows if r["measurement_definition"]})
        verdicts = self.assessor.assess(defs, self.counting_rule or self.req.question, self.req.success_event) if defs else {}
        self.assessments.update(verdicts)
        by_d: dict = {}
        for r in rows:
            by_d.setdefault(r["delivery_id"], []).append(r)
        out = {}
        for d in ids:
            out[d] = self._select_outcome(d, by_d.get(d, []), verdicts)
        self._note("get_outcome_reports", {"event": self.req.success_event},
                   [o.report_id for o in out.values()] + [rid for o in out.values() for rid, _ in o.rejected],
                   {"confirmed": sum(o.observation.status is Status.CONFIRMED for o in out.values()),
                    "pending": sum(o.observation.status is Status.PENDING for o in out.values()),
                    "unavailable": sum(o.observation.status is Status.UNAVAILABLE for o in out.values())})
        return out

    def _select_outcome(self, delivery_id: str, rows: list, verdicts: dict) -> OutcomeSelection:
        rejected, methods = [], []
        for r in rows:                                          # newest first
            rep = parse_date(r["reported_on"]); self._guard(rep, "outcome report")
            definition = r["measurement_definition"] or ""
            a = verdicts.get(definition) if definition else Assessment("qualifying", "no definition text", "trivial")
            if definition:
                methods.append(a.method)
            if a.cls == "non_qualifying":
                rejected.append((r["report_id"], a.reason))     # newer but incompatible population: skip, keep looking
                continue
            src = (r["report_id"],)
            settles = parse_date(r["settles_on"]) if r["settles_on"] else None
            if a.cls in ("pending", "unclear") or r["count"] is None:      # an unclear definition is never counted as confirmed (conservative, disclosed)
                obs = Observation(Status.PENDING, None, src, a.reason if a.cls == "pending" else "definition unclear; not counted" if a.cls == "unclear" else "count not reported")
            elif settles and settles > self.as_of:
                obs = Observation(Status.PARTIAL_WINDOW, Fraction(r["count"]), src, f"settles {settles}")
            else:
                obs = Observation(Status.CONFIRMED, Fraction(r["count"]), src, "unclear definition" if a.cls == "unclear" else "")
            return OutcomeSelection(delivery_id, obs, r["report_id"], rep, definition or None, tuple(rejected), tuple(methods))
        return OutcomeSelection(delivery_id, Observation(Status.UNAVAILABLE, None, (), "no admissible outcome report"), None, None, None, tuple(rejected), tuple(methods))

    # -- secondary ----------------------------------------------------------------------------------
    def secondaries(self, deliveries: Optional[list] = None) -> dict:
        deliveries = deliveries if deliveries is not None else self.deliveries()
        ids = [d.delivery_id for d in deliveries]
        rows = self.ds.query("secondary_reports",
                             f"select * from secondary_reports where delivery_id in ({self._in(len(ids))}) and metric=? and reported_on<=? "
                             f"order by delivery_id, reported_on desc, report_id desc", (*ids, self.req.secondary_metric, self.as_of.isoformat()))
        first: dict = {}
        for r in rows:
            first.setdefault(r["delivery_id"], r)               # newest admissible row per delivery
        out = {}
        for d in ids:
            r = first.get(d)
            if r is None:
                out[d] = SecondarySelection(d, Observation(Status.UNAVAILABLE, None, (), "no secondary report"))
                continue
            rep = parse_date(r["reported_on"]); self._guard(rep, "secondary report")
            settles = parse_date(r["settles_on"]) if r["settles_on"] else None
            src = (r["report_id"],)
            if r["numerator"] is None:
                obs = Observation(Status.PENDING, None, src, f"review settles {settles}" if settles else "numerator not reported")
            elif settles and settles > self.as_of:
                obs = Observation(Status.PARTIAL_WINDOW, Fraction(r["numerator"]), src, f"settles {settles}")
            else:
                obs = Observation(Status.CONFIRMED, Fraction(r["numerator"]), src)
            out[d] = SecondarySelection(d, obs, r["denominator"], r["numerator"], r["window_days"], settles, r["report_id"], rep)
        self._note("get_secondary_reports", {"metric": self.req.secondary_metric}, [s.report_id for s in out.values()],
                   {"pending": sum(s.observation.status is Status.PENDING for s in out.values()),
                    "unavailable": sum(s.observation.status is Status.UNAVAILABLE for s in out.values())})
        return out

    # -- limits -----------------------------------------------------------------------------------
    def limit_rows(self) -> list:
        """All limit rows both reported and effective by as_of (temporal admissibility only)."""
        ids = [s.scope_id for s in self.scopes()]
        rows = self.ds.query("ad_limits", f"select * from ad_limits where scope_id in ({self._in(len(ids))}) and reported_on<=? and effective_on<=? "
                             f"order by scope_id, ad_id, effective_on desc, reported_on desc, limit_id desc", (*ids, self.as_of.isoformat(), self.as_of.isoformat()))
        out = []
        for r in rows:
            row = LimitRow(r["limit_id"], r["scope_id"], r["ad_id"], None if r["max_spend_usd"] is None else Decimal(str(r["max_spend_usd"])),
                           r["remaining_capacity"], parse_date(r["effective_on"]), parse_date(r["reported_on"]), r["reason"] or "")
            self._guard(row.effective_on, "limit effective_on"); self._guard(row.reported_on, "limit reported_on")
            out.append(row)
        self._note("get_spending_limits", {"case_id": self.req.case_id}, [r.limit_id for r in out], {"rows": len(out)})
        return out

    def limits(self, rows: Optional[list] = None) -> dict:
        rows = rows if rows is not None else self.limit_rows()
        by: dict = {}
        for r in rows:                                          # rows arrive newest-effective first
            by.setdefault((r.scope_id, r.ad_id), []).append(r)
        return {k: LimitSelection(k[0], k[1], v[0], tuple(x.limit_id for x in v[1:])) for k, v in by.items()}

    # -- comparisons / creative / media / video / peers --------------------------------------------------
    def comparisons(self) -> list:
        ids = [d.delivery_id for d in self.deliveries()]
        dmap = {d.delivery_id: d for d in self.deliveries()}
        rows = self.ds.query("ab_tests", f"select * from ab_tests where delivery_id in ({self._in(len(ids))}) and reported_on<=? order by comparison_id, arm_id, delivery_id", (*ids, self.as_of.isoformat()))
        arms = []
        for r in rows:
            d = dmap[r["delivery_id"]]; rep = parse_date(r["reported_on"]); self._guard(rep, "A/B record")
            arms.append(ComparisonArm(r["comparison_id"], r["arm_id"], r["delivery_id"], d.ad_id, d.scope_id, r["assignment_method"], r["changed_element"], r["held_fixed"], rep))
        self._note("get_ab_comparisons", {}, sorted({a.comparison_id for a in arms}), {"arms": len(arms)})
        return arms

    def creative_metadata(self, ad_ids: Optional[list] = None) -> list:
        ad_ids = ad_ids or sorted({d.ad_id for d in self.deliveries()})
        rows = self.ds.query("ads", f"select * from ads where ad_id in ({self._in(len(ad_ids))}) and ad_source='campaign' order by ad_id", tuple(ad_ids))
        self._note("get_creative_metadata", {"ads": ad_ids}, [r["ad_id"] for r in rows])
        return rows

    def media_assets(self, ad_ids: Optional[list] = None) -> list:
        out = []
        for r in self.creative_metadata(ad_ids):
            for rel in self.ds.media_paths(r["media_path"]):
                p = self.ds.media_file(rel)
                out.append({"ad_id": r["ad_id"], "path": rel, "kind": "video" if rel.lower().endswith(".mp4") else "image", "exists": p.is_file(), "bytes": p.stat().st_size if p.is_file() else None})
        self._note("get_media_assets", {}, [a["ad_id"] for a in out])
        return out

    def video_segments(self, delivery_ids: Optional[list] = None) -> list:
        ids = delivery_ids or [d.delivery_id for d in self.deliveries()]
        allowed = {d.delivery_id for d in self.deliveries()}
        ids = [i for i in ids if i in allowed]
        rows = self.ds.query("video_segment_metrics", f"select * from video_segment_metrics where delivery_id in ({self._in(len(ids))}) and reported_on<=? order by delivery_id, segment_start_ms", (*ids, self.as_of.isoformat()))
        for r in rows:
            self._guard(parse_date(r["reported_on"]), "video segment")
        self._note("get_video_segments", {}, [r["segment_report_id"] for r in rows], {"n": len(rows)})
        return rows

    def peer_benchmarks(self) -> list:
        """Peer ads of the same campaign (case_id NULL scopes). Context only; never used for metrics."""
        peers = self.ds.query("ads", "select ad_id, brand from ads where ad_source='peer' and campaign_id=?", (self.req.campaign_id,))
        out = []
        for p in peers:
            drows = self.ds.query("delivery_report", "select * from delivery_report where ad_id=? and delivery_date<=?", (p["ad_id"], self.as_of.isoformat()))
            for d in drows:
                o = self.ds.query("outcome_reports", "select report_id,count from outcome_reports where delivery_id=? and event=? and reported_on<=? order by reported_on desc, report_id desc limit 1", (d["delivery_id"], self.req.success_event, self.as_of.isoformat()))
                out.append(PeerBenchmark(p["ad_id"], p["brand"], d["scope_id"], Decimal(str(d["spend_usd"])), o[0]["count"] if o else None,
                                         "confirmed" if o and o[0]["count"] is not None else "unavailable", (d["delivery_id"],) + ((o[0]["report_id"],) if o else ())))
        self._note("get_peer_benchmarks", {"campaign_id": self.req.campaign_id}, [x for b in out for x in b.source_ids], {"n": len(out)})
        return out

    # -- bundle -------------------------------------------------------------------------------------
    def gather(self) -> Evidence:
        scopes, deliveries = self.scopes(), self.deliveries()
        lrows = self.limit_rows()
        ev = Evidence(self.req, self.brief(), scopes, deliveries, self.outcomes(deliveries), self.secondaries(deliveries), self.limits(lrows), lrows)
        ev.source_ids = set(self.sources)
        return ev
