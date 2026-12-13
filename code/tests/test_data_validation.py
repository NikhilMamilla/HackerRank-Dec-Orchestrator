import csv
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from tests.helpers import DS
from tests.synth import Synth
from agent.data import Dataset, build_request, validate_dataset
from agent.errors import SchemaViolationError


class RealDataValidation(unittest.TestCase):
    def test_all_537_requests_and_all_sources_are_schema_valid(self):
        V, counts = validate_dataset(DS)
        self.assertEqual(counts["requests_total"], 537)
        self.assertEqual([str(v) for v in V], [])

    def test_request_sets_do_not_overlap(self):
        a = {r["case_id"] for r in DS.read_csv("marketing_requests.csv")}
        b = {r["case_id"] for r in DS.read_csv("sample_marketing_requests.csv")}
        self.assertEqual((len(a), len(b), len(a & b)), (500, 37, 0))


class MalformedInputsAreReportedNotCoerced(unittest.TestCase):
    def setUp(self):
        self.s = Synth()
        self.s.simple_option()

    def tearDown(self):
        self.s.cleanup()

    def codes(self):
        V, _ = validate_dataset(self.s.dataset())
        return {(v.source, v.code, v.field) for v in V}

    def test_clean_synthetic_dataset_has_no_violations(self):
        self.assertEqual(self.codes(), set())

    def test_bad_request_values_raise(self):
        base = dict(self.s.req)
        for patch, frag in [({"objective": "profit"}, "objective"), ({"secondary_operator": "<"}, "operator"), ({"budget_usd": "12.5"}, "budget"),
                            ({"budget_usd": "abc"}, "budget"), ({"as_of": "2026/06/10"}, "as_of"), ({"decision_deadline": "2026-06-01"}, "deadline"),
                            ({"secondary_limit_pct": "140"}, "secondary_limit"), ({"outcome_value_usd": "-3"}, "negative"), ({"question": "  "}, "question")]:
            with self.assertRaises(SchemaViolationError, msg=str(patch)):
                build_request({**base, **patch})

    def test_unknown_campaign_duplicate_case_and_missing_column(self):
        self.s.req["campaign_id"] = "campaign_99"
        self.assertIn(("marketing_requests.csv", "unknown_campaign", "campaign_id"), self.codes())
        self.s.req["campaign_id"] = "campaign_01"
        ds = self.s.dataset()
        with open(self.s.dir / "sample_marketing_requests.csv", "a", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, fieldnames=list(self.s.req)).writerow(self.s.req)
        V, _ = validate_dataset(Dataset(self.s.dir))
        self.assertTrue(any(v.code == "duplicate" for v in V))
        text = (self.s.dir / "marketing_requests.csv").read_text(encoding="utf-8").replace("budget_usd", "budget")
        (self.s.dir / "marketing_requests.csv").write_text(text, encoding="utf-8")
        with self.assertRaises(SchemaViolationError):
            Dataset(self.s.dir).read_csv("marketing_requests.csv")

    def test_database_level_violations(self):
        c = sqlite3.connect(self.s.dir / "delivery_report.sqlite"); c.execute("pragma ignore_check_constraints=on")
        c.execute("insert into delivery_report values ('d_orphan','scope_missing','2026-06-01',1,1,null,null,5.0,'ad_missing')")
        c.execute("insert into delivery_report values ('d_baddate','s1','06/01/2026',1,1,null,null,5.0,'ad_1')")
        c.commit(); c.close()
        c = sqlite3.connect(self.s.dir / "outcome_reports.sqlite")
        c.execute("insert into outcome_reports values ('o_orph','nope','order','outcome',3,'2026-06-01',null,null)")
        c.commit(); c.close()
        c = sqlite3.connect(self.s.dir / "case_scopes.sqlite"); c.execute("pragma ignore_check_constraints=on")
        c.execute("insert into case_scopes (scope_id,case_id,country,audience,platform,channel,eligible) values ('s_bad','case_t1','US','a','p','c',NULL)")
        c.commit(); c.close()
        c = sqlite3.connect(self.s.dir / "ads.sqlite")
        c.execute("insert into ads values ('ad_img','campaign_01','x','y','media/missing.jpg','campaign','B')")
        c.commit(); c.close()
        codes = self.codes()
        for want in [("delivery_report", "orphan", "scope_id"), ("delivery_report", "orphan", "ad_id"), ("delivery_report", "bad_date", "delivery_date"),
                     ("outcome_reports", "orphan", "delivery_id"), ("case_scopes", "unsupported_value", "eligible"), ("ads", "missing_file", "media_path")]:
            self.assertIn(want, codes)

    def test_forbidden_inputs_are_not_addressable(self):
        for name in ("sample_output.csv", "output.csv", "../sample_output.csv"):
            with self.assertRaises(Exception):
                DS.read_csv(name)


if __name__ == "__main__":
    unittest.main()
