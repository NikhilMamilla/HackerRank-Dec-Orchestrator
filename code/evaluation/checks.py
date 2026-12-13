"""Deterministic and cross-component checks for one output row.

Every check records a requirement status in `CaseEval.coverage` (pass / fail / not_applicable / not_evaluated / uncertain) and, on a
problem, a Finding. A finding is VERIFIED only when the evaluator's own recomputation establishes it from the records; findings that
depend on an interpretive choice are recorded with verified=False and severity "uncertain"."""
from __future__ import annotations

import csv
import json
import math
import re
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from fractions import Fraction
from typing import Optional

from . import optimum
from .reference import Reference, r2, zero_condition_state
from .sources import Sources, id_num, money

COLUMNS = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json", "creative_recommendations_json",
           "comparisons_json", "evidence_refs_json", "rationale"]           # problem_statement.md "Required Output", README.md
JSON_COLS = [c for c in COLUMNS if c.endswith("_json")]
STATUSES = {"confirmed", "pending", "unavailable", "partial_window", "projected"}   # dataset/output_json.md
ID = re.compile(r"\b(?:ad|scope|delivery|ab-test|outcome-report|secondary-report|ad-limit|video-segment|case|campaign|arm)_\d+\b")
MONEY = re.compile(r"\$\s?(\d(?:[\d,]*\d)?(?:\.\d+)?)")
PCT = re.compile(r"(\d+(?:\.\d+)?)\s?%")
TS = re.compile(r"(\d{1,2}):(\d{2})(?:\.(\d{1,3}))?")
CAUSAL = re.compile(r"\b(because of the|caused|drove|due to the (?:new|changed)|credit(?:ed|s)? (?:to|the)|isolat(?:es|ed) the effect|the .* change (?:improved|lowered|raised))\b", re.I)
WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
SEVERITIES = ("critical", "major", "minor", "uncertain")
csv.field_size_limit(10 ** 9)          # a very long cell is a finding to report, never an evaluator crash


@dataclass
class Finding:
    code: str
    severity: str
    requirement: str
    detail: str
    layer: str = "deterministic"          # deterministic | semantic | consistency
    verified: bool = True
    evidence: list = field(default_factory=list)
    adjudication: str = ""               # semantic findings only: confirmed_semantic_defect | probable_defect


@dataclass
class CaseEval:
    case_id: str
    findings: list = field(default_factory=list)
    coverage: dict = field(default_factory=dict)          # requirement -> status
    notes: list = field(default_factory=list)
    alloc_quality: str = "not_evaluated"                  # optimal | suboptimal | infeasible | unestablished | not_evaluated

    def ok(self, req: str):
        self.coverage.setdefault(req, "pass")

    def na(self, req: str):
        self.coverage.setdefault(req, "not_applicable")

    def ne(self, req: str, why: str = ""):
        if self.coverage.get(req) not in ("fail",):
            self.coverage[req] = "not_evaluated"
        if why:
            self.notes.append(f"{req}: not evaluated ({why})")

    def fail(self, req: str, code: str, sev: str, detail: str, verified: bool = True, layer: str = "deterministic", evidence=None):
        sev = sev if verified else "uncertain"
        self.findings.append(Finding(code, sev, req, detail, layer, verified, list(evidence or [])))
        self.coverage[req] = "fail" if verified else ("uncertain" if self.coverage.get(req) != "fail" else "fail")

    MATERIAL = ("alloc.optimality", "instruction.", "experiment.fits_deadline", "experiment.cost", "metrics.")

    @property
    def verdict(self) -> str:
        sev = {f.severity for f in self.findings if f.verified}
        if "critical" in sev or "major" in sev:
            return "FAIL"
        unverified = any(st == "not_evaluated" and k.startswith(self.MATERIAL) for k, st in self.coverage.items())
        if "minor" in sev or unverified or any(not f.verified for f in self.findings):
            return "WARN"                       # a material requirement the evaluator could not check is never a PASS
        return "PASS"

    def to_dict(self) -> dict:
        return {"case_id": self.case_id, "verdict": self.verdict, "alloc_quality": self.alloc_quality, "coverage": self.coverage,
                "findings": [asdict(f) for f in self.findings], "notes": self.notes}


# ------------------------------------------------------------------------------------------------------------------------------------
# file level
def check_file(path, expected_ids: list) -> dict:
    raw = open(path, "rb").read()
    out = {"findings": [], "rows": {}}
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        out["findings"].append(Finding("file_not_utf8", "critical", "contract.encoding", "file is not UTF-8"))
        return out
    if text.startswith("﻿"):
        out["findings"].append(Finding("file_bom", "minor", "contract.encoding", "UTF-8 byte-order mark present"))
        text = text[1:]
    if "\r\n" in text:
        out["findings"].append(Finding("crlf_line_endings", "critical", "contract.line_endings", "CRLF line endings (LF required)"))
    import csv
    import io
    rdr = csv.reader(io.StringIO(text, newline=""))
    header = next(rdr, None)
    if header != COLUMNS:
        out["findings"].append(Finding("bad_header", "critical", "contract.header", f"header {header} != {COLUMNS}"))
        return out
    seen = {}
    for rec in rdr:
        if not rec:
            continue
        if len(rec) != len(COLUMNS):
            out["findings"].append(Finding("bad_field_count", "critical", "contract.row_shape", f"record with {len(rec)} fields"))
            continue
        row = dict(zip(COLUMNS, rec))
        cid = row["case_id"]
        if cid in seen:
            out["findings"].append(Finding("duplicate_case", "critical", "contract.coverage", f"{cid} appears more than once"))
        seen[cid] = row
    exp = set(expected_ids)
    for cid in sorted(exp - set(seen), key=id_num):
        out["findings"].append(Finding("missing_case", "critical", "contract.coverage", f"{cid} has no row"))
    for cid in sorted(set(seen) - exp, key=id_num):
        out["findings"].append(Finding("unexpected_case", "critical", "contract.coverage", f"{cid} is not a requested case"))
    out["rows"] = seen
    return out


# ------------------------------------------------------------------------------------------------------------------------------------
def _num(x) -> Optional[Fraction]:
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return Fraction(str(x))
    try:
        return Fraction(str(x).strip())
    except (ValueError, ZeroDivisionError):
        return None


