"""REGRESSION COVERAGE against the 37 worked samples. These are NOT independent validation: the decision rules were derived
from these same cases. Their value is detecting accidental drift. Independent correctness lives in test_allocation (separate
reference allocator), test_metrics (hand-built records) and test_metamorphic (properties)."""
import unittest

from tests import labels
from tests.helpers import decide_offline

FOLDS = labels.folds()
SAMPLES = sorted(labels.sample_outputs())


def _compare_metrics(case_id, dec):
    want = labels.sample_metrics(case_id)
    got = {(m.ad_id, m.scope_id): m.to_output() for m in dec.metrics}
    problems = []
    if set(want) != set(got):
        problems.append(f"{case_id}: option set differs missing={sorted(set(want) - set(got))} extra={sorted(set(got) - set(want))}")
    for k in set(want) & set(got):
        w, g = want[k], got[k]
        for field in ("spend_usd", "qualifying_outcomes"):
            if field in w and w[field] != g.get(field):
                problems.append(f"{case_id} {k} {field}: want {w[field]!r} got {g.get(field)!r}")
        for part in ("primary", "secondary"):
            if part in w:
                for f, v in w[part].items():
                    if g.get(part, {}).get(f) != v:
                        problems.append(f"{case_id} {k} {part}.{f}: want {v!r} got {g.get(part, {}).get(f)!r}")
    return problems


class SampleRegression(unittest.TestCase):
    def test_folds_partition_all_37_samples(self):
        flat = [c for f in FOLDS for c in f]
        self.assertEqual(sorted(flat), SAMPLES)
        self.assertEqual(len(flat), 37)

    def test_metric_records_match_every_worked_sample(self):
        problems, n = [], 0
        for cid in SAMPLES:
            dec, _ = decide_offline(cid)
            problems += _compare_metrics(cid, dec)
            n += len(labels.sample_metrics(cid))
        self.assertEqual(problems, [], f"{len(problems)} mismatches over {n} metric records")
        self.assertGreaterEqual(n, 270)

    def test_allocations_match_each_fold(self):
        failures = {}
        for i, fold in enumerate(FOLDS):
            for cid in fold:
                dec, _ = decide_offline(cid)
                want = labels.sample_allocations(cid)
                got = dict(dec.solution.allocations)
                if want != got:
                    failures[cid] = {"want": want, "got": got}
                self.assertEqual(dec.rollout_total + dec.solution.unallocated, dec.request.budget_usd, cid)
        self.assertEqual(failures, {}, f"{len(failures)} of 37 allocations differ")

    def test_unallocated_matches_samples(self):
        out = labels.sample_outputs()
        for cid in SAMPLES:
            dec, _ = decide_offline(cid)
            self.assertEqual(dec.solution.unallocated, int(float(out[cid]["unallocated_budget_usd"])), cid)


if __name__ == "__main__":
    unittest.main()
