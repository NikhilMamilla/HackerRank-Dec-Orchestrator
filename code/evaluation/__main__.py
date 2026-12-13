"""Independent evaluator CLI (run from code/):

  python -m evaluation evaluate --rows <8-column csv> [--run-dir <runtime/runs/<purpose>/<run_id>>] [--cases scored|samples|<ids...>]
                                [--judge off|live] [--out evaluation] [--label <text>]
  python -m evaluation usage-report --run-dir <dir> [--run-dir <dir> ...] --requests N [--price model=in_per_1M,out_per_1M] [--out evaluation/usage_report.md]
  python -m evaluation mutations [--out ../dev_notes/eval]

The evaluator reads files and the raw dataset only. `--judge live` sends the request, the evaluator's own evidence packet and the candidate row
to the evaluator model through the ledgered client; it is off by default (provider use must be authorised first)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .evaluate import evaluate_file
from .report import write
from .sources import REPO, Sources


def _judge(args):
    if args.judge != "live":
        return None
    sys.path.insert(0, str(REPO / "code"))
    from agent.config import load_settings          # transport and ledger only (neutral utilities); no decision logic is imported
    from agent.llm import LLMClient, NvidiaProvider
    from agent.runtime import BudgetTracker, ContentCache, RunStore
    from .judge import Judge
    s = load_settings()
    src = Sources()
    if not s.allow_scored_run and (args.cases == ["scored"] or any(c in src.requests and src.requests[c].scored for c in args.cases)):
        raise SystemExit("live judging of scored cases is blocked until provider use is authorised (allow_scored_run)")
    store = RunStore(s.runtime_dir, "eval_" + (args.label or "run").replace(" ", "_"), "dev")
    llm = LLMClient(NvidiaProvider(s.base_url), s, ContentCache(s.runtime_dir / "cache" / "eval"), store.ledger, BudgetTracker(1500, 6_000_000, 7200, 60))
    return Judge(llm, s.roles.fallback, s.roles.evidence)       # confirmation by a different model than the judge


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="evaluation")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("evaluate")
    e.add_argument("--rows", required=True)
    e.add_argument("--run-dir")
    e.add_argument("--cases", nargs="+", default=["scored"])
    e.add_argument("--judge", choices=["off", "live"], default="off")
    e.add_argument("--out", default="evaluation")
    e.add_argument("--label", default="")
    u = sub.add_parser("usage-report")
    u.add_argument("--run-dir", action="append", required=True)
    u.add_argument("--requests", type=int, required=True)
    u.add_argument("--price", action="append", default=[])
    u.add_argument("--out", default="evaluation/usage_report.md")
    u.add_argument("--title", default="scored run")
    k = sub.add_parser("calibrate-judge")
    k.add_argument("--judge", choices=["live"], required=True)
    k.add_argument("--out", default=str(REPO / "dev_notes" / "eval"))
    k.add_argument("--label", default="calib")
    k.add_argument("--cases", nargs="*", default=["samples"])
    m = sub.add_parser("mutations")
    m.add_argument("--out", default=str(REPO / "dev_notes" / "eval"))
    a = ap.parse_args(argv)
    src = Sources()
    if a.cmd == "evaluate":
        ids = src.scored_ids if a.cases == ["scored"] else [c for c, r in src.requests.items() if not r.scored] if a.cases == ["samples"] else a.cases
        res = evaluate_file(src, Path(a.rows), ids, Path(a.run_dir) if a.run_dir else None, _judge(a))
        summ = write(src, res["cases"], Path(a.out), a.label or Path(a.rows).name,
                     {"rows": Path(a.rows).name, "run_dir": Path(a.run_dir).name if a.run_dir else None, "cases": len(ids), "judge": a.judge}, res["file_findings"])
        print(json.dumps({k: summ[k] for k in ("cases", "verdicts", "verified_by_severity", "uncertain", "alloc_quality")}))
        return 0
    if a.cmd == "usage-report":
        from .usage import load, render
        prices = {}
        for p in a.price:
            model, v = p.split("=", 1)
            i, o = v.split(",")
            prices[model] = (float(i), float(o))
        runs = [(Path(d).name, Path(d).parent.name, load(Path(d) / "usage.jsonl")) for d in a.run_dir]
        note = ("Generated from the usage ledgers of the listed runs only. " +
                ("These are DEVELOPMENT runs, not the scored run that produced a submitted output.csv." if all(Path(d).parent.name != "scored" for d in a.run_dir) else ""))
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(render(a.title, runs, a.requests, prices, note), encoding="utf-8", newline="\n")
        print(a.out)
        return 0
    if a.cmd == "calibrate-judge":
        from .calibrate import run as calib
        j = _judge(a)
        print(json.dumps(calib(src, j, Path(a.out)), indent=1))
        return 0
    if a.cmd == "mutations":
        from .validate import run
        s = run(src, Path(a.out))
        print(json.dumps({k: s[k] for k in ("baselines_used", "totals", "mutation_classes_applied")}, indent=1))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