def _parse_cols(row: dict, ev: CaseEval) -> Optional[dict]:
    out = {}
    bad = False
    for c in JSON_COLS:
        cell = row.get(c, "")
        if "\n" in cell:
            ev.fail("contract.json", "json_multiline", "critical", f"{c} spans several lines")
        try:
            v = json.loads(cell)
        except (ValueError, TypeError):
            ev.fail("contract.json", "json_invalid", "critical", f"{c} is not valid JSON")
            bad = True
            continue
        if not isinstance(v, list) or any(not isinstance(e, dict) for e in v):
            ev.fail("contract.json", "json_not_array_of_objects", "critical", f"{c} is not an array of objects")
            bad = True
            continue
        if cell.strip() != json.dumps(v, ensure_ascii=False, separators=(",", ":")) and re.search(r"[\[{,:]\s+[\"\[{\d-]", cell):
            ev.fail("contract.json", "json_not_compact", "minor", f"{c} is not compact single-line JSON")
        out[c] = v
    if not bad:
        ev.ok("contract.json")
    return None if bad else out


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _shape(ev: CaseEval, J: dict, row: dict):
    req = "contract.fields"
    for a in J["allocations_json"]:
        if "allocation_usd" in a and not _is_num(a["allocation_usd"]):
            ev.fail(req, "number_as_string", "major", f"allocation_usd {a['allocation_usd']!r} is not a JSON number")
    for m in J["decision_metrics_json"]:
        for part in ("primary", "secondary"):
            v = (m.get(part) or {}).get("value")
            if v is not None and not _is_num(v):
                ev.fail(req, "number_as_string", "major", f"{m.get('ad_variant_id')} {part} value {v!r} is not a JSON number or null")
    for a in J["allocations_json"]:
        if not (isinstance(a.get("ad_variant_id"), str) and isinstance(a.get("scope"), dict) and isinstance(a["scope"].get("scope_id"), str)
                and "allocation_usd" in a):
            ev.fail(req, "allocation_shape", "critical", f"allocation entry missing required fields: {a}")
    for m in J["decision_metrics_json"]:
        p, s = m.get("primary"), m.get("secondary")
        if not (isinstance(m.get("ad_variant_id"), str) and isinstance(m.get("scope"), dict) and isinstance(p, dict) and isinstance(s, dict)):
            ev.fail(req, "metric_shape", "critical", f"metric entry missing ad/scope/primary/secondary: {str(m)[:120]}")
            continue
        for part, keys in ((p, ("name", "value", "unit", "status")), (s, ("name", "value", "unit", "status", "operator", "limit", "meets_limit"))):
            miss = [k for k in keys if k not in part]
            if miss:
                ev.fail(req, "metric_fields_missing", "major", f"{m.get('ad_variant_id')}: missing {miss}")
            if part.get("status") not in STATUSES:
                ev.fail(req, "metric_status_enum", "major", f"{m.get('ad_variant_id')}: status {part.get('status')!r} not a permitted value")
            if part.get("status") == "confirmed" and _num(part.get("value")) is None:
                ev.fail(req, "confirmed_without_value", "major", f"{m.get('ad_variant_id')}: confirmed status with null value")
        if s.get("meets_limit") not in (True, False, None):
            ev.fail(req, "meets_limit_type", "major", "meets_limit must be true, false or null")
    for c in J["comparisons_json"]:
        st = c.get("status")
        if st not in ("analyzed", "proposed"):
            ev.fail(req, "comparison_status", "major", f"comparison status {st!r}")
        for k in ("arms", "varied", "held_fixed"):
            if not isinstance(c.get(k), list) or any(not isinstance(x, str) for x in c.get(k) or []):
                ev.fail(req, "comparison_lists", "major", f"comparison {k} must be a list of strings")
        if st == "analyzed" and not (isinstance(c.get("comparison_id"), str) and isinstance(c.get("finding"), str) and c["finding"].strip()):
            ev.fail(req, "analyzed_fields", "major", "analyzed comparison needs a recorded comparison_id and a finding")
        if st == "proposed" and (c.get("comparison_id") is not None or not isinstance(c.get("decision_rule"), str) or not c["decision_rule"].strip()):
            ev.fail(req, "proposed_fields", "major", "proposed comparison needs comparison_id null and a decision_rule")
    for r in J["creative_recommendations_json"]:
        if not (("ad_variant_id" in r) and isinstance(r.get("element"), str) and isinstance(r.get("proposed_change"), str)):
            ev.fail(req, "creative_shape", "major", f"creative entry missing ad_variant_id/element/proposed_change: {str(r)[:100]}")
    for e in J["evidence_refs_json"]:
        if not (isinstance(e.get("source_id"), str) and isinstance(e.get("detail"), str)):
            ev.fail(req, "evidence_shape", "major", "evidence entry needs source_id and detail strings")
    if _num(row.get("unallocated_budget_usd")) is None:
        ev.fail(req, "unallocated_not_numeric", "critical", f"unallocated_budget_usd {row.get('unallocated_budget_usd')!r}")
    if not row.get("rationale", "").strip():
        ev.fail(req, "empty_rationale", "major", "rationale is empty")
    ev.ok(req)


# ------------------------------------------------------------------------------------------------------------------------------------
def _alloc_map(J: dict) -> dict:
    out = {}
    for a in J["allocations_json"]:
        try:
            k = (a["ad_variant_id"], a["scope"]["scope_id"])
        except (KeyError, TypeError):
            continue
        out[k] = out.get(k, Fraction(0)) + (_num(a.get("allocation_usd")) or Fraction(0))
    return out


def check_allocations(ev: CaseEval, ref: Reference, J: dict, row: dict) -> dict:
    alloc = _alloc_map(J)
    budget = ref.req.budget
    total = sum(alloc.values(), Fraction(0))
    for a in J["allocations_json"]:
        v = _num(a.get("allocation_usd"))
        if v is None or v.denominator != 1:
            ev.fail("alloc.whole_dollars", "non_integer_allocation", "critical", f"allocation {a.get('allocation_usd')!r} is not whole dollars")
        elif v < 0:
            ev.fail("alloc.whole_dollars", "negative_allocation", "critical", f"negative allocation {v}")
    ev.ok("alloc.whole_dollars")
    un = _num(row.get("unallocated_budget_usd"))
    if un is not None:
        if total + un != budget:
            ev.fail("alloc.reconcile", "budget_not_reconciled", "critical", f"allocations {total} + unallocated {un} != budget {budget}")
        elif un < 0 or total > budget:
            ev.fail("alloc.reconcile", "overspend", "critical", f"allocations {total} exceed budget {budget}")
        else:
            ev.ok("alloc.reconcile")
    for k, usd in alloc.items():
        if usd == 0:
            continue
        o = ref.options.get(k)
        if o is None:
            known_ad = k[0] in ref.campaign_ads
            ev.fail("alloc.identifiers", "unknown_option", "critical",
                    f"{k[0]}@{k[1]} is not a delivered option of this case" + ("" if known_ad else " (ad is not a campaign ad of this request)"), evidence=[k[0], k[1]])
            continue
        if not o.eligible:
            ev.fail("alloc.eligibility", "funded_ineligible_scope", "critical", f"{k[0]}@{k[1]} funded in an ineligible scope", evidence=[k[1]])
            continue
        nf = [x for x in o.not_fundable if x != "ineligible_scope"]
        if ref.text.fixed_booking_options:      # a text-defined booking menu replaces historical fundability (projected counts decide); caps and eligibility still apply
            nf = [x for x in nf if x == "cap_zero"]
        crit = {"secondary_fails_limit", "below_min_evidence", "extra_gate_failed", "cap_zero", "primary_pending", "secondary_pending",
                "primary_unavailable", "secondary_unavailable", "extra_gate_pending", "extra_gate_unavailable"}
        for why in nf:
            sev = "critical" if why in crit else "major"
            ev.fail("alloc.fundable", f"funded_{why}", sev, f"{k[0]}@{k[1]} funded although {why.replace('_', ' ')}",
                    evidence=[x for x in o.outcome_reports + o.sec_reports if x])
        if o.block_price is not None:
            if usd != o.block_price:
                if ref.text.partial_blocks_allowed is True and usd < o.block_price:
                    pass
                else:
                    ev.fail("alloc.blocks", "partial_block", "critical", f"{k[0]}@{k[1]} funded {usd} of an indivisible ${o.block_price} block", evidence=o.limit_ids)
        elif o.cap is not None and usd > o.cap:
            ev.fail("alloc.caps", "option_cap_exceeded", "critical", f"{k[0]}@{k[1]} {usd} > cap {o.cap} ({o.cap_source})", evidence=[o.cap_source])
    ev.ok("alloc.identifiers"); ev.ok("alloc.eligibility"); ev.ok("alloc.fundable")
    blocks_used = [k for k in alloc if alloc[k] and k in ref.options and ref.options[k].block_price is not None]
    if any(ref.options[k].block_price is not None for k in ref.options):
        if ref.text.block_max is not None and len(blocks_used) > ref.text.block_max:
            ev.fail("alloc.blocks", "too_many_blocks", "critical", f"{len(blocks_used)} blocks booked, at most {ref.text.block_max} allowed")
        ev.ok("alloc.blocks")
    else:
        ev.na("alloc.blocks")
    # scope caps and shared caps
    for sc, s in ref.scopes.items():
        if s["max_spend_usd"] is not None:
            used = sum((v for k, v in alloc.items() if k[1] == sc), Fraction(0))
            if used > math.floor(money(s["max_spend_usd"])):
                ev.fail("alloc.caps", "scope_cap_exceeded", "critical", f"{sc} funded {used} > scope cap {s['max_spend_usd']}", evidence=[sc])
    for keys, cap, srcd in ref.shared_caps:
        used = sum((v for k, v in alloc.items() if k in keys), Fraction(0))
        if used > cap:
            ev.fail("alloc.shared_caps", "shared_cap_exceeded", "critical", f"shared cap ({srcd}) {cap} exceeded: {used}")
    ev.ok("alloc.caps")
    (ev.ok if ref.text.shared_caps else ev.na)("alloc.shared_caps")
    for fam, s in ref.text.unparsed:
        ev.ne(f"instruction.{fam}", f"evaluator could not read: {s[:80]}")
    return alloc


