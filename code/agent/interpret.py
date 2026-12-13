"""Semantic interpretation stage: LLM extraction -> mechanical validation -> bounded resolver rounds that may
request evidence through whitelisted retrieval tools. Failures are recorded, never hidden."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Optional

from .errors import InferenceError, InferenceSchemaError
from .llm import LLMClient
from .models import Request
from .prompts import EXTRACT_SYSTEM, EXTRACT_VERSION, RESOLVE_SYSTEM, RESOLVE_VERSION
from .retrieval import Retriever
from .spec import EXTRACTION_SCHEMA, Catalog, DecisionSpec, build_spec, detector_mismatches

RESOLVE_SCHEMA = {"type": "object", "properties": {
    "action": {"type": "string", "enum": ["request_evidence", "final", "give_up"]},
    "requests": {"type": "array", "items": {"type": "object", "properties": {"tool": {"type": "string", "enum": ["get_limits", "get_outcome_reports", "get_deliveries"]},
                                                                           "ad_id": {"type": ["string", "null"]}}, "required": ["tool", "ad_id"], "additionalProperties": False}},
    "extraction": EXTRACTION_SCHEMA | {"type": ["object", "null"]},
    "unresolved": {"type": "array", "items": {"type": "string"}}},
    "required": ["action", "requests", "extraction", "unresolved"], "additionalProperties": False}
MAX_RESOLVER_ROUNDS = 2


@dataclass
class Interpretation:
    spec: DecisionSpec
    remaining_errors: list = field(default_factory=list)
    failures: list = field(default_factory=list)
    resolver_rounds: int = 0
    llm_calls: int = 0


def build_catalog(rt: Retriever) -> Catalog:
    dl = rt.deliveries()
    return Catalog({d.ad_id for d in dl}, {s.scope_id for s in rt.scopes()}, {d.delivery_id for d in dl}, {s.scope_id: s.region for s in rt.scopes() if s.region})


def digest(rt: Retriever) -> dict:
    ads: dict = {}
    for d in rt.deliveries():
        ads.setdefault(d.ad_id, []).append({"delivery_id": d.delivery_id, "scope_id": d.scope_id})
    meta = {r["ad_id"]: r for r in rt.creative_metadata()}
    return {"ads": [{"ad_id": a, "brand": meta.get(a, {}).get("brand"), "cta": meta.get(a, {}).get("cta"), "deliveries": v} for a, v in sorted(ads.items())],
            "scopes": [{"scope_id": s.scope_id, "region": s.region, "eligible": s.eligible} for s in rt.scopes()]}


def authoritative(req: Request) -> dict:
    return {"as_of": req.as_of.isoformat(), "budget_usd": req.budget_usd, "objective": req.objective.value, "success_event": req.success_event,
            "secondary_metric": req.secondary_metric, "secondary_operator": req.secondary_operator, "secondary_limit_pct": str(req.secondary_limit_pct),
            "outcome_value_usd": None if req.outcome_value_usd is None else str(req.outcome_value_usd),
            "incentive_cost_usd": None if req.incentive_cost_usd is None else str(req.incentive_cost_usd)}


class Toolbox:
    """Whitelisted, as_of-filtered, compact evidence tools the resolver may request."""

    def __init__(self, rt: Retriever):
        self.rt = rt

    def run(self, tool: str, ad_id: Optional[str]) -> dict:
        rt = self.rt
        if tool == "get_deliveries":
            return {"deliveries": [{"id": d.delivery_id, "ad": d.ad_id, "scope": d.scope_id, "date": d.delivery_date.isoformat()} for d in rt.deliveries() if ad_id in (None, d.ad_id)][:20]}
        if tool == "get_limits":
            return {"limits": [{"id": r.limit_id, "scope": r.scope_id, "ad": r.ad_id, "max_usd": str(r.max_spend_usd), "effective_on": r.effective_on.isoformat(), "reason": r.reason[:220]}
                               for r in rt.limit_rows() if ad_id in (None, r.ad_id)][:12]}
        if tool == "get_outcome_reports":
            ids = [d.delivery_id for d in rt.deliveries() if ad_id in (None, d.ad_id)][:10]
            rows = rt.ds.query("outcome_reports", f"select report_id, delivery_id, count, reported_on, substr(coalesce(measurement_definition,''),1,120) d from outcome_reports where delivery_id in ({rt._in(len(ids))}) and event=? and reported_on<=? order by delivery_id, reported_on desc",
                               (*ids, rt.req.success_event, rt.req.as_of.isoformat()))
            rt._note("get_outcome_reports(raw)", {"ad_id": ad_id}, [r["report_id"] for r in rows])
            return {"outcome_reports": rows[:20]}
        return {"error": "unknown tool"}


def interpret(req: Request, rt: Retriever, llm: LLMClient, model: str, resolver_model: str, tracer, case_id: str) -> Interpretation:
    catalog = build_catalog(rt)
    dg = digest(rt)
    user = ("<data>AUTHORITATIVE VALUES (do not restate or change): " + json.dumps(authoritative(req)) + "\nCATALOG: " + json.dumps(dg) +
            "\nREQUEST TEXT:\n" + req.question + "</data>")
    out = Interpretation(DecisionSpec(req, extraction="none"))
    res = None
    for role, mdl in (("extraction", model), ("extraction_fallback", resolver_model)):
        if role == "extraction_fallback" and mdl == model:
            break
        try:
            res = llm.call(role=role, model=mdl, system=EXTRACT_SYSTEM, user=user, schema_name="extraction", schema=EXTRACTION_SCHEMA,
                           prompt_version=EXTRACT_VERSION, max_tokens=1400, case_id=case_id, stage="extract" if role == "extraction" else "extract_fallback", tracer=tracer)
            out.llm_calls += 1
            if out.failures:                                       # the primary model failed but the fallback model produced a validated extraction
                out.failures[-1]["recovered"] = True
                out.failures[-1]["recovered_by"] = mdl
            break
        except InferenceError as e:
            out.failures.append({"stage": "extract" if role == "extraction" else "extract_fallback", **e.to_dict()})
            if not (e.retryable or isinstance(e, InferenceSchemaError)):
                break                                              # a deterministic request error would fail again on the fallback
    if res is None:
        out.spec, errs = build_spec(req, None, catalog)
        out.remaining_errors = errs
        return out
    spec, errs = build_spec(req, res.parsed, catalog)
    errs += detector_mismatches(spec)
    extraction = res.parsed
    tools = Toolbox(rt)
    evidence: list = []
    while errs and out.resolver_rounds < MAX_RESOLVER_ROUNDS:
        out.resolver_rounds += 1
        ru = ("<data>REQUEST TEXT:\n" + req.question + "\nVALIDATION ERRORS: " + json.dumps(errs)[:1500] + "\nCATALOG: " + json.dumps(dg) +
              ("\nEVIDENCE SO FAR: " + json.dumps(evidence)[:3000] if evidence else "") + "\nCURRENT EXTRACTION: " + json.dumps(extraction)[:3000] + "</data>")
        try:
            rr = llm.call(role="resolver", model=resolver_model, system=RESOLVE_SYSTEM, user=ru, schema_name="resolution", schema=RESOLVE_SCHEMA,
                          prompt_version=RESOLVE_VERSION, max_tokens=1600, case_id=case_id, stage=f"resolve_{out.resolver_rounds}", tracer=tracer)
            out.llm_calls += 1
        except InferenceError as e:
            out.failures.append({"stage": f"resolve_{out.resolver_rounds}", **e.to_dict()})
            break
        a = rr.parsed
        if a["action"] == "request_evidence":
            for r in a["requests"][:2]:
                got = tools.run(r["tool"], r["ad_id"])
                evidence.append({"tool": r["tool"], "ad_id": r["ad_id"], "result": got})
                tracer.tool(r["tool"], {"ad_id": r["ad_id"]}, [], {"resolver": True})
            continue
        if a["action"] == "final" and a["extraction"] is not None:
            spec2, errs2 = build_spec(req, a["extraction"], catalog)
            errs2 += detector_mismatches(spec2)
            extraction, spec, errs = a["extraction"], spec2, errs2
            continue
        break                                                      # give_up
    out.spec, out.remaining_errors = spec, errs
    for e in errs:
        spec.ambiguities.append({"field": e["field"], "description": f"{e['code']}: {e['message']}", "policy": "unresolved after bounded clarification; item not applied"})
    return out
