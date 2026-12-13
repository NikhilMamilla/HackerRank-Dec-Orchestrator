"""Command line entry points:  python -m agent <validate-data|run|recover|usage|finalize> ..."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .config import load_settings
from .data import Dataset, validate_dataset
from .errors import AgentError, ConfigError
from .llm import LLMClient, NvidiaProvider
from .assemble import write_csv
from .config import REPO_ROOT
from .pipeline import FINISHED, Runner
from .runtime import atomic_write
from .runtime import BudgetTracker, ContentCache, RunStore


def _runner(args, settings) -> Runner:
    ds = Dataset(settings.dataset_dir)
    store = RunStore(settings.runtime_dir, args.run_id, args.purpose)
    llm = None
    if not args.offline:
        b = settings.budgets
        from .config import load_dotenv
        from .llm import OpenAICompatProvider, RoutingProvider
        env = {**load_dotenv(), **__import__("os").environ}
        extra = {n: OpenAICompatProvider(n, env[f"{n.upper()}_BASE_URL"], env[f"{n.upper()}_API_KEY"]) for n in ("groq", "openrouter")
                 if len(env.get(f"{n.upper()}_API_KEY", "")) > 8 and env.get(f"{n.upper()}_BASE_URL")}
        llm = LLMClient(RoutingProvider(NvidiaProvider(settings.base_url), extra), settings, ContentCache(settings.runtime_dir / "cache" / "llm"), store.ledger,
                        BudgetTracker(b.max_calls, b.max_tokens, b.max_seconds, b.max_calls_per_case))
    return Runner(ds, settings, store, llm)


def _parse_stop_by(v):
    import datetime as dt
    if not v:
        return None
    try:
        t = dt.datetime.fromisoformat(v)
    except ValueError:
        raise ConfigError("--stop-by must be an ISO time such as 2026-12-13T09:30:00 (UTC) or with an offset", value=v)
    return t.replace(tzinfo=dt.timezone.utc) if t.tzinfo is None else t.astimezone(dt.timezone.utc)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="agent", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate-data", help="mechanically validate all request rows and data sources")
    for name in ("run", "recover"):
        p = sub.add_parser(name)
        p.add_argument("--run-id", required=True)
        p.add_argument("--cases", nargs="+", required=True, help="case ids, 'all-dev-samples', 'all-scored' (pilot/scored, heaviest first) or plan:<recovery_plan.json> from the evaluator")
        p.add_argument("--purpose", choices=["dev", "pilot", "scored"], default="dev", help="dev: samples allowed; pilot: small scored-pool trial, never official; scored: disabled")
        p.add_argument("--allow-unfinished", action="store_true", help="also write rows of degraded/retryable/failed cases (marked UNFINISHED in the summary)")
        p.add_argument("--offline", action="store_true", help="no model calls (every case will be 'degraded')")
        p.add_argument("--stop-by", default=None, help="ISO UTC time (e.g. 2026-12-13T09:30:00): cases not started by then stay retryable, preserving time for evaluation, recovery and packaging")
    u = sub.add_parser("usage"); u.add_argument("--run-id", required=True); u.add_argument("--purpose", default="dev")
    fz = sub.add_parser("finalize", help="validate a finished run's checkpoints and write its CSV atomically (the official file needs --write-official)")
    fz.add_argument("--run-id", required=True); fz.add_argument("--purpose", choices=["dev", "pilot", "scored"], default="scored")
    fz.add_argument("--out", default=None, help="target CSV (default: the run's outputs/FINAL_rows.csv)")
    fz.add_argument("--cases", nargs="+", default=["all-scored"])
    fz.add_argument("--write-official", action="store_true", help="explicitly allow writing the official root-level submission file (scored runs only, when authorised)")
    args = ap.parse_args(argv)
    try:
        settings = load_settings()
        if args.cmd == "validate-data":
            V, counts = validate_dataset(Dataset(settings.dataset_dir))
            print(json.dumps({"counts": counts, "violations": len(V)}))
            for v in V[:50]:
                print(v)
            return 1 if V else 0
        if args.cmd == "finalize":
            from .finalize import FinalizationRefused, finalize
            from .pipeline import config_hash
            store = RunStore(settings.runtime_dir, args.run_id, args.purpose)
            ids = [r["case_id"] for r in Dataset(settings.dataset_dir).request_rows(include_samples=False)] if args.cases == ["all-scored"] else args.cases
            out = Path(args.out) if args.out else store.root / "outputs" / "FINAL_rows.csv"
            try:
                print(json.dumps(finalize(store, settings, ids, config_hash(settings), out, REPO_ROOT, args.write_official)))
                return 0
            except FinalizationRefused as e:
                print(json.dumps({"refused": True, "problems": e.problems[:50], "n_problems": len(e.problems)}), file=sys.stderr)
                return 4
        if args.cmd == "usage":
            store = RunStore(settings.runtime_dir, args.run_id, args.purpose)
            print(json.dumps(store.ledger.summary(), indent=1))
            return 0
        if args.purpose == "scored" and not settings.allow_scored_run:
            raise ConfigError("scored runs are disabled until provider usage terms are verified")
        runner = _runner(args, settings)
        ids = args.cases
        if len(ids) == 1 and ids[0].startswith("plan:"):             # evaluator-driven targeted recovery: cases named by its recovery_plan.json
            ids = sorted(json.loads(Path(ids[0][5:]).read_text(encoding="utf-8")))
            runner.force = set(ids)                                   # evaluator-flagged cases re-run even when their checkpoint says completed
        if ids == ["all-scored"]:
            from .schedule import order_cases
            if args.purpose == "dev":
                raise ConfigError("all-scored is for pilot/scored runs; dev runs name their cases")
            ids = order_cases(runner.ds, runner.ds.request_rows(include_samples=False))
        if args.purpose in ("pilot", "scored"):
            from .schedule import assert_scored_selection
            assert_scored_selection(runner.ds, ids, full=False)     # resumes may name a subset; "all-scored" is exactly the official set by construction
        if ids == ["all-dev-samples"]:
            if args.purpose != "dev":
                raise ConfigError("sample cases may only be run in dev mode")
            ids = [r["case_id"] for r in runner.ds.read_csv("sample_marketing_requests.csv")]
        if args.purpose == "pilot" and len(ids) > settings.pilot_max_cases:
            raise ConfigError("pilot runs are limited in size", requested=len(ids), limit=settings.pilot_max_cases)
        t0 = time.time()
        runner.stop_by = _parse_stop_by(args.stop_by)
        res = runner.run(ids, recover=args.cmd == "recover")
        out = runner.store.root / "outputs" / "DEV_ONLY_intermediate_decisions.jsonl"
        out.write_text("\n".join(json.dumps({"case_id": r.case_id, "status": r.status, "degraded": r.degraded, "decision": r.decision}, default=str) for r in res), encoding="utf-8")
        counts = {}
        for r in res:
            counts[r.status] = counts.get(r.status, 0) + 1
        unfinished = [r.case_id for r in res if r.status not in FINISHED]
        rows = [r.row for r in res if r.row and (r.status in FINISHED or args.allow_unfinished)]
        write_csv(rows, runner.store.root / "outputs" / f"DEV_{args.purpose}_rows.csv", REPO_ROOT)
        stages = runner.store.root / "outputs" / "stages"
        stages.mkdir(exist_ok=True)
        for r in res:
            if r.stages:
                atomic_write(stages / f"{r.case_id}.json", json.dumps({"case_id": r.case_id, "status": r.status, "stages": r.stages, "validation": r.validation, "failures": r.failures}, ensure_ascii=False, default=str))
        print(json.dumps({"run_id": args.run_id, "purpose": args.purpose, "cases": len(res), "status": counts, "unfinished": unfinished, "rows_written": len(rows),
                          "seconds": round(time.time() - t0, 1), "output": "DEV_ONLY rows (never the official file)"}))
        return 0 if not unfinished else 3
    except AgentError as e:
        print(json.dumps(e.to_dict()), file=sys.stderr)
        return 2