def check_optimality(ev: CaseEval, ref: Reference, alloc: dict):
    req = "alloc.optimality"
    if ref.text.fixed_booking_options:
        from . import menu as _menu
        region_scope = {s["region"]: sid for sid, s in ref.scopes.items() if s["region"] and s["eligible"]}
        opts = _menu.parse(ref.req.question, region_scope) if ref.req.objective == "max_confirmed_outcomes" else None
        if opts is None:
            ev.alloc_quality = "not_evaluated"
            ev.ne(req, "text-defined booking menu did not match the evaluator's own patterns")
            return
        res = _menu.enumerate_best(opts, ref.req.budget, ref.req.secondary_operator, ref.req.secondary_limit,
                                   {k: o.cap for k, o in ref.options.items()},
                                   {sc: (math.floor(money(s["max_spend_usd"])) if s["max_spend_usd"] is not None else None) for sc, s in ref.scopes.items()},
                                   _menu.market_cap(ref.req.question))
        mine = tuple(sorted((k, int(v)) for k, v in alloc.items() if v))
        if not alloc and not res["feasible"]:
            ev.alloc_quality = "optimal"; ev.ok(req); return
        if mine not in res["feasible"]:
            ev.alloc_quality = "infeasible"
            ev.fail(req, "allocation_matches_no_feasible_menu_selection", "critical",
                    f"the allocation {dict(mine)} is not any feasible combination of the request's fixed bookings (budget, caps, overlaps, rollout/per-market limits); "
                    f"best feasible: {res['labels']}")
            return
        if res["feasible"][mine][0] < res["best"][0]:
            ev.alloc_quality = "suboptimal"
            ev.fail(req, "suboptimal_menu_selection", "major", f"selection projects {res['feasible'][mine][0]} outcomes; best feasible {res['labels']} projects {res['best'][0]}")
            return
        ev.alloc_quality = "optimal"
        ev.ok(req)
        return
    if any(f.requirement in ("alloc.reconcile", "alloc.caps", "alloc.eligibility", "alloc.fundable", "alloc.blocks", "alloc.shared_caps",
                             "alloc.identifiers", "alloc.whole_dollars") and f.verified for f in ev.findings):
        ev.alloc_quality = "infeasible"
        ev.ne(req, "allocation infeasible")
        return
    fund = ref.fundable
    lin = {k: (o.weight, o.cap) for k, o in fund.items() if o.block_price is None and o.weight is not None and o.weight > 0}
    blk = {k: (o.block_price, o.block_value) for k, o in fund.items() if o.block_price is not None and o.block_value is not None and o.block_value > 0}
    groups = [(frozenset(k for k in ref.options if k[1] == sc), math.floor(money(s["max_spend_usd"])))
              for sc, s in ref.scopes.items() if s["max_spend_usd"] is not None]
    groups += [(keys, cap) for keys, cap, _ in ref.shared_caps]
    null_cap = [k for k, (w, c) in lin.items() if c is None]
    if null_cap:
        ref.assumptions.append(f"options without any recorded cap treated as bounded only by the budget: {null_cap}")
    inst = optimum.Instance(ref.req.budget, lin, blk, groups, ref.text.block_max)
    opt = optimum.solve(inst)
    got = optimum.value_of(inst, alloc)
    if got == opt.value:
        ev.alloc_quality = "optimal"
        ev.ok(req)
        return
    gap = opt.value - got
    if gap < 0:
        ev.alloc_quality = "unestablished"
        ev.fail(req, "value_above_bound", "major", f"agent objective {float(got):.4f} exceeds the evaluator bound {float(opt.value):.4f}", verified=False)
        return
    rel = gap / opt.value if opt.value else Fraction(1)
    if opt.integral:
        ev.alloc_quality = "suboptimal"
        alt = {f"{k[0]}@{k[1]}": int(v) for k, v in opt.allocation.items()}
        dep = bool(null_cap) and any(k in null_cap for k in opt.allocation)
        sev = "major" if rel >= Fraction(1, 100) else "minor"
        ev.fail(req, "suboptimal_allocation", sev, f"objective {float(got):.3f} vs achievable {float(opt.value):.3f} ({float(rel) * 100:.1f}% short); "
                f"a feasible better allocation: {alt}", verified=not dep)
    else:
        ev.alloc_quality = "unestablished"
        ev.fail(req, "optimality_unestablished", "uncertain", f"objective {float(got):.3f} below LP bound {float(opt.value):.3f} with a fractional vertex", verified=False)


# ------------------------------------------------------------------------------------------------------------------------------------
def check_metrics(ev: CaseEval, ref: Reference, J: dict, alloc: dict):
    got = {}
    for m in J["decision_metrics_json"]:
        try:
            got[(m["ad_variant_id"], m["scope"]["scope_id"])] = m
        except (KeyError, TypeError):
            continue
    elig = ref.eligible_keys
    for k in sorted(set(got) - set(ref.options)):
        ev.fail("metrics.identifiers", "metric_unknown_option", "critical", f"metrics reported for {k[0]}@{k[1]}, which is not an option of this case")
    ev.ok("metrics.identifiers")
    for k in sorted(elig - set(got)):
        sev = "major" if alloc.get(k) else "minor"
        ev.fail("metrics.listed", "metric_missing_option", sev, f"no metrics for eligible option {k[0]}@{k[1]}" + (" (funded)" if alloc.get(k) else ""))
    for k in sorted((set(got) & set(ref.options)) - elig):
        ev.fail("metrics.listed", "metric_ineligible_listed", "minor", f"metrics listed for ineligible option {k[0]}@{k[1]}")
    ev.ok("metrics.listed")
    R = ref.req
    for k, m in got.items():
        o = ref.options.get(k)
        if o is None:
            continue
        p, s = m.get("primary") or {}, m.get("secondary") or {}
        # primary
        if p.get("name") != R.objective:
            ev.fail("metrics.primary", "primary_name", "major", f"{k[0]}@{k[1]} primary named {p.get('name')!r}, request objective is {R.objective}")
        _cmp_metric(ev, "metrics.primary", k, p, o.primary_status, o.primary_value, "primary", o)
        # secondary
        if s.get("name") != R.secondary_metric:
            ev.fail("metrics.secondary", "secondary_name", "major", f"{k[0]}@{k[1]} secondary named {s.get('name')!r}, request metric is {R.secondary_metric}")
        if s.get("operator") != R.secondary_operator:
            ev.fail("metrics.secondary", "secondary_operator", "critical" if s.get("operator") in ("<=", ">=") else "major",
                    f"{k[0]}@{k[1]} operator {s.get('operator')!r}, request says {R.secondary_operator}")
        if _num(s.get("limit")) != R.secondary_limit:
            ev.fail("metrics.secondary", "secondary_limit", "major", f"{k[0]}@{k[1]} limit {s.get('limit')!r}, request says {R.secondary_limit}")
        _cmp_metric(ev, "metrics.secondary", k, s, o.sec_status, o.sec_value, "secondary", o)
        exp_meets = o.meets if o.sec_status == "confirmed" else None
        if s.get("meets_limit") != exp_meets:
            ev.fail("metrics.threshold", "meets_limit_wrong", "major", f"{k[0]}@{k[1]} meets_limit {s.get('meets_limit')} (evaluator: {exp_meets})",
                    evidence=[x for x in o.sec_reports if x])
    for r in ("metrics.primary", "metrics.secondary", "metrics.threshold"):
        ev.ok(r)


