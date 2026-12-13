"""Independent synthetic dataset builder (real table DDL, hand-written rows). Used to construct expected records
by hand so retrieval/metric tests do not depend on the production code's own view of the data."""
import csv
import shutil
import sqlite3
import tempfile
from pathlib import Path

REAL = Path(__file__).resolve().parents[2] / "dataset"
TABLES = {"case_scopes": "case_scopes", "ads": "ads", "ad_limits": "ad_limits", "ab_tests": "ab_tests", "delivery_report": "delivery_report",
          "outcome_reports": "outcome_reports", "secondary_reports": "secondary_reports", "video_segment_metrics": "video_segment_metrics"}
REQ_COLS = ["case_id", "campaign_id", "question", "as_of", "decision_deadline", "budget_usd", "objective", "success_event", "outcome_value_usd",
            "incentive_cost_usd", "secondary_metric", "secondary_operator", "secondary_limit_pct"]
BRIEF = "# Test · brief\n\n- **Campaign ID** `campaign_01`\n\n- **Total budget** USD 500.\n- **Testing allowance** Up to USD 100 of the total.\n"


class Synth:
    def __init__(self, **req):
        self.dir = Path(tempfile.mkdtemp(prefix="synth_ds_"))
        (self.dir / "campaign_briefs").mkdir()
        (self.dir / "campaign_briefs" / "test.md").write_text(BRIEF, encoding="utf-8")
        (self.dir / "media").mkdir()
        for db, table in TABLES.items():
            src = sqlite3.connect(f"file:{(REAL / (db + '.sqlite')).as_posix()}?mode=ro", uri=True)
            ddl = [r[0] for r in src.execute("select sql from sqlite_master where sql is not null and name not like 'sqlite_%'")]
            dst = sqlite3.connect(self.dir / f"{db}.sqlite")
            for s in ddl:
                dst.execute(s)
            dst.commit(); dst.close(); src.close()
        self.req = {"case_id": "case_t1", "campaign_id": "campaign_01", "question": "Fund the best ad.", "as_of": "2026-06-10", "decision_deadline": "2026-06-12",
                    "budget_usd": "100", "objective": "cost_per_outcome", "success_event": "order", "outcome_value_usd": "", "incentive_cost_usd": "",
                    "secondary_metric": "return_rate", "secondary_operator": "<=", "secondary_limit_pct": "10", **req}
        self._n = 0

    def _db(self, name):
        return sqlite3.connect(self.dir / f"{name}.sqlite")

    def insert(self, db: str, table: str, **row):
        c = self._db(db)
        cols = list(row)
        c.execute(f"insert into {table} ({','.join(cols)}) values ({','.join('?' * len(cols))})", [row[k] for k in cols])
        c.commit(); c.close()

    def scope(self, sid="s1", case_id="case_t1", eligible=1, cap=100.0, region="R"):
        self.insert("case_scopes", "case_scopes", scope_id=sid, case_id=case_id, country="US", region=region, audience="a", platform="p", channel="c",
                    device=None, os=None, language="en", age_band=None, eligible=eligible, max_spend_usd=cap)

    def ad(self, ad_id="ad_1", source="campaign", media="", brand="B"):
        self.insert("ads", "ads", ad_id=ad_id, campaign_id="campaign_01", ad_copy="copy", cta="Go", media_path=media, ad_source=source, brand=brand)

    def delivery(self, did="d1", sid="s1", ad="ad_1", date="2026-06-01", spend=50.0):
        self.insert("delivery_report", "delivery_report", delivery_id=did, scope_id=sid, delivery_date=date, impressions=1000, clicks=50,
                    interactions=None, video_starts=None, spend_usd=spend, ad_id=ad)

    def outcome(self, did="d1", count=10, on="2026-06-05", rid=None, event="order", stage="outcome", settles=None, definition=None):
        self._n += 1
        self.insert("outcome_reports", "outcome_reports", report_id=rid or f"outcome-report_{self._n}", delivery_id=did, event=event, stage=stage,
                    count=count, reported_on=on, settles_on=settles, measurement_definition=definition)

    def secondary(self, did="d1", num=1, den=20, on="2026-06-05", rid=None, metric="return_rate", window=7, settles=None):
        self._n += 1
        self.insert("secondary_reports", "secondary_reports", report_id=rid or f"secondary-report_{self._n}", delivery_id=did, metric=metric,
                    numerator=num, denominator=den, window_days=window, reported_on=on, settles_on=settles)

    def limit(self, sid="s1", ad="ad_1", usd=40.0, effective="2026-06-01", reported=None, reason="cap", lid=None):
        self._n += 1
        self.insert("ad_limits", "ad_limits", limit_id=lid or f"ad-limit_{self._n}", scope_id=sid, ad_id=ad, max_spend_usd=usd, remaining_capacity=None,
                    effective_on=effective, reported_on=reported or effective, reason=reason)

    def write_requests(self):
        for name in ("marketing_requests.csv", "sample_marketing_requests.csv"):
            with open(self.dir / name, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=REQ_COLS)
                w.writeheader()
                if name == "marketing_requests.csv":
                    w.writerow(self.req)

    def dataset(self):
        from agent.data import Dataset
        self.write_requests()
        return Dataset(self.dir)

    def request(self):
        from agent.data import build_request
        return build_request(self.req)

    def cleanup(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def simple_option(self, ad="ad_1", sid="s1", did="d1", spend=50.0, outcomes=10, num=1, den=20, cap=100.0, limit=None):
        """one eligible scope + ad + delivery + confirmed outcome + confirmed secondary (+ optional ad limit)."""
        self.scope(sid, cap=cap)
        try:
            self.ad(ad)
        except sqlite3.IntegrityError:
            pass
        self.delivery(did, sid, ad, spend=spend)
        self.outcome(did, outcomes)
        self.secondary(did, num, den)
        if limit is not None:
            self.limit(sid, ad, limit)
