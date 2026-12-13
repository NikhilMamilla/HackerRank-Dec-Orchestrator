"""usage_report.md from the actual execution ledgers (runtime/runs/<purpose>/<run_id>/usage.jsonl).

Rules: tokens are summed only where the provider reported them; a call without reported usage is counted as UNKNOWN, never zero. A cache hit
is not a model call; its originating call is located by cache key in the supplied ledgers and its tokens are shown separately as "replayed".
Cost is computed only from prices passed explicitly (--price model=input_per_1M,output_per_1M); without a verified price the cost is reported
as not established, never as zero."""
from __future__ import annotations

import collections
import json
from pathlib import Path
from typing import Optional


def load(path: Path) -> list:
    p = Path(path)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []


def summarize(entries: list, origin_index: Optional[dict] = None) -> dict:
    by: dict = collections.defaultdict(lambda: {"calls": 0, "ok": 0, "failed": 0, "retries": 0, "cache_hits": 0, "prompt_tokens": 0, "completion_tokens": 0,
                                                "calls_without_usage": 0, "reconciled": 0, "replayed_prompt_tokens": 0, "replayed_completion_tokens": 0,
                                                "hits_without_origin": 0, "latency_s": [], "rejected_outputs": 0})
    for e in entries:
        k = e.get("kind")
        if k not in ("real_call", "cache_hit"):
            continue
        m = by[(e.get("model") or "?", "evaluator" if e.get("stage") == "eval_judge" else "agent")]
        if k == "cache_hit":
            m["cache_hits"] += 1
            o = (origin_index or {}).get(e.get("cache_key"))
            if o and o.get("usage_reported"):
                m["replayed_prompt_tokens"] += o.get("prompt_tokens") or 0
                m["replayed_completion_tokens"] += o.get("completion_tokens") or 0
            else:
                m["hits_without_origin"] += 1
            continue
        m["calls"] += 1
        m["reconciled"] += bool(e.get("reconciled"))
        m["retries"] += bool(e.get("is_retry"))
        m["ok" if e.get("ok") else "failed"] += 1
        if e.get("usage_reported"):
            m["prompt_tokens"] += e.get("prompt_tokens") or 0
            m["completion_tokens"] += e.get("completion_tokens") or 0
        else:
            m["calls_without_usage"] += 1
        if e.get("latency_s") is not None:
            m["latency_s"].append(e["latency_s"])
    return by


def origin_index(all_entries: list) -> dict:
    idx = {}
    for e in all_entries:
        if e.get("kind") == "real_call" and e.get("ok") and e.get("cache_key"):
            idx.setdefault(e["cache_key"], e)
    return idx


def _p(xs: list, q: float) -> Optional[float]:
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def render(title: str, runs: list, n_requests: int, prices: dict, scope_note: str) -> str:
    """runs: [(label, purpose, entries)]."""
    allent = [e for _, _, es in runs for e in es]
    idx = origin_index(allent)
    L = [f"# Token usage and cost — {title}", "", scope_note, "",
         "Counting rules: a *call* is one provider request (retries and failed requests included). A cache hit is not a call; its tokens are shown as "
         "*replayed* (taken from the originating call in these ledgers). Tokens are provider-reported; calls without reported usage are counted as "
         "*unknown*, never as zero. Cost uses only explicitly supplied, verified prices.", ""]
    grand = collections.Counter()
    for label, purpose, es in runs:
        s = summarize(es, idx)
        L += [f"## Run `{label}` (purpose: {purpose})", "", "| model | role | calls | ok | failed | retries | cache hits | input tokens | output tokens | total | calls w/o usage | p50 latency s | p95 latency s |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for (model, role), m in sorted(s.items()):
            tot = m["prompt_tokens"] + m["completion_tokens"]
            L.append(f"| {model} | {role} | {m['calls']} | {m['ok']} | {m['failed']} | {m['retries']} | {m['cache_hits']} | {m['prompt_tokens']} | {m['completion_tokens']} | {tot} | "
                     f"{m['calls_without_usage']} | {_p(m['latency_s'], .5) or '-'} | {_p(m['latency_s'], .95) or '-'} |")
            for k in ("calls", "prompt_tokens", "completion_tokens", "calls_without_usage", "cache_hits", "replayed_prompt_tokens", "replayed_completion_tokens", "failed", "retries",
                      "hits_without_origin"):
                grand[(model, role, k)] += m[k]
            grand[("*", role, "calls")] += 0
        L.append("")
    models = sorted({(k[0], k[1]) for k in grand if k[0] != "*"})
    L += ["## Totals across the listed runs", "", "| model | role | calls | input tokens | output tokens | total tokens | calls w/o usage | replayed (cache) input/output | cache hits w/o origin | est. cost USD |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    tc = tp = tco = unk = 0
    cost_known = True
    total_cost = 0.0
    for model, role in models:
        c, p, co = grand[(model, role, "calls")], grand[(model, role, "prompt_tokens")], grand[(model, role, "completion_tokens")]
        u = grand[(model, role, "calls_without_usage")]
        hw = grand[(model, role, "hits_without_origin")]
        pr = prices.get(model)
        if pr is None or u or hw:
            cost = "not established" + (" (no verified price)" if pr is None else " (some usage unknown)" if u else " (cache replays from calls outside these ledgers)")
            cost_known = False
        else:
            v = p / 1e6 * pr[0] + co / 1e6 * pr[1]
            total_cost += v
            cost = f"{v:.4f}"
        rep = "unknown" if hw else f"{grand[(model, role, 'replayed_prompt_tokens')]}/{grand[(model, role, 'replayed_completion_tokens')]}"
        L.append(f"| {model} | {role} | {c} | {p} | {co} | {p + co} | {u} | {rep} | {hw} | {cost} |")
        tc, tp, tco, unk = tc + c, tp + p, tco + co, unk + u
    L += ["", f"- Requests in the run: **{n_requests}**", f"- Model calls: **{tc}** ({tc / n_requests:.2f} per request)" if n_requests else f"- Model calls: **{tc}**",
          f"- Input tokens: **{tp}**; output tokens: **{tco}**; total: **{tp + tco}**" + (f" ({(tp + tco) / n_requests:.0f} per request, reported calls only)" if n_requests else ""),
          f"- Calls with unknown usage: **{unk}** (excluded from token totals, not counted as zero)",
          f"- Cache hits whose originating call is not in these ledgers: **{sum(grand[(m_, r_, 'hits_without_origin')] for m_, r_ in models)}** "
          "(their production cost happened in another run; reported as unknown, not zero)",
          f"- Estimated total cost: **{'%.4f USD' % total_cost if cost_known and prices else 'not established'}**" +
          (f"; per request: {total_cost / n_requests:.6f} USD" if cost_known and prices and n_requests else ""),
          ""]
    if not prices:
        L.append("No per-token price for the provider endpoint was verified for this account, so no monetary estimate is given. Free or trial access is not reported as zero cost.")
    return "\n".join(L) + "\n"