def _cmp_metric(ev, req, k, part, est, evalue, which, o):
    st, v = part.get("status"), part.get("value")
    srcs = [x for x in (o.outcome_reports if which == "primary" else o.sec_reports) if x]
    if st != est:
        if est in ("pending", "unavailable") and st == "confirmed":
            code = "pending_as_confirmed" if est == "pending" else "unavailable_as_confirmed"
            if _num(v) == 0:
                code = "pending_converted_to_zero" if est == "pending" else "undefined_converted_to_zero"
            ev.fail(req, code, "major", f"{k[0]}@{k[1]} {which} reported {st} {v} but the admissible records give {est}", evidence=srcs)
        else:
            ev.fail(req, f"{which}_status_wrong", "major", f"{k[0]}@{k[1]} {which} status {st}, evaluator {est}", evidence=srcs)
        return
    if est != "confirmed":
        if v is not None:
            ev.fail(req, f"{which}_value_not_null", "major" if _num(v) == 0 else "minor", f"{k[0]}@{k[1]} {which} {est} but value {v} (use null)", evidence=srcs)
        return
    nv = _num(v)
    want = r2(evalue)
    if nv is None or want is None:
        ev.fail(req, f"{which}_value_missing", "major", f"{k[0]}@{k[1]} {which} value {v!r}, evaluator {float(want) if want is not None else None}")
    elif nv != want:
        diff = abs(nv - evalue)
        ev.fail(req, f"{which}_value_wrong", "minor" if diff <= Fraction(1, 100) else "major",
                f"{k[0]}@{k[1]} {which} {v} vs evaluator {float(want)} (exact {float(evalue):.6f})", evidence=srcs)


# ------------------------------------------------------------------------------------------------------------------------------------
def check_evidence(ev: CaseEval, src: Sources, ref: Reference, J: dict, trace_ids: Optional[set]):
    seen = set()
    for e in J["evidence_refs_json"]:
        sid = e.get("source_id")
        if not isinstance(sid, str):
            continue
        if sid in seen:
            ev.fail("evidence.unique", "duplicate_evidence", "minor", f"{sid} cited twice")
        seen.add(sid)
        if sid.startswith("arm_"):        # recorded arm ids are valid citations when they belong to a visible comparison of the case
            if not any(sid in arms for arms in ref.comparisons.values()):
                ev.fail("evidence.exists", "unknown_arm_id", "major", f"{sid} is not an arm of any comparison visible for this case", evidence=[sid])
            continue
        rec = src.id_exists(sid)
        if rec is None:
            ev.fail("evidence.exists", "fabricated_evidence_id", "critical", f"{sid} does not exist in the dataset", evidence=[sid])
            continue
        if sid in ref.future_ids:
            ev.fail("evidence.temporal", "future_evidence", "critical", f"{sid} became visible on {ref.future_ids[sid]}, after as_of {ref.req.as_of}", evidence=[sid])
            continue
        if sid in ref.not_yet_effective:
            ev.fail("evidence.temporal", "cites_not_yet_effective_limit", "uncertain",
                    f"{sid} was published by as_of but takes effect {ref.not_yet_effective[sid]}; fine as an announced change, wrong if used as today's cap",
                    verified=False, evidence=[sid])
        if sid not in ref.admissible_ids:
            ev.fail("evidence.ownership", "evidence_other_case", "major", f"{sid} exists but does not belong to this case, its campaign or its peers", evidence=[sid])
            continue
        _relevance(ev, src, ref, sid, rec, e.get("detail") or "")
        if trace_ids is not None and sid not in trace_ids and not sid.startswith(("case_", "campaign_")):
            ev.fail("trace.evidence_retrieved", "cited_not_retrieved", "major", f"{sid} cited but never returned by a retrieval tool in the trace",
                    layer="consistency", evidence=[sid])
    if not J["evidence_refs_json"]:
        ev.fail("evidence.exists", "no_evidence_cited", "major", "evidence_refs_json is empty: no claim is tied to a source")
    for r in ("evidence.exists", "evidence.temporal", "evidence.ownership", "evidence.unique", "evidence.relevance"):
        ev.ok(r)
    if trace_ids is None:
        ev.ne("trace.evidence_retrieved", "no trace supplied")
    else:
        ev.ok("trace.evidence_retrieved")


def _record_option(src: Sources, sid: str, rec: dict) -> Optional[tuple]:
    t, row = rec["table"], rec["row"]
    did = row.get("delivery_id")
    if t in ("outcome_reports", "secondary_reports", "video_segment_metrics") and did:
        d = src.q("delivery_report", "select ad_id, scope_id from delivery_report where delivery_id=?", (did,))
        return (d[0]["ad_id"], d[0]["scope_id"]) if d else None
    if t == "delivery_report":
        return (row["ad_id"], row["scope_id"])
    if t == "ad_limits":
        return (row["ad_id"], row["scope_id"])
    return None


def _relevance(ev: CaseEval, src: Sources, ref: Reference, sid: str, rec: dict, detail: str):
    """A valid id cited for an unrelated claim: the detail names ads/scopes and none of them is the record's own ad or scope."""
    opt = _record_option(src, sid, rec)
    if opt is None:
        return
    ads = set(re.findall(r"\bad_\d+\b", detail))
    scs = set(re.findall(r"\bscope_\d+\b", detail))
    if (ads and opt[0] not in ads) or (scs and opt[1] not in scs):
        ev.fail("evidence.relevance", "evidence_unrelated_claim", "major",
                f"{sid} records {opt[0]}@{opt[1]} but its detail is about {sorted(ads | scs)}", evidence=[sid])


# ------------------------------------------------------------------------------------------------------------------------------------
def _arm_metrics(src: Sources, ref: Reference, dls: list) -> dict:
    spend, oc, sn, sd = Fraction(0), 0, 0, 0
    ok_o = ok_s = True
    for did in dls:
        d = src.q("delivery_report", "select * from delivery_report where delivery_id=?", (did,))
        if not d:
            continue
        spend += money(d[0]["spend_usd"])
        rows = [r for r in src.q("outcome_reports", "select * from outcome_reports where delivery_id=? and event=?", (did, ref.req.success_event))
                if r["reported_on"] <= ref.req.as_of]
        rows.sort(key=lambda r: (r["reported_on"], id_num(r["report_id"])), reverse=True)
        rows = [r for r in rows if not (r["measurement_definition"] and re.search(r"dashboard export|rolling \d+-day", r["measurement_definition"], re.I))]
        if rows and rows[0]["count"] is not None and not (rows[0]["settles_on"] and rows[0]["settles_on"] > ref.req.as_of):
            oc += rows[0]["count"]
        else:
            ok_o = False
        s = [r for r in src.q("secondary_reports", "select * from secondary_reports where delivery_id=? and metric=?", (did, ref.req.secondary_metric))
             if r["reported_on"] <= ref.req.as_of]
        s.sort(key=lambda r: (r["reported_on"], id_num(r["report_id"])), reverse=True)
        if s and s[0]["numerator"] is not None and not (s[0]["settles_on"] and s[0]["settles_on"] > ref.req.as_of):
            sn += s[0]["numerator"]
            sd += s[0]["denominator"]
        else:
            ok_s = False
    vals = {r2(spend)}
    if ok_o:
        vals.add(Fraction(oc))
        if oc:
            vals.add(r2(spend / oc))
        units = {o.unit_value for o in ref.options.values() if o.unit_value is not None}
        vals |= {r2(oc * u - spend) for u in units} | {r2(oc * u) for u in units}
    if ok_s and sd:
        vals |= {r2(Fraction(100 * sn, sd)), Fraction(sn), Fraction(sd)}
    return {"spend": spend, "outcomes": oc if ok_o else None, "sec": Fraction(100 * sn, sd) if ok_s and sd else None, "values": vals}


