"""request interpretation -> evidence -> metrics -> allocation -> comparisons -> experiment design -> creative inspection -> synthesis -> assembled row.

Execution states: completed (every stage reasoned by the model, no fallback), recovered (completed after a fallback model or a retry), degraded (a deterministic
fallback replaced model reasoning somewhere), retryable (inference unavailable / budget exhausted; rerun later), failed (deterministic error).
Only completed and recovered results count as finished; degraded, retryable and failed are never presented as fully reasoned decisions.
Stage dependencies: decision -> comparisons -> (experiment design | creative inspection -> recommendations) -> rationale -> assembly -> validation.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import __version__
from . import assemble as asm
from . import compare as cmp_
from . import creative as cre
from . import experiment as exp_
from . import peer as peer_
from . import synthesis as syn
from .assess import LLMDefinitionAssessor, LLMLimitInterpreter, fallback_limits
from .config import Settings
from .data import Dataset, build_request, parse_date
from .decision import IntermediateDecision, build_decision
from .errors import AgentError, BudgetExceeded, LeakageError
from .interpret import interpret
from .llm import LLMClient
from .media import MediaInspector, OBS_VERSION
from .metrics import UnitValue
from .models import Request
from .prompts import ASSESS_VERSION, EXTRACT_VERSION, LIMIT_VERSION, RESOLVE_VERSION
from .wiring import media_cache
from .retrieval import KeywordAssessor, Retriever
from .runtime import NullTracer, RunStore, Tracer, canonical, sha256_hex
from .spec import DecisionSpec, build_spec

COMPLETED, RECOVERED, DEGRADED, RETRYABLE, FAILED = "completed", "recovered", "degraded", "retryable", "failed"
ASKS_CITATION = __import__("re").compile(r"\b(timestamp|image detail|line of copy|actual (delivered )?(message|creative|caption)|inspect the (video|image|creative))\b", __import__("re").I)
ASKS_TEST = __import__("re").compile(r"\b(propose|recommend|sketch|design|suggest|run|plan)\b[^.?!]{0,60}\b(test|experiment|a/b|comparison)\b|\bfollow-up (a/b )?test\b", __import__("re").I)
PEER_REQUEST = __import__("re").compile(r"\bpeer\b|\bbenchmark|\bcompetitor", __import__("re").I)
FINISHED = (COMPLETED, RECOVERED)
PROMPT_VERSIONS = [EXTRACT_VERSION, ASSESS_VERSION, LIMIT_VERSION, RESOLVE_VERSION, cmp_.COMPARE_VERSION, exp_.TERMS_VERSION, exp_.DESIGN_VERSION,
                   cre.CREATIVE_VERSION, syn.SYNTH_VERSION, OBS_VERSION]


@dataclass
class CaseResult:
    case_id: str
    status: str
    decision: Optional[dict] = None
    degraded: list = field(default_factory=list)
    failures: list = field(default_factory=list)
    error: Optional[dict] = None
    row: Optional[dict] = None                 # the assembled 8-column output row (dev/pilot artifact, never the official file)
    stages: Optional[dict] = None              # per-stage artifacts for the independent evaluator
    validation: list = field(default_factory=list)


def _code_hash() -> str:
    """Hash of the production source: a logic fix invalidates old checkpoints (a constant version string would not)."""
    h = hashlib.sha256()
    for p in sorted(Path(__file__).parent.rglob("*.py")):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()[:12]


CODE_HASH = _code_hash()


def _dataset_hash(settings: Settings) -> str:
    """Size+mtime fingerprint of every dataset input: changed evidence invalidates old checkpoints."""
    h = hashlib.sha256()
    root = Path(settings.dataset_dir)
    for p in sorted(root.glob("*.sqlite")) + sorted(root.glob("*.csv")) + sorted((root / "campaign_briefs").glob("*.md")):
        st = p.stat()
        h.update(f"{p.name}:{st.st_size}:{int(st.st_mtime)}".encode())
    return h.hexdigest()[:12]


def config_hash(settings: Settings) -> str:
    return sha256_hex(canonical({"settings": settings.fingerprint(), "version": __version__, "code": CODE_HASH, "prompts": PROMPT_VERSIONS,
                                 "dataset": _dataset_hash(settings)}))[:16]


def _budgeted(failures: list, stage: str, fn, default):
    """Run a stage; an exhausted budget becomes a retryable failure of THAT stage instead of discarding the whole case."""
    try:
        return fn()
    except BudgetExceeded as e:
        failures.append({"stage": stage, **e.to_dict(), "retryable": True})
        return default


def _verify_shared_caps(dec: IntermediateDecision):
    """Independent re-derivation from the spec (not from the solver's groups): the latest effective version of every shared cap must hold."""
    for cap in dec.spec.shared_caps:
        eff = [v for v in cap.versions if v.effective_on is None or v.effective_on <= dec.request.as_of]
        if not eff:
            continue
        latest = max(eff, key=lambda v: (v.effective_on is not None, v.effective_on or dec.request.as_of))
        used = sum(a for (ad, _), a in dec.solution.allocations.items() if ad in cap.ads)
        assert used <= latest.amount, f"shared cap {cap.ads} = {latest.amount} exceeded ({used})"


def _classify(failures: list, degraded: list) -> str:
    unresolved = [f for f in failures if not f.get("recovered")]
    if any(f.get("retryable") for f in unresolved):
        return RETRYABLE
    if degraded or unresolved:
        return DEGRADED
    return RECOVERED if failures else COMPLETED


def run_case(req: Request, ds: Dataset, settings: Settings, llm: Optional[LLMClient], tracer: Tracer, inspector: Optional[MediaInspector] = None) -> CaseResult:
    failures: list = []
    tracer.stage("start", "ok", case_id=req.case_id, as_of=req.as_of.isoformat())
    try:
        rt = Retriever(ds, req, KeywordAssessor(), tracer)
        rt.scopes(); rt.deliveries()
        rt.brief()
        if llm is not None:
            it = interpret(req, rt, llm, settings.roles.extraction, settings.roles.resolver, tracer, req.case_id)
            spec, failures = it.spec, list(it.failures)
            tracer.stage("interpret", "ok" if not it.remaining_errors and not it.failures else "degraded", llm_calls=it.llm_calls,
                         resolver_rounds=it.resolver_rounds, remaining_errors=it.remaining_errors, rejected=spec.rejected, spec=spec.to_dict())
            rt.counting_rule = spec.counting_rule
            assessor = LLMDefinitionAssessor(llm, settings.roles.evidence, req.case_id, tracer)
            rt.assessor = assessor
            ev = rt.gather()
            li = LLMLimitInterpreter(llm, settings.roles.evidence, req.case_id, tracer)
            interps = li.interpret(ev.all_limit_rows)
            failures += assessor.failures + li.failures
            tracer.stage("limit_interpretation", "ok", rejected=li.rejected)
        else:
            spec, _ = build_spec(req, None, __import__("agent.interpret", fromlist=["build_catalog"]).build_catalog(rt), method="none")
            spec.extraction = "none"
            ev = rt.gather()
            interps = fallback_limits(ev.all_limit_rows)
        tracer.stage("evidence", "ok", n_deliveries=len(ev.deliveries), n_sources=len(ev.source_ids))
        dec = build_decision(req, ev, rt, spec, interps, failures, rt.option_deliveries(), settings.null_cap_policy)
        tracer.stage("metrics_allocation", "ok", method=dec.solution.method, optimal=dec.solution.optimal, allocations=dec.allocations_output,
                     unallocated=dec.solution.unallocated, binding=dec.solution.binding)
        assert dec.rollout_total + dec.solution.unallocated == req.budget_usd
        for k in dec.solution.allocations:
            assert dec.all_metrics[k].scope_eligible, "ineligible option funded"
        _verify_shared_caps(dec)

        scopes = {s.scope_id: s for s in ev.scopes}
        case_ads = sorted({d.ad_id for d in ev.deliveries})
        ads = {r["ad_id"]: r for r in rt.creative_metadata(case_ads)}
        uvs = {m.ad_id: UnitValue(m.unit_value, "decision") for m in dec.all_metrics.values() if m.unit_value is not None}
        stages: dict = {"order": ["decision", "peers", "comparisons", "experiment", "creative", "synthesis", "assembly"]}
        # ---- peers: comparability first; incomparable peers are creative context only (never metrics, never a benchmark)
        peers = []
        if PEER_REQUEST.search(req.question):
            peers = peer_.assess(rt, req, ev)
            for p_ in {p_["ad_id"] for p_ in peers}:
                row_ = ds.query("ads", "select * from ads where ad_id=?", (p_,))
                if row_:
                    ads[p_] = row_[0]
        stages["peers"] = peers
        # ---- comparisons (metrics by code; atomic facts by model; verdict by code)
        # arm creatives are observed BEFORE the verdict: a different asset file is one treatment, but only the observations show how many
        # visible properties changed (cached, so the creative stage reuses them without a second inference)
        pre_ctx: dict = {}
        arm_list = rt.comparisons()
        if inspector is not None and arm_list:
            arm_ads = sorted({a.ad_id for a in arm_list if (ads.get(a.ad_id) or {}).get("media_path")})
            plan0 = [{"ad_id": a, "window_ms": None, "question": None, "why": ["comparison_arm"]} for a in arm_ads][:cre.MAX_ADS]
            pre_ctx = _budgeted(failures, "media_observation", lambda: cre.inspect(rt, ds, inspector, plan0, ads, req.case_id, tracer), {})
        arm_obs = {a: cre._compact(c)["observations"] for a, c in pre_ctx.items() if any(o.get("status") == "ok" for o in c["observations"])}
        comps, f = _budgeted(failures, "compare", lambda: cmp_.analyze_comparisons(req, ev, rt, spec, llm, settings.roles.comparison, uvs.get, tracer, req.case_id,
                                                                                    arm_obs), ([], []))
        failures += f
        stages["comparisons"] = [c.trace() for c in comps]
        tracer.stage("comparisons", "ok" if not f else "degraded", verdicts={c.comparison_id: c.verdict for c in comps})
        # ---- experiment design + feasibility
        proposed, ptrace, f = _budgeted(failures, "experiment", lambda: exp_.build_proposed(req, spec, dec, ev, rt, ads, scopes, llm, settings.roles.evidence, settings.roles.creative, req.case_id, tracer), (None, {"skipped": "budget"}, []))
        failures += f
        stages["experiment"] = ptrace
        tracer.stage("experiment", "ok" if not f else "degraded", proposed=bool(proposed))
        # ---- creative inspection -> recommendations
        contexts, recs, rej = {}, [], []
        if inspector is not None and (spec.creative_targets or {"creative_inspection", "attribution"} & set(spec.tasks) or ASKS_CITATION.search(req.question)):
            plan = cre.plan_targets(spec, dec, comps, set(case_ads))
            for p_ in sorted({x["ad_id"] for x in peers})[: max(0, cre.MAX_ADS - len(plan))]:
                plan.append({"ad_id": p_, "window_ms": None, "question": None, "why": ["peer_creative_context"]})
            todo = [p for p in plan if p["ad_id"] not in pre_ctx or p["window_ms"]]
            contexts = {**{a: c for a, c in pre_ctx.items() if any(p["ad_id"] == a for p in plan)},
                        **_budgeted(failures, "media_observation", lambda: cre.inspect(rt, ds, inspector, todo, ads, req.case_id, tracer), {})}
            for c in contexts.values():
                for o in c["observations"]:
                    if o.get("status") == "model_failed" and o.get("retryable"):
                        failures.append({"stage": "media_observation", "kind": (o.get("error") or {}).get("kind", "inference_error"), "retryable": True, "ad_id": c["ad_id"]})
            allowed = set(rt.sources) | set(case_ads) | {p_["ad_id"] for p_ in peers} | {c.comparison_id for c in comps} | {r["segment_report_id"] for c in contexts.values() for r in c["segments"]}
            recs, rej, f = _budgeted(failures, "creative_recs", lambda: cre.recommend(llm, settings.roles.creative, req, contexts, comps, allowed, req.case_id, tracer), ([], [], []))
            failures += f
            for r_ in recs:                 # an idea drawn from a PEER ad is a new idea (null base ad) that cites the peer record; the peer is never the ad being changed
                if r_["ad_variant_id"] is not None and r_["ad_variant_id"] not in case_ads:
                    r_["_evidence_ids"] = list(dict.fromkeys([r_["ad_variant_id"], *r_["_evidence_ids"]]))
                    r_["source_id"] = r_["ad_variant_id"]
                    r_["ad_variant_id"] = None
        stages["creative"] = {"plan": [{k: v for k, v in c.items() if k != "segments"} | {"observation_status": [o.get("status") for o in c["observations"]]} for c in contexts.values()],
                              "observations": {a: [{k: v for k, v in o.items()} for o in c["observations"]] for a, c in contexts.items()}, "accepted": recs, "rejected": rej}
        tracer.stage("creative", "ok", inspected=sorted(contexts), recommendations=len(recs), rejected=len(rej))
        # ---- synthesis (frozen packet) and evidence
        packet = syn.build_packet(req, dec, ev, comps, proposed, recs, scopes)
        if peers:     # no peer numbers enter the packet: an incomparable peer must never become a quoted benchmark
            packet["peers"] = [{"ad": p_["ad_id"], "brand": p_["brand"], "comparable": p_["comparable"], "why_not": p_["mismatches"][:3]} for p_ in peers]
        sy = _budgeted(failures, "synthesis", lambda: syn.synthesize(llm, settings.roles.synthesis, packet, comps, req.case_id, tracer),
                       {"text": syn.template_rationale(packet), "method": "template", "errors": ["budget"], "failure": None})
        if sy["failure"]:
            failures.append(sy["failure"])
        degraded = list(dec.degraded)
        if sy["method"] == "template" and llm is not None:
            degraded.append("synthesis:template_fallback")
        stages["synthesis"] = {"packet": packet, "method": sy["method"], "errors": sy["errors"], "rejected_text": sy.get("rejected_text"), "text": sy["text"]}
        evidence = syn.build_evidence(req, dec, ev, comps, ptrace, recs, contexts, scopes)
        seen_ = {e["source_id"] for e in evidence}
        for p_ in peers[:3]:
            for sid in (p_["delivery_id"], p_["ad_id"]):
                if sid not in seen_:
                    evidence.append({"source_id": sid, "detail": peer_.evidence_detail(p_)})
                    seen_.add(sid)
        row = asm.build_row(req.case_id, dec, comps, proposed, recs, evidence, sy["text"])
        known = set(rt.sources) | {p_["ad_id"] for p_ in peers} | {req.case_id} | set(scopes) | set(case_ads) | {d.delivery_id for d in ev.deliveries} | {r.limit_id for r in ev.all_limit_rows} | {e["source_id"] for e in evidence}
        arms_by = {}
        for a in rt.comparisons():
            arms_by.setdefault(a.comparison_id, set()).add(a.arm_id)
        ctx = asm.ValidationContext(req.case_id, req.budget_usd, {k for k, m in dec.all_metrics.items() if m.scope_eligible}, known, set(case_ads), arms_by, set(contexts),
                                    ev.brief.testing_allowance_usd if ev.brief else None,
                                    None if not (spec.test and spec.test.get("result_needed_by")) else parse_date(spec.test["result_needed_by"]),
                                    set(packet["pending"]), any(c.verdict == "isolated" for c in comps))
        verr = asm.validate_row(row, ctx)
        if verr and sy["method"] == "llm":                          # retry once with the deterministic rationale before giving up
            row["rationale"] = syn.template_rationale(packet)
            verr = asm.validate_row(row, ctx)
            degraded.append("synthesis:template_fallback")
        if verr:
            degraded.append("assembly:validation_errors")
        stages["assembly"] = {"validation_errors": verr, "evidence_count": len(evidence)}
        tracer.stage("assembly", "ok" if not verr else "degraded", errors=verr)
        if llm is not None:
            wants_test = bool({"propose_test", "conditional_test"} & set(spec.tasks)) or spec.test is not None or any(c.consequence == "propose_test" for c in spec.conditions)
            sk = str((ptrace or {}).get("skipped") or "")
            if wants_test and proposed is None and not sk.startswith(("condition", "no experiment requested")) and (ASKS_TEST.search(req.question) or "invalid" in (ptrace or {}) or sk == "budget"):
                failures.append({"stage": "experiment", "kind": "required_stage_empty", "message": sk or (ptrace or {}).get("why_not_needed") or "no test produced",
                                 "retryable": sk == "budget"})
            wants_creative = bool(spec.creative_targets) or bool({"creative_inspection", "attribution"} & set(spec.tasks))
            if wants_creative and any(c["observations"] for c in contexts.values()) and not any(o.get("status") == "ok" for c in contexts.values() for o in c["observations"]):      # text-only ads have nothing to observe
                failures.append({"stage": "media_observation", "kind": "required_stage_empty", "message": "no creative asset could be observed", "retryable": False})
            if "review_completed_comparison" in spec.tasks and arm_list and not comps:
                failures.append({"stage": "compare", "kind": "required_stage_empty", "message": "completed comparisons exist but none was analysed", "retryable": False})
        status = _classify(failures, degraded)
        tracer.stage("done", status, degraded=degraded)
        d = dec.to_dict()
        d["degraded"] = degraded
        return CaseResult(req.case_id, status, d, degraded, failures, None, row, stages, verr)
    except BudgetExceeded as e:
        tracer.stage("done", RETRYABLE, error=e.to_dict())
        return CaseResult(req.case_id, RETRYABLE, None, [], failures, e.to_dict())
    except (AgentError, AssertionError, KeyError, ValueError) as e:
        err = e.to_dict() if isinstance(e, AgentError) else {"kind": type(e).__name__, "message": str(e)[:300], "trace": traceback.format_exc()[-800:]}
        tracer.stage("done", FAILED, error=err)
        return CaseResult(req.case_id, FAILED, None, [], failures, err)


class Runner:
    def __init__(self, ds: Dataset, settings: Settings, store: RunStore, llm: Optional[LLMClient]):
        self.ds, self.s, self.store, self.llm = ds, settings, store, llm
        self.chash = config_hash(settings)
        self._lock = threading.Lock()
        self.stop_by = None
        self.inspector = MediaInspector(ds, llm, settings.roles.vision, media_cache(settings), store.ledger, store.run_id) if llm is not None else None

    @staticmethod
    def _from_checkpoint(case_id: str, cp: dict) -> CaseResult:
        p = cp["payload"]
        return CaseResult(case_id, cp["status"], p.get("decision"), p.get("degraded", []), p.get("failures", []), p.get("error"), p.get("row"), p.get("stages"), p.get("validation", []))

    def run_one(self, case_id: str, recover: bool = False) -> CaseResult:
        """Checkpoint reuse: completed/recovered are final. retryable always reruns (model stages replay from the content cache, so only the missing
        calls are made). degraded and failed rerun only with recover=True (an explicit decision to spend more inference or retry deterministic code)."""
        cp = self.store.load_compatible(case_id, self.chash)
        if cp and case_id not in getattr(self, "force", ()) and (cp["status"] in FINISHED or (cp["status"] in (DEGRADED, FAILED) and not recover)):
            return self._from_checkpoint(case_id, cp)
        if getattr(self, "stop_by", None) is not None and datetime.now(timezone.utc) >= self.stop_by:        # not started: no checkpoint, so a later run picks it up
            return CaseResult(case_id, RETRYABLE, error={"kind": "stop_by_reached", "message": "not started: the stop-by time was reached", "retryable": True})
        row = next((r for r in self.ds.request_rows(include_samples=self.store.purpose == "dev") if r["case_id"] == case_id), None)   # sample files are read only in dev mode
        if row is None:
            return CaseResult(case_id, FAILED, error={"kind": "unknown_case", "message": case_id})
        try:
            res = run_case(build_request(row), self.ds, self.s, self.llm, self.store.tracer(case_id), self.inspector)
        except Exception as e:                                         # one case's unexpected error must never abort the batch
            err = {"kind": type(e).__name__, "message": str(e)[:300], "trace": traceback.format_exc()[-800:]}
            res = CaseResult(case_id, FAILED, error=err)
        self.store.save_checkpoint(case_id, self.chash, res.status, {"decision": res.decision, "degraded": res.degraded, "failures": res.failures, "error": res.error,
                                                                    "row": res.row, "stages": res.stages, "validation": res.validation},
                                   reason=("recover" if recover else "run") + (f" after {cp['status']}" if cp else ""))
        return res

    def run(self, case_ids: list, recover: bool = False) -> list:
        with ThreadPoolExecutor(max_workers=self.s.max_concurrency) as ex:
            return list(ex.map(lambda c: self.run_one(c, recover), case_ids))
