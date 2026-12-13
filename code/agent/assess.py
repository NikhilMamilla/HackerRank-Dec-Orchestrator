"""LLM-backed evidence assessment: measurement-definition admissibility and spending-limit interpretation.
Both degrade to keyword fallbacks that are *marked* as fallback so the decision can be flagged degraded."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from .errors import InferenceError
from .llm import LLMClient
from .prompts import ASSESS_SYSTEM, ASSESS_VERSION, LIMIT_SYSTEM, LIMIT_VERSION
from .retrieval import Assessment, KeywordAssessor
from .spec import amount_in_quote, quote_ok

ASSESS_SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "index": {"type": "integer"}, "class": {"type": "string", "enum": ["qualifying", "non_qualifying", "pending", "unclear"]},
    "reason": {"type": "string", "maxLength": 240}}, "required": ["index", "class", "reason"], "additionalProperties": False}}},
    "required": ["items"], "additionalProperties": False}

LIMIT_SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "limit_id": {"type": "string"}, "applies": {"type": "boolean"}, "limits_spend": {"type": "boolean"}, "is_indivisible_block": {"type": "boolean"},
    "contribution_per_outcome_usd": {"type": ["number", "null"]}, "quote": {"type": "string"}},
    "required": ["limit_id", "applies", "limits_spend", "is_indivisible_block", "contribution_per_outcome_usd", "quote"], "additionalProperties": False}}},
    "required": ["items"], "additionalProperties": False}


SUSPECT_DEF = re.compile(r"dashboard|rolling|export|placeholder|planning|partial|exercise|repeat|includes|pending|awaiting|unchecked|estimate|projected|forecast|click|simulat|"
                         r"peer|model check|preliminary|provisional|draft|not yet|still open|unreconciled", re.I)
BENIGN_LIMIT = re.compile(r"provisional|supersed|not approved|next|earlier|revis|indivisible|partial|contribution|test|arm|slot|quote|booking|block|only|except|exclud|unless|\bif\b|"
                          r"replac|too late|expire|void|draft|\d", re.I)


class LLMDefinitionAssessor:
    def __init__(self, llm: LLMClient, model: str, case_id: str, tracer=None):
        self.llm, self.model, self.case_id, self.tracer = llm, model, case_id, tracer
        self.failures: list = []
        self.rejected: list = []

    def assess(self, definitions: list, counting_rule: str, event: str) -> dict:
        if not definitions:
            return {}
        screened = {d: Assessment("qualifying", "screened: no exclusion, pending or population wording", "screened") for d in definitions if not SUSPECT_DEF.search(d)}
        definitions = [d for d in definitions if d not in screened]       # only wording that can change admissibility reaches the model
        if not definitions:
            return screened
        out_screened, screened = screened, None
        user = ("<data>COUNTING RULE (from the client request): " + counting_rule + "\nSUCCESS EVENT: " + event + "\nDEFINITIONS:\n" +
                "\n".join(f"{i}. {d}" for i, d in enumerate(definitions)) + "</data>")
        try:
            res = self.llm.call(role="evidence", model=self.model, system=ASSESS_SYSTEM, user=user, schema_name="definition_assessment", schema=ASSESS_SCHEMA,
                                prompt_version=ASSESS_VERSION, max_tokens=120 + 90 * len(definitions), case_id=self.case_id, stage="assess_definitions", tracer=self.tracer)
        except InferenceError as e:
            self.failures.append({"stage": "assess_definitions", **e.to_dict()})
            return {**out_screened, **KeywordAssessor().assess(definitions, counting_rule, event)}          # degraded, method='fallback'
        out, got = {}, {x["index"]: x for x in res.parsed["items"]}
        fb = None
        for i, d in enumerate(definitions):
            x = got.get(i)
            if x is None:                                                              # model omitted one: fall back for that item only
                fb = fb or KeywordAssessor().assess(definitions, counting_rule, event)
                out[d] = fb[d]
                self.failures.append({"stage": "assess_definitions", "kind": "missing_item", "index": i})
            else:
                out[d] = Assessment(x["class"], x["reason"], "llm")
        return {**out_screened, **out}


@dataclass(frozen=True)
class LimitInterpretation:
    limit_id: str
    applies: bool
    limits_spend: bool
    is_indivisible_block: bool
    contribution_per_outcome_usd: Optional[Decimal]
    quote: str
    method: str                                  # llm | fallback


class LLMLimitInterpreter:
    def __init__(self, llm: LLMClient, model: str, case_id: str, tracer=None):
        self.llm, self.model, self.case_id, self.tracer = llm, model, case_id, tracer
        self.failures: list = []
        self.rejected: list = []

    def interpret(self, rows: list) -> dict:
        if not rows:
            return {}
        plain = [r for r in rows if not BENIGN_LIMIT.search(r.reason or "")]      # plain approval/clearance/ceiling notes: nothing for a model to interpret
        screened = {r.limit_id: LimitInterpretation(r.limit_id, True, True, False, None, "", "screened") for r in plain}
        rows = [r for r in rows if r.limit_id not in screened]
        if not rows:
            return screened
        out0 = self._interpret_model(rows)
        return {**screened, **out0}

    def _interpret_model(self, rows: list) -> dict:
        user = "<data>RECORDS:\n" + "\n".join(f"{r.limit_id} | max_spend_usd={r.max_spend_usd} | effective_on={r.effective_on} | reason: {r.reason}" for r in rows) + "</data>"
        try:
            res = self.llm.call(role="evidence", model=self.model, system=LIMIT_SYSTEM, user=user, schema_name="limit_interpretation", schema=LIMIT_SCHEMA,
                                prompt_version=LIMIT_VERSION, max_tokens=150 + 110 * len(rows), case_id=self.case_id, stage="interpret_limits", tracer=self.tracer)
        except InferenceError as e:
            self.failures.append({"stage": "interpret_limits", **e.to_dict()})
            return fallback_limits(rows)
        by = {r.limit_id: r for r in rows}
        out = {}
        for x in res.parsed["items"]:
            r = by.get(x["limit_id"])
            if r is None:
                self.failures.append({"stage": "interpret_limits", "kind": "unknown_limit_id", "limit_id": x["limit_id"]}); continue
            c = x["contribution_per_outcome_usd"]
            ok_quote = quote_ok(x["quote"], r.reason)
            if c is not None and not (ok_quote and amount_in_quote(c, x["quote"])):
                self.rejected.append({"stage": "interpret_limits", "kind": "unsupported_contribution", "limit_id": x["limit_id"]}); c = None     # rejected and disclosed, not a failure
            if not ok_quote:                    # an unsupported interpretation must never loosen a cap: use the conservative keyword reading for this row
                self.failures.append({"stage": "interpret_limits", "kind": "unsupported_quote", "limit_id": x["limit_id"]})
                out.update(fallback_limits([r])); continue
            out[x["limit_id"]] = LimitInterpretation(x["limit_id"], x["applies"], x["limits_spend"], x["is_indivisible_block"],
                                                     None if c is None else Decimal(str(c)), x["quote"], "llm")
        missing = [r for r in rows if r.limit_id not in out]
        if missing:
            self.failures.append({"stage": "interpret_limits", "kind": "missing_items", "n": len(missing)})
            out.update(fallback_limits(missing))
        return out


_CONTRIB = None


def fallback_limits(rows: list) -> dict:
    """Keyword fallback: every row applies and caps spend; indivisible bookings flagged by keyword. Marked 'fallback'.
    A signed per-order contribution stated as '$N per ...' is read deterministically (its matched text is the quote) unless the same record says
    it is provisional, superseded, next-cycle or not approved for the current booking."""
    import re
    out = {}
    for r in rows:
        ms = re.findall(r"contribution is \$(\d+(?:\.\d{1,2})?) per (?:qualifying |kept |paid |fulfilled |verified |eligible )*(?:order|outcome|unit|workflow|download|booking|sale|purchase|publication)", r.reason, re.I)
        m = re.search(r"contribution is \$(\d+(?:\.\d+)?) per", r.reason, re.I)
        stale = re.search(r"not approved|provisional|supersed|next[- ]cycle|next[- ]booking|too late|earlier|replaced|no longer|expired|draft|pending approval|not signed|until|afterwards|void|previous|revision", r.reason, re.I)
        c = Decimal(ms[0]) if len(ms) == 1 and m and len(re.findall(r"contribution is \$", r.reason, re.I)) == 1 and not stale else None
        out[r.limit_id] = LimitInterpretation(r.limit_id, True, True, bool(re.search(r"indivisible|no partial", r.reason, re.I)), c, m.group(0) if c is not None else "", "fallback")
    return out