def isolation_from_records(src: Sources, ref: Reference, cid: str) -> dict:
    """The evaluator's own reading of a recorded comparison: randomisation, arm scope differences and ad catalogue differences."""
    rows = src.q("ab_tests", "select * from ab_tests where comparison_id=?", (cid,))
    method = " ".join(sorted({r["assignment_method"] for r in rows})).lower()
    arms: dict = {}
    for r in rows:
        arms.setdefault(r["arm_id"], []).append(r["delivery_id"])
    sig = {}
    for arm, dls in arms.items():
        ds = [src.q("delivery_report", "select * from delivery_report where delivery_id=?", (d,))[0] for d in dls]
        sc = [src.q("case_scopes", "select * from case_scopes where scope_id=?", (d["scope_id"],))[0] for d in ds]
        ads = [src.q("ads", "select * from ads where ad_id=?", (d["ad_id"],))[0] for d in ds]
        sig[arm] = {"scope": {tuple((s[c] for c in ("country", "region", "audience", "platform", "channel", "device", "os", "language", "age_band"))) for s in sc},
                    "dates": {d["delivery_date"] for d in ds}, "copy": {a["ad_copy"] for a in ads}, "cta": {a["cta"] for a in ads},
                    "media": {a["media_path"] for a in ads}}
    vals = list(sig.values())
    differs = {f for f in ("scope", "dates", "copy", "cta", "media") if len({json.dumps(sorted(map(str, v[f]))) for v in vals}) > 1}
    randomized = "random" in method and "not random" not in method and "non-random" not in method
    changed = rows[0]["changed_element"] if rows else ""
    held = rows[0]["held_fixed"] if rows else ""
    creative_diffs = differs & {"copy", "cta", "media"}
    several = bool(re.search(r"\bboth\b[^.]{0,60}\band\b|\b(?:two|several|multiple) (?:changes|elements)\b|\balso reports\b", changed, re.I))
    if not randomized or "scope" in differs or "dates" in differs:
        verdict = "confounded"
    elif len(creative_diffs) > 1 or several:
        verdict = "whole_ad"
    else:
        verdict = "isolated_candidate"     # one catalogue field differs; whether ONE visual property changed needs the semantic layer
    return {"method": method, "differs": sorted(differs), "verdict": verdict, "changed_element": changed, "held_fixed": held, "arms": arms}


def check_comparisons(ev: CaseEval, src: Sources, ref: Reference, J: dict, alloc: dict, row: dict):
    comps = J["comparisons_json"]
    analyzed = [c for c in comps if c.get("status") == "analyzed"]
    proposed = [c for c in comps if c.get("status") == "proposed"]
    for c in analyzed:
        cid = c.get("comparison_id")
        if not isinstance(cid, str):
            continue
        if cid in ref.future_comparisons:
            ev.fail("comparison.temporal", "future_comparison", "critical", f"{cid} was reported after as_of", evidence=[cid])
            continue
        if src.id_exists(cid) is None:
            ev.fail("comparison.identifiers", "fabricated_comparison", "critical", f"{cid} does not exist", evidence=[cid])
            continue
        if cid not in ref.comparisons:
            ev.fail("comparison.identifiers", "comparison_other_case", "major", f"{cid} does not involve this case's deliveries", evidence=[cid])
            continue
        rec_arms = set(ref.comparisons[cid])
        arms = set(c.get("arms") or [])
        if arms - rec_arms:
            ev.fail("comparison.identifiers", "unknown_arm", "critical", f"{cid}: arms {sorted(arms - rec_arms)} are not recorded arms", evidence=[cid])
        if rec_arms - arms:
            ev.fail("comparison.arms", "missing_arm", "major", f"{cid}: recorded arms {sorted(rec_arms - arms)} not reported", evidence=[cid])
        # numbers in the finding must come from the arms' own records
        allowed = {ref.req.secondary_limit, Fraction(ref.req.budget)}
        for dls in ref.comparisons[cid].values():
            allowed |= _arm_metrics(src, ref, dls)["values"]
        fin = c.get("finding") or ""
        arm_m = [_arm_metrics(src, ref, dls) for dls in ref.comparisons[cid].values()]
        for a in arm_m:
            for b in arm_m:
                for x, y in ((a["outcomes"], b["outcomes"]), (a["spend"], b["spend"])):
                    if x and y and x != y:
                        allowed.add(r2(Fraction(abs(x - y) * 100, y)))
        for t in MONEY.findall(fin):
            v = Fraction(t.replace(",", ""))
            if v not in allowed and r2(v) not in allowed:
                ev.fail("comparison.finding_numbers", "finding_number_unsupported", "major", f"{cid}: '${t}' in the finding does not match the arms' records", evidence=[cid])
        for t in PCT.findall(fin):
            v = Fraction(t)
            if v not in allowed and r2(v) not in allowed and round(v) not in {round(x) for x in allowed}:
                ev.fail("comparison.finding_numbers", "finding_percent_unexplained", "uncertain", f"{cid}: '{t}%' not traceable to the arms' records", verified=False)
        for arm, dls in sorted(ref.comparisons[cid].items()):        # each confirmed arm's primary result must be reported (worked-example convention)
            am = _arm_metrics(src, ref, dls)
            if am["outcomes"] and ref.req.objective == "cost_per_outcome":
                want = r2(am["spend"] / am["outcomes"])
                if not any(Fraction(t.replace(",", "")) in (want,) for t in re.findall(r"\d[\d,]*(?:\.\d+)?", fin)):
                    ev.fail("comparison.finding_numbers", "arm_result_missing", "major", f"{cid}: {arm}'s cost per outcome {float(want):g} is not reported in the finding",
                            evidence=[cid])
        iso = isolation_from_records(src, ref, cid)
        neg = re.compile(r"\b(cannot|can't|does not|doesn't|not|no)\b[^.]{0,30}\b(credit|isolat|attribut|caus)", re.I)
        ELEMENT = re.compile(r"\b(headline|image|photo|video|opening|caption|copy|line|cta|button|offer|element|change|edit|framing|cup|flavou?r|scene|still)\b", re.I)
        EFFECT = re.compile(r"\b(lowered|raised|improved|cut|reduced|increased|drove|made|caused|works|worked|won|winning|is what|responsible|led to|because)\b", re.I)
        sents = re.split(r"(?<=[.!?])\s+", fin)
        credit = any(((CAUSAL.search(snt) or (ELEMENT.search(snt) and EFFECT.search(snt)) or
                       (len(c.get("varied") or []) == 1 and re.search(r"\b(isolat\w*|only (the|one) (element|change)|single change)", snt, re.I))) and not neg.search(snt))
                     for snt in sents)
        disclaim = any(neg.search(snt) or re.search(r"\bas tested\b|\bwhole ad\b|\bboth [\w ]+ (and|changed)", snt, re.I) for snt in sents)
        if iso["verdict"] in ("confounded", "whole_ad") and credit:
            ev.fail("comparison.attribution", "element_credit_without_isolation", "major",
                    f"{cid}: finding credits a single change but the records show {iso['verdict']} ({', '.join(iso['differs']) or iso['method']})", evidence=[cid])
        if iso["verdict"] == "whole_ad" and len(c.get("varied") or []) == 1:
            ev.fail("comparison.attribution", "single_varied_for_multi_change", "minor",
                    f"{cid}: the records show several changes but `varied` lists one", verified=True, evidence=[cid])
        if iso["verdict"] in ("confounded", "whole_ad") and not credit and not disclaim:
            ev.ne("comparison.attribution", f"{cid}: no explicit attribution or disclaimer to check; wording-level check only")
        elif iso["verdict"] == "isolated_candidate":
            ev.ne("comparison.attribution", f"{cid}: one catalogue field differs; whether one VISIBLE property changed needs the semantic layer")
        ev.ok("comparison.attribution")
    for r_ in ("comparison.identifiers", "comparison.arms", "comparison.finding_numbers", "comparison.temporal"):
        (ev.ok if analyzed else ev.na)(r_)                 # never a vacuous pass: nothing analyzed means not applicable
    if ref.text.wants_comparison_review:
        if ref.comparisons and not analyzed:
            ev.fail("instruction.comparison_review", "completed_comparison_omitted", "major",
                    f"the request asks about a completed comparison; {sorted(ref.comparisons)} are visible but none is analyzed")
        else:
            ev.ok("instruction.comparison_review")
    else:
        ev.na("instruction.comparison_review")
    # proposed tests
    conds = [(c, zero_condition_state(src, ref, c["ad"])) for c in ref.text.zero_conditions]
    blocked = [c for c, st in conds if st != "met"]
    if conds:
        if blocked and proposed:
            ev.fail("instruction.condition", "conditional_test_proposed_unmet", "major",
                    f"a test is proposed although the condition on {blocked[0]['ad']} is {dict((c['ad'], s) for c, s in conds)[blocked[0]['ad']]}")
        elif not blocked and not proposed:
            ev.fail("instruction.condition", "conditional_test_missing", "major", "the zero-count condition is met but no test is proposed")
        else:
            ev.ok("instruction.condition")
    else:
        ev.na("instruction.condition")
    if ref.text.wants_test and not conds:
        if not proposed:
            ev.fail("instruction.test", "requested_test_missing", "major", "the request asks for a test proposal and none is given")
        else:
            ev.ok("instruction.test")
    elif not ref.text.wants_test and not conds:
        if ref.text.mentions_test:
            ev.ne("instruction.test", "the request names a test or readout the evaluator's reader could not classify")
        else:
            ev.na("instruction.test")
    rollout = sum(alloc.values(), Fraction(0))
    available = ref.req.budget - rollout
    for c in proposed:
        rule = c.get("decision_rule") or ""
        hf = [h for h in (c.get("held_fixed") or []) if not re.fullmatch(r"\s*(nothing|none|n/?a|-)\s*", h, re.I)]
        if not (len(c.get("arms") or []) >= 2 and c.get("varied") and hf):
            ev.fail("experiment.design", "test_design_incomplete", "major", "proposed test needs two arms, what varies and what is held fixed")
        if len(c.get("varied") or []) > 1:
            ev.fail("experiment.design", "test_varies_several", "minor", f"proposed test varies {len(c['varied'])} things")
        lim = f"{float(ref.req.secondary_limit):g}"
        if lim not in rule.replace(".0%", "%") or not re.search(r"\b(cost|cheaper|outcomes?|orders?|value|installs?|first|qualif\w*|conversions?|completions?|lower|falls?|rises?|more|higher|per|attended|confirmed)\b", rule, re.I):
            ev.fail("experiment.decision_rule", "decision_rule_not_actionable", "major",
                    f"decision rule does not state both the primary result and the {lim}% secondary limit: {rule[:120]!r}")
        for arm in c.get("arms") or []:
            if len(arm.split()) > 16:
                ev.fail("experiment.design", "arm_name_not_short", "minor", f"arm name is not short: {arm[:60]!r}…")
        # cost and budget
        t = ref.text
        if t.per_arm_usd is not None:
            want = t.arms * t.per_arm_usd + (t.one_time_fee_usd or 0)
            est = _num(c.get("estimated_cost_usd"))
            if est is None:
                ev.fail("experiment.cost", "test_cost_missing", "major", f"request gives test prices; estimated_cost_usd missing (expected {want})")
            elif est != want:
                ev.fail("experiment.cost", "test_cost_wrong", "major", f"estimated_cost_usd {est} != {t.arms} arms x {t.per_arm_usd} + fees {t.one_time_fee_usd or 0} = {want}")
            av = _num(c.get("available_for_test_usd"))
            if av is None:
                ev.fail("experiment.available", "available_missing", "major", f"available_for_test_usd missing (expected {available})")
            elif av != available:
                ev.fail("experiment.available", "available_wrong", "major", f"available_for_test_usd {av} != budget - rollout = {available}")
            fb = c.get("fits_budget")
            if fb is None:
                ev.fail("experiment.fits_budget", "fits_budget_missing", "major", "fits_budget missing although prices are given")
            elif fb != (want <= available):
                ev.fail("experiment.fits_budget", "fits_budget_wrong", "major", f"fits_budget {fb}; cost {want} vs available {available}")
            for r in ("experiment.cost", "experiment.available", "experiment.fits_budget"):
                ev.ok(r)
        elif t.uses_signed_test_terms:
            for r in ("experiment.cost", "experiment.available", "experiment.fits_budget"):
                ev.ne(r, "prices are in signed test terms; checked only for internal consistency")
            est, av, fb = _num(c.get("estimated_cost_usd")), _num(c.get("available_for_test_usd")), c.get("fits_budget")
            if av is not None and av != available:
                ev.fail("experiment.available", "available_wrong", "major", f"available_for_test_usd {av} != budget - rollout = {available}")
            if est is not None and av is not None and fb is not None and fb != (est <= av):
                ev.fail("experiment.fits_budget", "fits_budget_inconsistent", "major", f"fits_budget {fb} contradicts cost {est} vs available {av}")
        else:
            for r in ("experiment.cost", "experiment.available", "experiment.fits_budget"):
                ev.na(r)
        _check_deadline(ev, src, ref, c)
    if proposed:
        for r in ("experiment.design", "experiment.decision_rule"):
            ev.ok(r)
    else:
        for r in ("experiment.design", "experiment.decision_rule", "experiment.cost", "experiment.available", "experiment.fits_budget", "experiment.fits_deadline"):
            ev.na(r)


