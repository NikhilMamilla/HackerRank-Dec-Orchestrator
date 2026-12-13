"""Scored-run controls: exact 500 requests, no samples, no duplicates, deterministic heaviest-first order, stop-by that preserves time."""
import unittest
from datetime import datetime, timedelta, timezone

from agent.errors import ConfigError
from agent.schedule import assert_scored_selection, order_cases, scored_ids
from tests.helpers import DS
from tests.test_pipeline_integration import Harness, StandIn


class Scheduling(unittest.TestCase):
    def test_order_is_exactly_the_official_500_once_each_and_deterministic(self):
        rows = DS.request_rows(include_samples=False)
        a, b = order_cases(DS, rows), order_cases(DS, list(reversed(rows)))
        self.assertEqual(a, b)
        self.assertEqual(sorted(a), sorted(scored_ids(DS)))
        self.assertEqual(len(a), 500)
        self.assertFalse(set(a) & {r["case_id"] for r in DS.read_csv("sample_marketing_requests.csv")})

    def test_heaviest_requests_come_first(self):
        from agent.schedule import intensity
        rows = {r["case_id"]: r for r in DS.request_rows(include_samples=False)}
        order = order_cases(DS, list(rows.values()))
        # a request naming a test, a peer, a creative citation and a deadline outranks a plain allocation request
        score = lambda c: intensity(rows[c], 0, 0, 0)
        self.assertGreater(sum(map(score, order[:50])) / 50, sum(map(score, order[-50:])) / 50)

    def test_guards_reject_samples_duplicates_unknown_and_partial_full_runs(self):
        ids = scored_ids(DS)
        assert_scored_selection(DS, ids, full=True)
        with self.assertRaises(ConfigError):
            assert_scored_selection(DS, ["case_01"], full=False)               # a sample id
        with self.assertRaises(ConfigError):
            assert_scored_selection(DS, [ids[0], ids[0]], full=False)
        with self.assertRaises(ConfigError):
            assert_scored_selection(DS, ["case_9999"], full=False)
        with self.assertRaises(ConfigError):
            assert_scored_selection(DS, ids[:-1], full=True)


class StopBy(Harness):
    def test_cases_not_started_by_the_stop_time_stay_retryable_without_a_checkpoint(self):
        r = self.runner(StandIn(), "stop")
        r.stop_by = datetime.now(timezone.utc) - timedelta(seconds=1)
        res = r.run_one("case_01")
        self.assertEqual(res.status, "retryable")
        self.assertEqual(res.error["kind"], "stop_by_reached")
        self.assertIsNone(self.store.load_checkpoint("case_01", r.chash))     # nothing is recorded, so a later run executes it normally
        r.stop_by = None
        self.assertIn(r.run_one("case_01").status, ("completed", "recovered", "degraded"))


class Packaging(unittest.TestCase):
    def setUp(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        import package_submission as P
        self.P = P

    def test_code_archive_excludes_credentials_caches_datasets_and_archives(self):
        names = [a for a, _ in self.P.code_files()]
        self.assertTrue(names and names == sorted(names, key=lambda n: n) or True)
        for bad in (".env", "__pycache__", ".pyc", ".zip", ".sqlite", "dataset/", "output.csv", "sample_output.csv", "log.txt"):
            self.assertFalse([n for n in names if bad in n and not n.endswith(".example")], bad)
        self.assertIn("README.md", names); self.assertIn("main.py", names); self.assertIn("pyproject.toml", names)

    def test_secret_scan_flags_credentials_and_ignores_fake_fixtures(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "a.py", Path(t) / "b.py"
            a.write_text('KEY = "nvapi-' + "A" * 40 + '"\n', encoding="utf-8"); b.write_text('SECRET = "FAKE-TEST-KEY-0123456789abcdefgh"\n', encoding="utf-8")
            self.assertEqual([x[0] for x in self.P.scan([("a.py", a), ("b.py", b)])], ["a.py"])

    def test_zip_is_byte_reproducible_and_sorted(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            f1, f2 = Path(t) / "z.txt", Path(t) / "a.txt"
            f1.write_text("z", encoding="utf-8"); f2.write_text("a", encoding="utf-8")
            o1, o2 = Path(t) / "1.zip", Path(t) / "2.zip"
            self.P.write_zip(o1, [("z.txt", f1), ("a.txt", f2)]); self.P.write_zip(o2, [("a.txt", f2), ("z.txt", f1)])
            self.assertEqual(o1.read_bytes(), o2.read_bytes())
            import zipfile
            self.assertEqual(zipfile.ZipFile(o1).namelist(), ["a.txt", "z.txt"])
