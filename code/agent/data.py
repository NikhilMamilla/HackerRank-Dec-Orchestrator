"""Read-only dataset access and mechanical schema validation.

Production code only ever opens the *input* files below. Worked outputs / validation labels are
deliberately not addressable here (see config.FORBIDDEN_INPUTS and tests/test_isolation.py).
"""
from __future__ import annotations

import csv
import re
import sqlite3
import threading
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .config import FORBIDDEN_INPUTS
from .errors import DataError, SchemaViolationError
from .models import Brief, Delivery, Objective, Request, Scope

DBS = ("case_scopes", "ads", "ad_limits", "ab_tests", "delivery_report", "outcome_reports",
       "secondary_reports", "video_segment_metrics")
REQUEST_FILES = ("marketing_requests.csv", "sample_marketing_requests.csv")   # both are inputs (no answers)
REQUEST_COLUMNS = ("case_id", "campaign_id", "question", "as_of", "decision_deadline", "budget_usd", "objective",
                   "success_event", "outcome_value_usd", "incentive_cost_usd", "secondary_metric",
                   "secondary_operator", "secondary_limit_pct")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class Violation:
    source: str
    key: str
    field: str
    code: str
    message: str

    def __str__(self):
        return f"{self.source}[{self.key}].{self.field}: {self.code}: {self.message}"


def parse_date(s, field="date") -> date:
    if not isinstance(s, str) or not ISO.match(s):
        raise SchemaViolationError(f"{field}: not an ISO date", value=repr(s)[:40])
    try:
        return date.fromisoformat(s)
    except ValueError as e:
        raise SchemaViolationError(f"{field}: invalid date", value=s) from e


def parse_decimal(s, field="number") -> Decimal:
    try:
        d = Decimal(str(s))
    except (InvalidOperation, ValueError) as e:
        raise SchemaViolationError(f"{field}: not a number", value=repr(s)[:40]) from e
    if not d.is_finite():
        raise SchemaViolationError(f"{field}: not finite", value=repr(s)[:40])
    return d