SLOT = re.compile(r"(?:must book|takes|needs?)\s+(\d+)[^.]*?(?:per arm)?[^.]*?(\d+)\s+available per arm[^.]*?(\d+)\s+(?:assigned )?per arm (?:per|each) day|"
                  r"room to assign (\d+) per arm each day", re.I)


def _slots(reason: str, year: int) -> list:
    """Parse signed test-slot terms: [(need_per_arm, available_per_arm, per_day, start_date, review_days)]. Empty when not parseable."""
    low = reason.lower()
    start = None
    m = re.search(r"(?:test slot is|start)\s+((?:" + "|".join(["january", "february", "march", "april", "may", "june", "july", "august", "september",
                                                                  "october", "november", "december"]) + r")\s+\d{1,2})", low)
    if m:
        from .textreader import _date
        start = _date(m.group(1), year)
    m = re.search(r"allow (\w+) (?:more )?days? after delivery", low)
    review = (WORDNUM.get(m.group(1)) or (int(m.group(1)) if m and m.group(1).isdigit() else None)) if m else None
    out = []
    parts = re.split(r"(?<=\.)\s+(?=[A-Z][a-z]+ costs)", reason)
    for p in parts:
        need = re.search(r"(?:must book|takes|needs?)\s+(\d+)", p)
        avail = re.search(r"(\d+)\s+(?:available|approved unique users) per arm|has (\d+) (?:approved unique users )?(?:available )?per arm", p)
        day = re.search(r"(\d+)\s+(?:assigned )?per arm (?:per|each) day|assign (\d+) per arm each day|deliver[s]? (\d+) per arm per day", p)
        if need and avail and day:
            out.append((int(need.group(1)), int(next(g for g in avail.groups() if g)), int(next(g for g in day.groups() if g)), start, review))
    return out


