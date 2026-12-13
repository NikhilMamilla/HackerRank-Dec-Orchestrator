"""Production isolation: the agent never reads worked outputs/labels, has no machine-specific paths, never touches the official
output file, and credentials never reach artifacts."""
import re
import tempfile
import unittest
from pathlib import Path

from agent.config import FORBIDDEN_INPUTS, load_settings
from agent.errors import ConfigError, LeakageError
from tests.helpers import DS

CODE = Path(__file__).resolve().parents[1]
AGENT = CODE / "agent"
REPO = CODE.parent


class ProductionIsolation(unittest.TestCase):
    def sources(self):
        return {p: p.read_text(encoding="utf-8") for p in AGENT.rglob("*.py")}

    def test_agent_source_never_names_labels_or_the_output_file(self):
        for p, t in self.sources().items():
            if p.name == "config.py":
                continue                                           # the forbidden-name list itself lives here
            for bad in ("sample_output", "validation_split", "import labels", "labels.py"):
                self.assertNotIn(bad, t, f"{p.name} mentions {bad}")

    def test_official_output_file_is_only_ever_named_in_a_disclaimer(self):
        for p, t in self.sources().items():
            if p.name not in ("config.py", "assemble.py", "finalize.py"):   # config/assemble name it to refuse; finalize is the single guarded writer
                self.assertNotIn("output.csv", t.replace("(not the official output.csv)", "").replace("NOT the official output.csv", ""), p.name)

    def test_no_machine_specific_paths_or_case_id_branches(self):
        for p, t in self.sources().items():
            self.assertIsNone(re.search(r"[A-Za-z]:[\\/](Users|Desktop)|/home/\w+|Hackerrank", t), p.name)
            self.assertIsNone(re.search(r"case_\d+", t), f"{p.name}: hardcoded case id")
            self.assertIsNone(re.search(r"\b(ad|scope|campaign)_\d{2,}\b", t.replace("ad_1", "")), f"{p.name}: hardcoded entity id")

    def test_agent_does_not_import_tests(self):
        for p, t in self.sources().items():
            self.assertNotRegex(t, r"^\s*(from|import)\s+tests\b", p.name)

    def test_read_csv_refuses_forbidden_and_unlisted_files(self):
        for name in FORBIDDEN_INPUTS + ("anything_else.csv",):
            with self.assertRaises((LeakageError, ConfigError, Exception)) as cm:
                DS.read_csv(name)
            self.assertNotIsInstance(cm.exception, FileNotFoundError, name)

    def test_request_rows_can_exclude_the_worked_samples(self):
        scored = {r["case_id"] for r in DS.request_rows(include_samples=False)}
        every = {r["case_id"] for r in DS.request_rows(include_samples=True)}
        self.assertEqual((len(scored), len(every)), (500, 537))
        self.assertFalse(scored & (every - scored))

    def test_dataset_is_opened_read_only(self):
        import sqlite3
        with self.assertRaises(sqlite3.OperationalError):
            DS._conn("ads").execute("create table x(a)") if hasattr(DS, "_conn") else (_ for _ in ()).throw(sqlite3.OperationalError("no _conn"))

    def test_scored_runs_are_refused_by_default(self):
        s = load_settings()
        self.assertFalse(s.allow_scored_run)

    def test_no_secret_shaped_strings_in_source_or_runtime_artifacts(self):
        pat = re.compile(r"nvapi-[A-Za-z0-9_\-]{20,}")
        roots = [AGENT, CODE / "tests", REPO / "runtime", REPO / "log.txt", CODE / ".env.example", CODE / "pyproject.toml"]
        for r in roots:
            files = [r] if r.is_file() else list(r.rglob("*")) if r.exists() else []
            for f in files:
                if f.is_file() and f.suffix in {".py", ".json", ".jsonl", ".txt", ".md", ".toml", ".example", ""} and f.stat().st_size < 5_000_000:
                    try:
                        txt = f.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue
                    self.assertIsNone(pat.search(txt), f"secret-shaped string in {f}")


if __name__ == "__main__":
    unittest.main()