class Dataset:
    """Thread-safe, read-only access to the dataset directory."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self._local = threading.local()
        self._all: list = []
        self._reg_lock = threading.Lock()
        if not self.root.is_dir():
            raise DataError("dataset directory missing")

    # --- sqlite ---------------------------------------------------------------------------
    def _conn(self, db: str) -> sqlite3.Connection:
        if db not in DBS:
            raise DataError("unknown database", db=db)
        cache = getattr(self._local, "c", None)
        if cache is None:
            cache = self._local.c = {}
        if db not in cache:
            p = (self.root / f"{db}.sqlite").resolve()
            if not p.is_file():
                raise DataError("database file missing", db=db)
            c = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True, check_same_thread=False)
            with self._reg_lock:
                self._all.append(c)
            c.execute("pragma query_only=on")
            c.row_factory = sqlite3.Row
            cache[db] = c
        return cache[db]

    def close(self):
        """Close this thread's connections and every connection opened by any thread (deterministic cleanup)."""
        with self._reg_lock:
            for c in self._all:
                try:
                    c.close()
                except sqlite3.Error:
                    pass
            self._all.clear()
        self._local.c = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def query(self, db: str, sql: str, params=()) -> list:
        return [dict(r) for r in self._conn(db).execute(sql, params).fetchall()]

    def table_columns(self, db: str, table: str) -> dict:
        return {r["name"]: (r["type"] or "").upper() for r in self._conn(db).execute(f"pragma table_info({table})")}

    # --- csv / briefs ---------------------------------------------------------------------
    def read_csv(self, name: str) -> list:
        if name in FORBIDDEN_INPUTS or name not in REQUEST_FILES:
            raise DataError("file is not an allowed production input", file=name)
        with open(self.root / name, encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            missing = [c for c in REQUEST_COLUMNS if c not in (rd.fieldnames or [])]
            if missing:
                raise SchemaViolationError("request columns missing", file=name, missing=missing)
            return list(rd)

    def request_rows(self, include_samples: bool = False) -> list:
        rows = self.read_csv("marketing_requests.csv")
        return rows + (self.read_csv("sample_marketing_requests.csv") if include_samples else [])

    def briefs(self) -> dict:
        out = {}
        for p in sorted((self.root / "campaign_briefs").glob("*.md")):
            b = parse_brief(p.read_text(encoding="utf-8"), p.name)
            out[b.campaign_id] = b
        return out

    def media_paths(self, media_path: str) -> list:
        """Carousel entries are newline-separated; returns existing absolute-free relative names."""
        return [x.strip() for x in (media_path or "").split("\n") if x.strip()]

    def media_file(self, rel: str) -> Path:
        p = (self.root / rel).resolve()
        if self.root.resolve() not in p.parents:
            raise DataError("media path escapes dataset", path=rel)
        return p


def parse_brief(text: str, filename: str) -> Brief:
    m = re.search(r"`(campaign_\d+)`", text)
    if not m:
        raise SchemaViolationError("brief has no campaign id", file=filename)
    title = text.splitlines()[0].lstrip("# ").strip()
    sections = {}
    for lab, body in re.findall(r"-\s+\*\*([^*]+)\*\*\s+(.*)", text):
        sections[lab.strip()] = body.strip()

    def usd(label):
        v = sections.get(label)
        n = re.search(r"USD\s+([\d,]+)", v or "")
        return int(n.group(1).replace(",", "")) if n else None

    return Brief(m.group(1), title, filename, sections, usd("Total budget"), usd("Testing allowance"), text)


def build_request(row: dict) -> Request:
    """Strict conversion; raises SchemaViolationError rather than coercing."""
    cid = row.get("case_id", "")
    try:
        obj = Objective(row["objective"])
    except ValueError as e:
        raise SchemaViolationError("unsupported objective", case=cid, value=row.get("objective")) from e
    b = parse_decimal(row["budget_usd"], "budget_usd")
    if b < 0 or b != b.to_integral_value():
        raise SchemaViolationError("budget_usd must be a non-negative whole dollar amount", case=cid, value=row["budget_usd"])
    op = row["secondary_operator"]
    if op not in ("<=", ">="):
        raise SchemaViolationError("unsupported secondary_operator", case=cid, value=op)
    lim = parse_decimal(row["secondary_limit_pct"], "secondary_limit_pct")
    if not (0 <= lim <= 100):
        raise SchemaViolationError("secondary_limit_pct outside 0..100", case=cid, value=str(lim))
    as_of = parse_date(row["as_of"], "as_of")
    dd = parse_date(row["decision_deadline"], "decision_deadline") if row["decision_deadline"] else None
    if dd and dd < as_of:
        raise SchemaViolationError("decision_deadline before as_of", case=cid)
    opt = lambda k: (parse_decimal(row[k], k) if row[k] != "" else None)
    for k in ("outcome_value_usd", "incentive_cost_usd"):
        v = opt(k)
        if v is not None and v < 0:
            raise SchemaViolationError(f"{k} negative", case=cid)
    for k in ("case_id", "campaign_id", "question", "success_event", "secondary_metric"):
        if not row[k].strip():
            raise SchemaViolationError(f"{k} empty", case=cid)
    return Request(cid, row["campaign_id"], row["question"], as_of, dd, int(b), obj, row["success_event"],
                   opt("outcome_value_usd"), opt("incentive_cost_usd"), row["secondary_metric"], op, lim)


EXPECTED = {   # db -> table -> {column: sqlite affinity}  (checked against the actual files)
    "case_scopes": ("case_scopes", ["scope_id", "case_id", "country", "region", "audience", "platform", "channel", "device", "os", "language", "age_band", "eligible", "max_spend_usd"]),
    "ads": ("ads", ["ad_id", "campaign_id", "ad_copy", "cta", "media_path", "ad_source", "brand"]),
    "ad_limits": ("ad_limits", ["limit_id", "scope_id", "ad_id", "max_spend_usd", "remaining_capacity", "effective_on", "reported_on", "reason"]),
    "ab_tests": ("ab_tests", ["comparison_id", "arm_id", "delivery_id", "assignment_method", "changed_element", "held_fixed", "reported_on"]),
    "delivery_report": ("delivery_report", ["delivery_id", "scope_id", "delivery_date", "impressions", "clicks", "interactions", "video_starts", "spend_usd", "ad_id"]),
    "outcome_reports": ("outcome_reports", ["report_id", "delivery_id", "event", "stage", "count", "reported_on", "settles_on", "measurement_definition"]),
    "secondary_reports": ("secondary_reports", ["report_id", "delivery_id", "metric", "numerator", "denominator", "window_days", "reported_on", "settles_on"]),
    "video_segment_metrics": ("video_segment_metrics", ["segment_report_id", "delivery_id", "segment_start_ms", "segment_end_ms", "playbacks_at_start", "playbacks_at_end", "cta_clicks", "reported_on"]),
}


def validate_dataset(ds: Dataset) -> tuple[list, dict]:
    """Mechanical validation of all request rows and every data source. Returns (violations, counts)."""
    V: list[Violation] = []
    add = lambda *a: V.append(Violation(*a))
    counts: dict = {}

    # requests ----------------------------------------------------------------------------------
    briefs = {}
    try:
        briefs = ds.briefs()
    except SchemaViolationError as e:
        add("campaign_briefs", "-", "-", "brief_unparseable", str(e))
    seen, all_rows = {}, []
    for fn in REQUEST_FILES:
        rows = ds.read_csv(fn)
        counts[fn] = len(rows)
        for i, r in enumerate(rows):
            all_rows.append((fn, r))
    for fn, r in all_rows:
        cid = r.get("case_id", f"?row")
        if cid in seen:
            add(fn, cid, "case_id", "duplicate", f"also in {seen[cid]}")
        seen[cid] = fn
        try:
            req = build_request(r)
        except SchemaViolationError as e:
            add(fn, cid, "-", "invalid_request", f"{e} {e.details}")
            continue
        if req.campaign_id not in briefs:
            add(fn, cid, "campaign_id", "unknown_campaign", req.campaign_id)
    counts["requests_total"] = len(all_rows)
    case_ids = set(seen)

    # table shapes --------------------------------------------------------------------------------
    for db, (table, cols) in EXPECTED.items():
        have = ds.table_columns(db, table)
        miss = [c for c in cols if c not in have]
        extra = [c for c in have if c not in cols]
        for c in miss:
            add(db, table, c, "missing_column", "")
        for c in extra:
            add(db, table, c, "unexpected_column", "")
        counts[db] = ds.query(db, f"select count(*) n from {table}")[0]["n"]

    def isodate(db, table, pk, col, nullable=False):
        for r in ds.query(db, f"select {pk} k, {col} v from {table}"):
            v = r["v"]
            if v is None and nullable:
                continue
            if not isinstance(v, str) or not ISO.match(v):
                add(db, r["k"], col, "bad_date", repr(v)[:30])

    def nonneg(db, table, pk, col, nullable=False):
        for r in ds.query(db, f"select {pk} k, {col} v, typeof({col}) t from {table}"):
            if r["v"] is None:
                if not nullable:
                    add(db, r["k"], col, "null", "")
            elif r["t"] not in ("integer", "real") or r["v"] < 0:
                add(db, r["k"], col, "bad_number", repr(r["v"])[:30])

    isodate("ad_limits", "ad_limits", "limit_id", "effective_on"); isodate("ad_limits", "ad_limits", "limit_id", "reported_on")
    isodate("ab_tests", "ab_tests", "comparison_id||'/'||arm_id||'/'||delivery_id", "reported_on")
    isodate("delivery_report", "delivery_report", "delivery_id", "delivery_date")
    isodate("outcome_reports", "outcome_reports", "report_id", "reported_on"); isodate("outcome_reports", "outcome_reports", "report_id", "settles_on", True)
    isodate("secondary_reports", "secondary_reports", "report_id", "reported_on"); isodate("secondary_reports", "secondary_reports", "report_id", "settles_on", True)
    isodate("video_segment_metrics", "video_segment_metrics", "segment_report_id", "reported_on")
    nonneg("delivery_report", "delivery_report", "delivery_id", "spend_usd")
    nonneg("outcome_reports", "outcome_reports", "report_id", "count", True)
    nonneg("secondary_reports", "secondary_reports", "report_id", "numerator", True)
    nonneg("secondary_reports", "secondary_reports", "report_id", "denominator", True)
    nonneg("case_scopes", "case_scopes", "scope_id", "max_spend_usd", True)
    nonneg("ad_limits", "ad_limits", "limit_id", "max_spend_usd", True)

    # enumerations / cross-field -------------------------------------------------------------------
    for r in ds.query("case_scopes", "select scope_id, eligible, case_id from case_scopes"):
        # NULL eligibility is valid only for peer scopes (case_id NULL): they are never decision options
        if r["eligible"] not in (0, 1) and not (r["eligible"] is None and r["case_id"] is None):
            add("case_scopes", r["scope_id"], "eligible", "unsupported_value", repr(r["eligible"]))
        if r["case_id"] is not None and r["case_id"] not in case_ids:
            add("case_scopes", r["scope_id"], "case_id", "unknown_case", r["case_id"])
    for r in ds.query("outcome_reports", "select report_id, stage from outcome_reports where stage not in ('funnel','outcome')"):
        add("outcome_reports", r["report_id"], "stage", "unsupported_value", r["stage"])
    for r in ds.query("secondary_reports", "select report_id from secondary_reports where numerator is not null and denominator is null"):
        # numerator NULL with a known denominator is the legitimate 'pending review' form
        add("secondary_reports", r["report_id"], "numerator/denominator", "numerator_without_denominator", "")

    # referential integrity (python-side: DBs are separate files) --------------------------------------
    scopes = {r["scope_id"] for r in ds.query("case_scopes", "select scope_id from case_scopes")}
    ads = {r["ad_id"]: r["media_path"] for r in ds.query("ads", "select ad_id, media_path from ads")}
    deliveries = {r["delivery_id"] for r in ds.query("delivery_report", "select delivery_id from delivery_report")}
    for r in ds.query("delivery_report", "select delivery_id, scope_id, ad_id from delivery_report"):
        if r["scope_id"] not in scopes:
            add("delivery_report", r["delivery_id"], "scope_id", "orphan", r["scope_id"])
        if r["ad_id"] not in ads:
            add("delivery_report", r["delivery_id"], "ad_id", "orphan", r["ad_id"])
    for db, tbl, pk in (("outcome_reports", "outcome_reports", "report_id"), ("secondary_reports", "secondary_reports", "report_id"),
                        ("video_segment_metrics", "video_segment_metrics", "segment_report_id"), ("ab_tests", "ab_tests", "comparison_id||'/'||arm_id")):
        for r in ds.query(db, f"select {pk} k, delivery_id d from {tbl}"):
            if r["d"] not in deliveries:
                add(db, r["k"], "delivery_id", "orphan", r["d"])
    for r in ds.query("ad_limits", "select limit_id, scope_id, ad_id from ad_limits"):
        if r["scope_id"] not in scopes:
            add("ad_limits", r["limit_id"], "scope_id", "orphan", r["scope_id"])
        if r["ad_id"] not in ads:
            add("ad_limits", r["limit_id"], "ad_id", "orphan", r["ad_id"])
    for ad, mp in ads.items():
        for rel in ds.media_paths(mp):
            if not ds.media_file(rel).is_file():
                add("ads", ad, "media_path", "missing_file", rel)
    for r in ds.query("ads", "select ad_id, campaign_id from ads"):
        if r["campaign_id"] not in briefs:
            add("ads", r["ad_id"], "campaign_id", "unknown_campaign", r["campaign_id"])
    return V, counts