def _check_deadline(ev: CaseEval, src: Sources, ref: Reference, c: dict):
    req = "experiment.fits_deadline"
    if ref.text.result_by is None:
        if "fits_deadline" in c:      # the reader may have missed the date: never penalise a plausible field as verified
            ev.fail(req, "fits_deadline_without_parsed_deadline", "uncertain", "fits_deadline given but the evaluator found no result date", verified=False)
        if ref.text.result_by_unresolved or ref.text.mentions_test:
            ev.ne(req, "a result date is referenced but not stated in the request")
        else:
            ev.na(req)
        return
    if "fits_deadline" not in c:
        ev.fail(req, "fits_deadline_missing", "major", f"the request needs a result by {ref.text.result_by}; fits_deadline missing")
        return
    slots = []
    for (ad, sc), o in ref.options.items():
        for lid in o.limit_ids:
            pass
    for sc in ref.scopes:
        for r in src.q("ad_limits", "select * from ad_limits where scope_id=? and reported_on<=? and effective_on<=?", (sc, ref.req.as_of, ref.req.as_of)):
            if re.search(r"provisional|too late|supersed", r["reason"], re.I):
                continue
            slots += _slots(r["reason"], ref.as_of.year)
    slots = [s for s in slots if s[3] is not None and s[4] is not None]
    if not slots:
        ev.ne(req, "no parseable signed timing terms")
        return
    feas = []
    for need, avail, day, start, review in slots:
        if avail < need:
            continue
        done = start + timedelta(days=math.ceil(need / day) + review)
        feas.append(done <= ref.text.result_by)
    want = any(feas)
    if c["fits_deadline"] != want:
        ev.fail(req, "fits_deadline_wrong", "major", f"fits_deadline {c['fits_deadline']}; evaluator: delivery + review days give {'a' if want else 'no'} result by {ref.text.result_by}")
    else:
        ev.ok(req)


# ------------------------------------------------------------------------------------------------------------------------------------
def _video_duration_ms(path) -> Optional[int]:
    try:
        import cv2
    except ImportError:
        return None
    cap = cv2.VideoCapture(str(path))
    try:
        n, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
        return int(n / fps * 1000) if n and fps else None
    finally:
        cap.release()


def _ts_range(ref_text: str) -> Optional[tuple]:
    if not re.fullmatch(r"\s*\d{1,2}:\d{2}(?:\.\d{1,3})?(?:\s*[-\u2013\u2014]\s*\d{1,2}:\d{2}(?:\.\d{1,3})?)?\s*", ref_text or ""):
        return None                       # a clock time inside a described image detail ("lock screen showing 12:45") is not a video timestamp
    ts = TS.findall(ref_text or "")
    if not ts:
        return None
    ms = [int(m) * 60000 + int(s) * 1000 + int((f or "0").ljust(3, "0")) for m, s, f in ts]
    return (min(ms), max(ms))


def check_creative(ev: CaseEval, src: Sources, ref: Reference, J: dict, stages: Optional[dict]):
    recs = J["creative_recommendations_json"]
    cited = {e.get("source_id") for e in J["evidence_refs_json"]}
    observed = ((stages.get("stages") or {}).get("creative") or {}).get("observations") if stages else None
    for r in recs:
        ad = r.get("ad_variant_id")
        if ad is None:
            continue
        if ad not in ref.campaign_ads and ad not in ref.peer_ads:
            ev.fail("creative.identity", "creative_unknown_ad", "critical", f"creative recommendation names {ad}, not an ad of this campaign or its peers")
            continue
        row = src.q("ads", "select * from ads where ad_id=?", (ad,))[0]
        refx = r.get("reference")
        if refx:
            rng = _ts_range(refx)
            path = src.dir / row["media_path"] if row["media_path"] else None
            if rng is not None:
                if not (path and str(path).lower().endswith((".mp4", ".mov", ".webm"))):
                    ev.fail("creative.reference", "timestamp_on_non_video", "major", f"{ad}: timestamp reference '{refx}' but the ad has no video")
                else:
                    dur = _video_duration_ms(path)
                    if dur is not None and rng[1] > dur + 50:
                        ev.fail("creative.timestamp", "timestamp_beyond_duration", "major", f"{ad}: reference {refx} beyond the {dur / 1000:.2f}s video")
                    elif dur is None:
                        ev.ne("creative.timestamp", "video duration unreadable")
                    if observed is not None:
                        frames = [it["actual_ms"] for o in observed.get(ad, []) if o.get("status") == "ok" for it in o.get("items", [])]
                        if not frames:
                            ev.fail("creative.inspected", "video_reference_uninspected", "major", f"{ad}: timestamp cited but the trace has no inspected frames", layer="consistency")
                        elif not any(rng[0] - 1000 <= f <= rng[1] + 1000 for f in frames):
                            ev.fail("creative.inspected", "video_reference_outside_inspection", "major",
                                    f"{ad}: reference {refx} lies outside every inspected frame ({sorted(frames)} ms)", layer="consistency")
                    else:
                        ev.ne("creative.inspected", "no stage trace supplied")
            elif re.search(r"[\"“'‘]", refx) or len(refx.split()) >= 4:
                copy = " ".join(x for x in (row["ad_copy"], row["cta"]) if x)
                q = re.sub(r"^[\"“'‘]+|[\"”'’.]+$", "", refx.strip())
                norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[‘’“”\"']", "'", s)).lower().strip(" .")
                if norm(q) and norm(q) in norm(copy):
                    pass
                elif not (path and path.suffix):
                    ev.fail("creative.grounding", "invented_copy_detail", "major", f"{ad}: reference '{refx[:80]}' is not in the ad's copy or CTA and the ad has no media")
                elif observed is not None:
                    obs_text = json.dumps(observed.get(ad, []), ensure_ascii=False).lower()
                    words = [w for w in re.findall(r"[a-z]{4,}", q.lower())]
                    hit = sum(w in obs_text or w in copy.lower() for w in words)
                    if words and hit / len(words) < 0.5:
                        ev.fail("creative.grounding", "detail_not_observed", "major",
                                f"{ad}: reference '{refx[:80]}' is in neither the copy nor the recorded observation of the media", layer="consistency")
                else:
                    ev.ne("creative.grounding", "image detail needs the observation trace or the semantic layer")
        if not (cited & ({ad} | set(ref.admissible_ids))):
            ev.fail("creative.evidence", "creative_without_citation", "minor", f"{ad}: creative recommendation with no admissible evidence cited")
    refs_ = [r for r in recs if r.get("reference")]
    ts_ = [r for r in refs_ if _ts_range(r["reference"])]
    for rq, has in (("creative.identity", recs), ("creative.evidence", recs), ("creative.reference", refs_), ("creative.grounding", [r for r in refs_ if r not in ts_]),
                    ("creative.timestamp", ts_), ("creative.inspected", ts_)):
        (ev.ok if has else ev.na)(rq)
    if ref.text.wants_new_creative:
        ev.ne("instruction.new_creative_brief", "scene, copy and CTA of a new-creative brief need the semantic layer")
    if ref.text.video_window:
        ev.ne("instruction.video_window", "window bounds of the played portion are not checked deterministically")
    if ref.text.defer_if_pending:
        ev.ok("instruction.defer_if_pending") if not any(f.code in ("funded_secondary_pending", "funded_primary_pending") for f in ev.findings) else None
    if ref.text.wants_creative_citation:
        if not recs and not any(_ts_range(c.get("finding", "")) for c in J["comparisons_json"]):
            ev.fail("instruction.creative_citation", "creative_citation_missing", "major", "the request asks to cite a timestamp, image detail or line of copy; none is given")
        else:
            ev.ok("instruction.creative_citation")
    else:
        ev.na("instruction.creative_citation")


# ------------------------------------------------------------------------------------------------------------------------------------
def peer_comparable(src: Sources, ref: Reference, delivery_id: str) -> Optional[bool]:
    d = src.q("delivery_report", "select * from delivery_report where delivery_id=?", (delivery_id,))
    if not d:
        return None
    sc = src.q("case_scopes", "select * from case_scopes where scope_id=?", (d[0]["scope_id"],))[0]
    elig = [s for s in ref.scopes.values() if s["eligible"]]
    same_market = any(all(s[f] == sc[f] for f in ("country", "region", "audience", "platform", "channel")) for s in elig)
    ev_rows = src.q("outcome_reports", "select 1 from outcome_reports where delivery_id=? and event=? and reported_on<=?", (delivery_id, ref.req.success_event, ref.req.as_of))
    cdates = [date.fromisoformat(src.q("delivery_report", "select delivery_date from delivery_report where delivery_id=?", (x,))[0]["delivery_date"])
              for o in ref.options.values() for x in o.deliveries]
    near = bool(cdates) and min(abs((date.fromisoformat(d[0]["delivery_date"]) - c).days) for c in cdates) <= 21
    return same_market and bool(ev_rows) and near


