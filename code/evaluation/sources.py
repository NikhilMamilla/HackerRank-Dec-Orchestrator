"""Read-only access to the official dataset, written for the evaluator only.

Independence: nothing here imports `agent.*`. Queries are plain SQL against the supplied SQLite files and CSV reads of the request files.
Every connection is opened read-only (`mode=ro`) so the evaluator can never change the evidence it judges."""
from __future__ import annotations

import csv
import re
import sqlite3
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parents[2]
DATASET = REPO / "dataset"
DBS = ("ads", "case_scopes", "ad_limits", "delivery_report", "outcome_reports", "secondary_reports", "ab_tests", "video_segment_metrics")
ID_NUM = re.compile(r"_(\d+)$")


def id_num(x: str) -> int:
    m = ID_NUM.search(x or "")
    return int(m.group(1)) if m else -1


def money(x) -> Optional[Fraction]:
    """Exact value of a REAL/str money field (via its decimal text, never binary float arithmetic)."""
    if x is None or x == "":
        return None
    return Fraction(str(x))


@dataclass(frozen=True)
class Request:
    case_id: str
    campaign_id: str
    question: str
    as_of: str
    decision_deadline: str
    budget: int
    objective: str
    success_event: str
    outcome_value: Optional[Fraction]
    incentive_cost: Optional[Fraction]
    secondary_metric: str
    secondary_operator: str
    secondary_limit: Fraction
    scored: bool


class Sources:
    def __init__(self, dataset: Path = DATASET):
        self.dir = Path(dataset)
        self._con = {n: sqlite3.connect(f"file:{(self.dir / (n + '.sqlite')).as_posix()}?mode=ro", uri=True, check_same_thread=False) for n in DBS}
        for c in self._con.values():
            c.row_factory = sqlite3.Row
        self.requests: dict = {}
        for fname, scored in (("marketing_requests.csv", True), ("sample_marketing_requests.csv", False)):
            with open(self.dir / fname, encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    self.requests[r["case_id"]] = Request(
                        r["case_id"], r["campaign_id"], r["question"], r["as_of"], r["decision_deadline"], int(Fraction(r["budget_usd"])),
                        r["objective"], r["success_event"], money(r["outcome_value_usd"]), money(r["incentive_cost_usd"]),
                        r["secondary_metric"], r["secondary_operator"], Fraction(r["secondary_limit_pct"]), scored)
        self.scored_ids = [c for c, r in self.requests.items() if r.scored]

    def close(self):
        for c in self._con.values():
            c.close()

    def q(self, db: str, sql: str, args: tuple = ()) -> list:
        return [dict(r) for r in self._con[db].execute(sql, args)]

    def brief(self, campaign_id: str) -> Optional[str]:
        for p in sorted((self.dir / "campaign_briefs").glob("*.md")):
            t = p.read_text(encoding="utf-8")
            if f"`{campaign_id}`" in t:
                return t
        return None

    def id_exists(self, sid: str) -> Optional[dict]:
        """Resolve any dataset identifier to (table, row). None if the id does not exist anywhere."""
        table = {"ad": ("ads", "ad_id"), "scope": ("case_scopes", "scope_id"), "delivery": ("delivery_report", "delivery_id"),
                 "outcome-report": ("outcome_reports", "report_id"), "secondary-report": ("secondary_reports", "report_id"),
                 "ad-limit": ("ad_limits", "limit_id"), "video-segment": ("video_segment_metrics", "segment_report_id")}
        pre = sid.rsplit("_", 1)[0] if "_" in sid else ""
        if pre == "case":
            return {"table": "requests", "row": {"case_id": sid}} if sid in self.requests else None
        if pre == "ab-test":
            rows = self.q("ab_tests", "select * from ab_tests where comparison_id=?", (sid,))
            return {"table": "ab_tests", "row": rows[0], "rows": rows} if rows else None
        if pre == "campaign":
            return {"table": "campaign", "row": {"campaign_id": sid}} if any(r.campaign_id == sid for r in self.requests.values()) else None
        if pre not in table:
            return None
        db, col = table[pre]
        rows = self.q(db, f"select * from {db} where {col}=?", (sid,))
        return {"table": db, "row": rows[0]} if rows else None