def check_peers(ev: CaseEval, src: Sources, ref: Reference, J: dict, row: dict):
    peer_dl = {}
    for e in J["evidence_refs_json"]:
        sid = e.get("source_id") or ""
        rec = src.id_exists(sid) if sid.startswith("delivery_") else None
        if rec and rec["row"]["ad_id"] in ref.peer_ads:
            peer_dl[sid] = e.get("detail") or ""
    if not peer_dl:
        (ev.na if not ref.text.mentions_peer else lambda r: ev.ne(r, "peers are mentioned but none is cited; nothing to check"))("comparison.peer_benchmark")
        return
    text = (row.get("rationale") or "") + " " + " ".join(peer_dl.values())
    claims = re.search(r"\bbenchmark\b|\bcompared with the peer\b|\bpeer (?:beat|outperform|cost)", text, re.I) and not re.search(
        r"\b(not|cannot|can't|isn't|no) (?:a )?(?:fair |valid )?benchmark|cannot set a fair benchmark|not comparable|context only", text, re.I)
    if claims and any(peer_comparable(src, ref, d) is False for d in peer_dl):
        ev.fail("comparison.peer_benchmark", "incomparable_peer_benchmark", "major",
                "a peer result is used as a benchmark although its market/audience/placement or window differs from the client's eligible scopes", evidence=list(peer_dl))
    else:
        ev.ok("comparison.peer_benchmark")


def check_rationale(ev: CaseEval, ref: Reference, J: dict, row: dict, alloc: dict):
    text = row.get("rationale") or ""
    allowed = {Fraction(ref.req.budget), ref.req.secondary_limit}
    un = _num(row.get("unallocated_budget_usd"))
    if un is not None:
        allowed.add(un)
    allowed |= set(alloc.values())
    allowed.add(sum(alloc.values(), Fraction(0)))
    for m in J["decision_metrics_json"]:
        for part in (m.get("primary") or {}, m.get("secondary") or {}):
            v = _num(part.get("value"))
            if v is not None:
                allowed.add(v)
    for o in ref.options.values():
        for v in (o.primary_value, o.sec_value, o.spend):
            if v is not None:
                allowed |= {r2(v), v}
        if o.outcomes is not None:
            allowed.add(Fraction(o.outcomes))
        if o.cap is not None:
            allowed.add(Fraction(o.cap))
        if o.block_price is not None:
            allowed.add(Fraction(o.block_price))
    for c in J["comparisons_json"]:
        for k in ("estimated_cost_usd", "available_for_test_usd"):
            v = _num(c.get(k))
            if v is not None:
                allowed.add(v)
    unexplained = [f"${t}" for t in MONEY.findall(text) if Fraction(t.replace(",", "")) not in allowed and r2(Fraction(t.replace(",", ""))) not in allowed]
    unexplained += [f"{t}%" for t in PCT.findall(text) if Fraction(t) not in allowed and r2(Fraction(t)) not in allowed]
    if unexplained:     # derived figures (sums, differences, per-$100 rates, what-ifs) are legitimate: the semantic layer adjudicates them
        ev.fail("rationale.numbers", "rationale_number_unexplained", "uncertain", f"rationale figures not traceable to an output or record value: {unexplained[:4]}",
                verified=False)
    # explicit contradictions of the numerical output are verified failures: a sentence about the unspent money naming a dollar amount
    # that is neither the unallocated balance nor any other output/record value
    if un is not None:
        UNSPENT = re.compile(r"unallocated|unspent|unused|held back|hold back|left over|leftover|remain(?:s|ing)?|in reserve|stays (?:open|free)|not (?:be )?spent", re.I)
        about_balance = {un, Fraction(ref.req.budget), sum(alloc.values(), Fraction(0))} | set(alloc.values()) | \
                        {_num(c.get(k)) for c in J["comparisons_json"] for k in ("estimated_cost_usd", "available_for_test_usd") if _num(c.get(k)) is not None} | \
                        {Fraction(o.cap) for o in ref.options.values() if o.cap is not None} | {Fraction(o.block_price) for o in ref.options.values() if o.block_price}
        for snt in re.split(r"(?<=[.!?])\s+", text):
            if UNSPENT.search(snt):
                for t in MONEY.findall(snt):
                    v = Fraction(t.replace(",", ""))
                    if v.denominator == 1 and v not in about_balance:       # unspent money is whole dollars; a decimal is a metric value (e.g. $6.10 per outcome)
                        ev.fail("rationale.numbers", "rationale_unallocated_contradicts", "major", f"rationale says ${v} in a sentence about unspent money; the row has {un}")
    total = sum(alloc.values(), Fraction(0))
    ev.ok("rationale.numbers")
    for i in set(ID.findall(text)):
        if i.startswith("arm_"):
            continue
        if i not in ref.admissible_ids:
            ev.fail("rationale.identifiers", "rationale_unknown_id", "major" if i not in ref.future_ids else "critical",
                    f"rationale names {i}, which is not admissible evidence for this case")
    ev.ok("rationale.identifiers")
    if un and un > 0 and not re.search(r"unallocated|unspent|left|remain|held back|hold|not (be )?spent|reserve|wait|late|pending|cap|limit|miss|fail", text, re.I):
        ev.fail("rationale.unallocated", "unallocated_not_explained", "uncertain", f"${un} unallocated; no explanation recognised", verified=False)
    else:
        ev.ok("rationale.unallocated")
    # a funded option's amount stated in the rationale must match its allocation
    for (ad, sc), usd in alloc.items():
        pat = re.escape(ad) + r"(?:\s+in\s+[\w\- ]{1,30}?)?(?:\s*\(?" + re.escape(sc) + r"\)?)?\s+(?:gets|receives|is allocated|is funded with|takes)\s+\$(\d[\d,]*)"
        for m in re.finditer(pat, text):
            v = Fraction(m.group(1).replace(",", ""))
            if v not in {u for (a2, _), u in alloc.items() if a2 == ad}:
                ev.fail("rationale.consistency", "rationale_allocation_mismatch", "major", f"rationale gives {ad} ${v}; allocations for {ad} are "
                        f"{sorted(int(u) for (a2, _), u in alloc.items() if a2 == ad)}")
    ev.ok("rationale.consistency")


# ------------------------------------------------------------------------------------------------------------------------------------
def check_trace(ev: CaseEval, stages: Optional[dict], wants_test: bool = True):
    """Cross-component: the execution record must support the completion state it claims."""
    if stages is None:
        for r in ("trace.status", "trace.stages"):
            ev.ne(r, "no stage trace supplied")
        return
    st = stages.get("status")
    fails = stages.get("failures") or []
    stg = stages.get("stages") or {}
    syn = stg.get("synthesis") or {}
    issues = []
    if fails:
        issues.append(f"{len(fails)} stage failure(s): {sorted({str(f.get('stage')) for f in fails})}")
    if syn.get("method") == "template":
        issues.append("rationale fell back to the template")
    if stages.get("validation"):
        issues.append(f"assembly validation errors: {stages['validation'][:2]}")
    for c in stg.get("comparisons") or []:
        if "model stage not completed" in json.dumps(c.get("reasons", "")) or c.get("verdict") == "unavailable":
            issues.append(f"comparison {c.get('comparison_id')} has no model facts")
    exp = stg.get("experiment") or {}
    if wants_test and exp.get("skipped") and "no experiment requested" not in str(exp.get("skipped")) and "condition" not in str(exp.get("skipped")):
        issues.append(f"experiment stage skipped: {exp.get('skipped')}")
    if st in ("completed", "recovered") and issues:
        ev.fail("trace.status", "completed_despite_stage_failure", "major", f"marked {st} although " + "; ".join(issues), layer="consistency")
    elif st in ("degraded", "failed", "retryable"):
        ev.fail("trace.status", f"run_status_{st}", "major" if st != "degraded" else "minor", f"execution status is {st}: " + ("; ".join(issues) or "no detail"),
                layer="consistency")
    ev.ok("trace.status")
    ev.ok("trace.stages")
