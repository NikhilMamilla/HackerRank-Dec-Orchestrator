"""Typed DecisionSpec: authoritative fields come from request records; semantic fields come from schema-constrained
LLM extraction, each carrying a verbatim quote that is validated against the request text.

Provenance classes per field: A = authoritative record value (never written by the LLM); S = semantic (LLM, quoted);
X = cross-validated against records; D = default policy applied by code. Unsupported items are rejected, not repaired.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Optional

from .data import parse_date
from .errors import SchemaViolationError
from .models import Request

TASKS = ["allocation", "forecast", "attribution", "peer_comparison", "conditional_test", "review_completed_comparison",
         "propose_test", "creative_inspection", "language_check", "other"]
BASIS = ["explicit", "inferred"]
# Fields that cannot change the allocation (cross-checks of authoritative columns, or inputs of later pipeline stages). A rejected
# item here stays visible in spec.rejected but is not an unresolved decision error and does not trigger the resolver.
NON_MATERIAL = {"required_window_days", "stated_budget", "stated_secondary", "comparison_objective", "test", "test.result_needed_by", "test.per_arm_usd", "test.one_time_fees_usd", "creative_targets", "reference_delivery"}


def _n(s: str) -> str:
    s = (s or "").replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", s).strip().casefold()


def quote_ok(quote: Optional[str], text: str) -> bool:
    q = _n(quote or "")
    return bool(q) and q in _n(text)


def date_in_text(d, text: str) -> bool:
    """A resolved date must literally appear in its quote, as ISO or as a month-name date."""
    if d is None:
        return True
    t = (text or "").lower()
    mon = d.strftime("%B").lower()
    return d.isoformat() in t or bool(re.search(rf"\b{mon}\s+0?{d.day}\b|\b0?{d.day}\s+{mon}\b|\b{mon[:3]}\.?\s+0?{d.day}\b", t))


def nearest_amount_to(token: str, quote: str):
    """The dollar/number literal closest (by characters) to `token` in the quote, or None. Guards swapped ad<->amount pairings."""
    pos = [m.start() for m in re.finditer(re.escape(token), quote)]
    nums = [(m.start(), Decimal(m.group().lstrip("$").replace(",", ""))) for m in re.finditer(r"\$\s?\d[\d,]*(?:\.\d+)?", quote)]
    if not pos or not nums:
        return None
    return min(nums, key=lambda n: min(abs(n[0] - p) for p in pos))[1]


def amount_paired_with_ad(amount, ad: str, quote: str) -> bool:
    """'$X per unit for <ad A> and $Y for <ad B>' pairs $X with ad A (the amount precedes its ad, with no other amount or ad id between) and $Y with ad B;
    '<ad>: $X' / '<ad> is $X' pair in the other direction. A claimed amount that matches neither pattern for this ad is a swap."""
    d = Decimal(str(amount))
    pat = rf"{int(d)}(?:\.0+)?" if d == d.to_integral_value() else re.escape(format(d, "f").rstrip("0")) + "0*"
    amt_re = rf"\$\s?{pat}(?!\d)"
    for m in re.finditer(amt_re, quote):
        nxt = re.search(r"ad_\d+", quote[m.end():])
        gap = quote[m.end(): m.end() + nxt.start()] if nxt else ""
        if nxt and nxt.group(0) == ad and "$" not in gap and len(gap) <= 70:
            return True
    return bool(re.search(rf"{re.escape(ad)}\s*(?::|=|\(|\bis\b|\bat\b|\bcosts?\b)\s*{amt_re}", quote))


_GENERIC = {"rate", "day", "days", "seven", "three", "percent", "pct", "the", "of", "and", "7", "3"}


def window_ties_to_secondary(quote: str, metric: str) -> bool:
    """A 'within N days' phrase gates the secondary metric only when the quote names that metric (not e.g. the counting window)."""
    toks = {t for t in re.split(r"[^a-z]+", (metric or "").lower()) if t and t not in _GENERIC}
    q = (quote or "").lower()
    hits = sum(1 for t in toks if re.search(rf"\b{re.escape(t)}", q))
    return hits >= min(len(toks), 2)             # a counting-rule phrase that merely shares one word ("transfers") with the metric is not a secondary window


_WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve fourteen".split())}
_WORDS["fourteen"] = 14


def amount_in_quote(amount, quote: str) -> bool:
    """The numeric value must literally appear in its quote, as digits or a number word (guards invented numbers)."""
    nums = {Decimal(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", quote or "")}
    nums |= {Decimal(_WORDS[w]) for w in re.findall(r"[a-z]+", (quote or "").lower()) if w in _WORDS}
    try:
        return Decimal(str(amount)) in nums
    except Exception:
        return False


# ---- extraction contract (strict JSON schema) ---------------------------------------------------
def _obj(props: dict, nullable=False):
    return {"type": ["object", "null"] if nullable else "object", "properties": props, "required": list(props), "additionalProperties": False}


S, N, I, B = {"type": "string"}, {"type": ["number", "null"]}, {"type": ["integer", "null"]}, {"type": "boolean"}
NS = {"type": ["string", "null"]}
Q = {"type": "string", "minLength": 1}
EXTRACTION_SCHEMA = _obj({
    "tasks": {"type": "array", "maxItems": 4, "items": {"type": "string", "enum": TASKS}},
    "counting_rule": _obj({"quote": Q}, True),
    "stated_budget": _obj({"amount_usd": {"type": "number"}, "quote": Q}, True),
    "stated_secondary": _obj({"operator": {"type": "string", "enum": ["<=", ">="]}, "limit_pct": {"type": "number"}, "quote": Q}, True),
    "required_window_days": _obj({"days": {"type": "integer"}, "quote": Q}, True),
    "shared_caps": {"type": "array", "maxItems": 4, "items": _obj({
        "ads": {"type": "array", "maxItems": 8, "items": S},
        "versions": {"type": "array", "maxItems": 6, "items": _obj({"amount_usd": {"type": "number"}, "effective_on": NS, "quote": Q})},
        "basis": {"type": "string", "enum": BASIS}})},
    "unit_values": {"type": "array", "maxItems": 6, "items": _obj({"ad_id": NS, "amount_usd": {"type": "number"}, "effective_on": NS, "per": S, "quote": Q,
                                                    "basis": {"type": "string", "enum": BASIS}})},
    "min_evidence": _obj({"min_confirmed_outcomes": {"type": "integer"}, "applies_to": {"type": "string", "enum": ["unproven", "all"]}, "quote": Q,
                          "basis": {"type": "string", "enum": BASIS}}, True),
    "block_rule": _obj({"max_blocks": I, "partial_allowed": B, "quote": Q}, True),
    "room_instruction": _obj({"fill_supported_room": B, "quote": Q}, True),
    "booking_menu": _obj({
        "options": {"type": "array", "maxItems": 6, "items": _obj({
            "label": S, "quote": Q,
            "parts": {"type": "array", "maxItems": 4, "items": _obj({"ad_id": S, "scope_id": S, "usd": {"type": "number"}, "outcomes": {"type": "integer"},
                                                                    "denominator": {"type": "integer"}, "numerator": {"type": "integer"}, "quote": Q})}})},
        "buy_each_at_most_once": B, "partial_allowed": B,
        "overlapping": {"type": "array", "maxItems": 6, "items": _obj({"first": S, "second": S, "quote": Q})},
        "per_market_secondary": _obj({"operator": {"type": "string", "enum": ["<=", ">="]}, "limit_pct": {"type": "number"}, "quote": Q}, True),
        "quote": Q}, True),
    "extra_gates": {"type": "array", "maxItems": 3, "items": _obj({"metric_words": S, "requirement": {"type": "string", "enum": ["zero", "at_most_pct", "at_least_pct"]},
                                                     "value": N, "quote": Q})},
    "conditions": {"type": "array", "maxItems": 4, "items": _obj({"kind": {"type": "string", "enum": ["settled_count_is_zero", "other"]}, "target_ad": NS,
                                                   "consequence": {"type": "string", "enum": ["propose_test", "fund", "hold", "other"]}, "quote": Q})},
    "test": _obj({"arms": I, "per_arm_usd": N, "one_time_fees_usd": N, "result_needed_by": NS, "varied_element": NS,
                  "held_fixed": {"type": "array", "maxItems": 6, "items": S}, "price_quote": NS, "quote": Q}, True),
    "creative_targets": {"type": "array", "maxItems": 6, "items": _obj({"ad_id": NS, "element": {"type": "string", "enum": ["video_opening", "video_window", "image", "copy", "cta", "other"]},
                                                         "window_start_s": N, "window_end_s": N, "quote": Q})},
    "reference_delivery": _obj({"delivery_id": S, "quote": Q}, True),
    "comparison_objective": _obj({"text": S, "quote": Q}, True),
    "ambiguities": {"type": "array", "maxItems": 5, "items": _obj({"field": S, "description": S, "quote": NS})},
})


@dataclass(frozen=True)
class CapVersion:
    amount: int
    effective_on: Optional[date]
    quote: str


@dataclass(frozen=True)
class SharedCap:
    ads: tuple
    versions: tuple
    basis: str


@dataclass(frozen=True)
class UnitValueText:
    ad_id: Optional[str]
    amount: Decimal
    effective_on: Optional[date]
    per: str
    quote: str
    basis: str


@dataclass(frozen=True)
class MinEvidence:
    n: int
    applies_to: str
    quote: str
    basis: str


@dataclass(frozen=True)
class BlockRule:
    max_blocks: Optional[int]
    partial_allowed: bool
    quote: str


@dataclass(frozen=True)
class MenuPart:
    ad_id: str
    scope_id: str
    usd: int
    outcomes: int
    denominator: int                 # e.g. installs
    numerator: int                   # e.g. expected uninstalls


@dataclass(frozen=True)
class MenuOption:
    label: str
    parts: tuple
    quote: str


@dataclass(frozen=True)
class BookingMenu:
    """A menu of fixed bookings defined in the request text (not in the databases). Options are bought whole (no proration)."""
    options: tuple
    at_most_once: bool
    overlaps: frozenset              # frozenset of frozenset({label, label}): pairs that cannot be bought together
    market_op: Optional[str]
    market_limit: Optional[Decimal]
    quote: str


@dataclass(frozen=True)
class Condition:
    kind: str
    target_ad: Optional[str]
    consequence: str
    quote: str


@dataclass
class DecisionSpec:
    request: Request                                     # A: authoritative, copied from records
    tasks: tuple = ()
    counting_rule: Optional[str] = None
    required_window_days: Optional[int] = None
    shared_caps: tuple = ()
    unit_values: tuple = ()
    min_evidence: Optional[MinEvidence] = None
    block_rule: Optional[BlockRule] = None
    fill_supported_room: Optional[bool] = None
    conditions: tuple = ()
    booking_menu: Optional[BookingMenu] = None
    extra_gates: tuple = ()                # additional pass/fail checks on OTHER secondary metrics ('require zero X in the separate review')
    test: Optional[dict] = None
    creative_targets: tuple = ()
    reference_delivery: Optional[str] = None
    comparison_objective: Optional[str] = None
    ambiguities: list = field(default_factory=list)      # unresolved: {field, description, policy}
    conflicts: list = field(default_factory=list)        # text vs record: {field, text, record, used, rule}
    rejected: list = field(default_factory=list)         # unsupported items dropped by validation
    policies: list = field(default_factory=list)         # default policies applied (D)
    extraction: str = "none"                             # llm | failed | none

    def to_dict(self) -> dict:
        def conv(o):
            if isinstance(o, (date,)):
                return o.isoformat()
            if isinstance(o, Decimal):
                return str(o)
            if hasattr(o, "__dataclass_fields__"):
                return {k: conv(v) for k, v in o.__dict__.items() if k != "request"}
            if isinstance(o, (list, tuple)):
                return [conv(x) for x in o]
            if isinstance(o, dict):
                return {k: conv(v) for k, v in o.items()}
            return o
        d = conv(self)
        d["case_id"] = self.request.case_id
        return d


@dataclass
class Catalog:
    """Valid identifiers for cross-field validation (built from retrieved records, not from the model)."""
    ad_ids: set
    scope_ids: set
    delivery_ids: set
    scope_regions: dict = field(default_factory=dict)       # scope_id -> region (for validating a menu part's market against its quote)


def build_spec(req: Request, extraction: Optional[dict], catalog: Catalog, method: str = "llm") -> tuple:
    """Validate an extraction against the request text, records and each other. Returns (spec, errors).
    `errors` are issues a bounded resolver round may repair; everything dropped is listed in spec.rejected."""
    spec = DecisionSpec(req, extraction=method if extraction is not None else "failed")
    errors: list = []
    if extraction is None:
        return spec, [{"code": "no_extraction", "field": "-", "message": "no usable extraction"}]
    q = req.question
    def rej(fld, why, item=None):
        spec.rejected.append({"field": fld, "why": why, "item": item, "material": fld not in NON_MATERIAL})
        if fld not in NON_MATERIAL:
            errors.append({"code": why, "field": fld, "message": str(item)[:160]})
    spec.tasks = tuple(dict.fromkeys(t for t in extraction.get("tasks", []) if t in TASKS))

    def quoted(item, fld) -> bool:
        if item is None:
            return False
        if not quote_ok(item.get("quote"), q):
            rej(fld, "unsupported_quote", item.get("quote"))
            return False
        return True

    if (c := extraction.get("counting_rule")) and quoted(c, "counting_rule"):
        spec.counting_rule = c["quote"]

    # text statements that duplicate authoritative columns are cross-checks only: columns win (source authority)
    if (b := extraction.get("stated_budget")) and quoted(b, "stated_budget") and Decimal(str(b["amount_usd"])) != Decimal(req.budget_usd):
        spec.conflicts.append({"field": "budget_usd", "text": b["amount_usd"], "record": req.budget_usd, "used": req.budget_usd,
                               "rule": "structured request column outranks narrative text"})
    if (s := extraction.get("stated_secondary")) and quoted(s, "stated_secondary"):
        if s["operator"] != req.secondary_operator or Decimal(str(s["limit_pct"])) != req.secondary_limit_pct:
            spec.conflicts.append({"field": "secondary", "text": [s["operator"], s["limit_pct"]], "record": [req.secondary_operator, str(req.secondary_limit_pct)],
                                   "used": [req.secondary_operator, str(req.secondary_limit_pct)], "rule": "structured request column outranks narrative text"})
    if (w := extraction.get("required_window_days")) and quoted(w, "required_window_days"):
        if w["days"] > 0 and amount_in_quote(w["days"], w["quote"]) and window_ties_to_secondary(w["quote"], req.secondary_metric):
            spec.required_window_days = w["days"]
        else:
            rej("required_window_days", "number_not_in_quote_or_not_about_secondary_metric", w)

    caps = []
    for sc in extraction.get("shared_caps", []):
        ads = tuple(sorted(set(sc["ads"])))
        bad = [a for a in ads if a not in catalog.ad_ids]
        if bad or len(ads) < 2:
            rej("shared_caps", "unknown_or_insufficient_ads", sc); continue
        vers, ok = [], True
        for v in sc["versions"]:
            if not quote_ok(v["quote"], q) or not amount_in_quote(v["amount_usd"], v["quote"]):
                rej("shared_caps.versions", "unsupported_quote_or_amount", v); ok = False; continue
            if v["amount_usd"] < 0 or v["amount_usd"] != int(v["amount_usd"]):
                rej("shared_caps.versions", "cap_not_whole_nonnegative_dollars", v); ok = False; continue
            try:
                eff = parse_date(v["effective_on"]) if v["effective_on"] else None
            except SchemaViolationError:
                rej("shared_caps.versions", "bad_date", v); ok = False; continue
            if not date_in_text(eff, v["quote"]):
                rej("shared_caps.versions", "date_not_in_quote", v); ok = False; continue
            vers.append(CapVersion(int(v["amount_usd"]), eff, v["quote"]))
        if ok and vers:
            caps.append(SharedCap(ads, tuple(vers), sc["basis"]))
    # a model may repeat or fragment one cap over several entries: merge entries over the same ads (union of dedup'd versions)
    merged: dict = {}
    for c in caps:
        m = merged.setdefault(c.ads, {"vers": {}, "basis": c.basis})
        for v in c.versions:
            m["vers"][(v.amount, v.effective_on)] = v
        if c.basis == "inferred":
            m["basis"] = "inferred"
    caps = []
    for ads, m in sorted(merged.items()):
        vs = sorted(m["vers"].values(), key=lambda v: (v.effective_on is not None, v.effective_on or date.min, v.amount))
        dates = [v.effective_on for v in vs if v.effective_on]
        if len(dates) != len(set(dates)):                          # two different amounts effective on the same day: not resolvable by date
            errors.append({"code": "conflicting_versions_same_effective_date", "field": "shared_caps", "message": f"{ads}: {[(v.amount, str(v.effective_on)) for v in vs]}"[:160]})
            continue
        caps.append(SharedCap(ads, tuple(vs), m["basis"]))
    spec.shared_caps = tuple(caps)

    uvs = []
    for u in extraction.get("unit_values", []):
        if not quote_ok(u["quote"], q) or not amount_in_quote(u["amount_usd"], u["quote"]) or u["amount_usd"] <= 0:
            rej("unit_values", "unsupported_quote_or_amount", u); continue
        if u["ad_id"] is not None and u["ad_id"] not in catalog.ad_ids:
            rej("unit_values", "unknown_ad", u); continue
        try:
            eff = parse_date(u["effective_on"]) if u["effective_on"] else None
        except SchemaViolationError:
            rej("unit_values", "bad_date", u); continue
        if not date_in_text(eff, u["quote"]):
            rej("unit_values", "date_not_in_quote", u); continue
        if u["ad_id"] is not None and u["ad_id"] in u["quote"] and not amount_paired_with_ad(u["amount_usd"], u["ad_id"], u["quote"]):
            rej("unit_values", "amount_not_paired_with_ad_in_quote", u); continue
        uvs.append(UnitValueText(u["ad_id"], Decimal(str(u["amount_usd"])), eff, u["per"], u["quote"], u["basis"]))
    spec.unit_values = tuple(uvs)

    if (m := extraction.get("min_evidence")) and quoted(m, "min_evidence"):
        if m["min_confirmed_outcomes"] < 0 or not amount_in_quote(m["min_confirmed_outcomes"], m["quote"]):
            rej("min_evidence", "number_not_in_quote", m)
        else:
            spec.min_evidence = MinEvidence(m["min_confirmed_outcomes"], m["applies_to"], m["quote"], m["basis"])
    if (b := extraction.get("block_rule")) and quoted(b, "block_rule"):
        if b["max_blocks"] is not None and (b["max_blocks"] < 1 or not amount_in_quote(b["max_blocks"], b["quote"])):
            rej("block_rule", "max_blocks_invalid_or_not_in_quote", b)
        else:
            spec.block_rule = BlockRule(b["max_blocks"], b["partial_allowed"], b["quote"])
    if (r := extraction.get("room_instruction")) and quoted(r, "room_instruction"):
        spec.fill_supported_room = r["fill_supported_room"]

    conds = []
    for c in extraction.get("conditions", []):
        if not quoted(c, "conditions"):
            continue
        if c["kind"] == "settled_count_is_zero" and (c["target_ad"] is None or c["target_ad"] not in catalog.ad_ids):
            rej("conditions", "target_ad_not_in_case", c); continue
        if c["target_ad"] is not None and c["target_ad"] not in c["quote"] and c["kind"] == "settled_count_is_zero":
            rej("conditions", "target_ad_not_in_quote", c); continue
        conds.append(Condition(c["kind"], c["target_ad"], c["consequence"], c["quote"]))
        if c["kind"] == "other" or c["consequence"] == "other":
            spec.ambiguities.append({"field": "conditions", "description": "condition kind not supported by the evaluator", "policy": "do not act on it; disclose"})
    spec.conditions = tuple(conds)
    gates = []
    for g in extraction.get("extra_gates", []) or []:
        if not quoted(g, "extra_gates"):
            continue
        if g["requirement"] != "zero" and (g["value"] is None or not amount_in_quote(g["value"], g["quote"])):
            rej("extra_gates", "value_not_in_quote", g); continue
        if g["requirement"] != "zero" and g["value"] is not None and Decimal(str(g["value"])) == req.secondary_limit_pct:
            spec.policies.append("extra gate not applied: it restates the request's own secondary limit (" + g["quote"][:80] + ")")
            continue
        gates.append({"metric_words": g["metric_words"], "requirement": g["requirement"], "value": g["value"], "quote": g["quote"]})
    spec.extra_gates = tuple(gates)

    if (m := extraction.get("booking_menu")) and quoted(m, "booking_menu"):
        opts, ok = [], True
        for o in m["options"]:
            if not quote_ok(o["quote"], q):
                rej("booking_menu", "unsupported_option_quote", o["quote"]); ok = False; continue
            parts = []
            for pt in o["parts"]:
                pq = pt["quote"]
                reg = catalog.scope_regions.get(pt["scope_id"])
                # a bundle states its rates in a sentence after its spend: the option's own quote counts for the numbers
                # the option's own quote (verified verbatim above) is the grounding text; a part quote that paraphrases it ("spend $58" for "and $58") is tolerated
                # because every number, ad id and market name must still appear in the option's verbatim sentences
                src_text = pq + " " + o["quote"]
                bad = (pt["ad_id"] not in catalog.ad_ids or pt["scope_id"] not in catalog.scope_ids or pt["ad_id"] not in o["quote"]
                       or not amount_in_quote(pt["usd"], o["quote"]) or not amount_in_quote(pt["outcomes"], o["quote"])
                       or not amount_in_quote(pt["denominator"], src_text) or not amount_in_quote(pt["numerator"], src_text)
                       or (reg is not None and reg.lower() not in (pq + " " + o["quote"]).lower()) or pt["usd"] <= 0 or pt["usd"] != int(pt["usd"])
                       or not (0 <= pt["numerator"] <= pt["denominator"]))
                if bad:
                    rej("booking_menu", "part_not_supported_by_its_quote_or_records", pt); ok = False; continue
                parts.append(MenuPart(pt["ad_id"], pt["scope_id"], int(pt["usd"]), pt["outcomes"], pt["denominator"], pt["numerator"]))
            if parts:
                opts.append(MenuOption(o["label"], tuple(parts), o["quote"]))
        labels = {o.label for o in opts}
        pairs = set()
        for ov in m["overlapping"]:
            if quote_ok(ov["quote"], q) and ov["first"] in labels and ov["second"] in labels and ov["first"] != ov["second"]:
                pairs.add(frozenset((ov["first"], ov["second"])))
            else:
                rej("booking_menu", "overlap_not_supported", ov)
        pm = m.get("per_market_secondary")
        mop, mlim = None, None
        if pm and quote_ok(pm["quote"], q) and amount_in_quote(pm["limit_pct"], pm["quote"]):
            mop, mlim = pm["operator"], Decimal(str(pm["limit_pct"]))
        elif pm:
            rej("booking_menu", "market_limit_not_in_quote", pm)
        if len(labels) != len(opts) or len(opts) < 2:
            rej("booking_menu", "need_at_least_two_distinct_options", m["quote"]); ok = False
        if m["partial_allowed"]:
            spec.ambiguities.append({"field": "booking_menu", "description": "partial purchase of a menu option is permitted by the text; proration is not modelled",
                                     "policy": "options are bought whole only; the case is marked unsupported"})
            spec.policies.append("unsupported:menu_partial_allowed")
        elif ok:
            spec.booking_menu = BookingMenu(tuple(opts), bool(m["buy_each_at_most_once"]), frozenset(pairs), mop, mlim, m["quote"])

    if (t := extraction.get("test")) and quoted(t, "test"):
        if (t["arms"] is not None and t["arms"] < 1) or any(x is not None and x < 0 for x in (t["per_arm_usd"], t["one_time_fees_usd"])):
            rej("test", "invalid_test_numbers", t)
        else:
            dl = None
            if t["result_needed_by"]:
                try:
                    dl = parse_date(t["result_needed_by"])
                except SchemaViolationError:
                    rej("test.result_needed_by", "bad_date", t["result_needed_by"])
                if dl is not None and not date_in_text(dl, q):      # a result deadline must be stated in the request, never inferred
                    rej("test.result_needed_by", "date_not_in_request", t["result_needed_by"])
                    dl = None
            pq = t.get("price_quote")
            for fld in ("per_arm_usd", "one_time_fees_usd"):        # money must be literally present in a quote of the request
                if t[fld] is not None and not (pq and quote_ok(pq, q) and amount_in_quote(t[fld], pq)):
                    rej("test." + fld, "price_not_in_quote", {"value": t[fld], "price_quote": pq})
                    t = {**t, fld: None}
            spec.test = {k: t[k] for k in ("arms", "per_arm_usd", "one_time_fees_usd", "varied_element", "held_fixed", "quote")} | {"result_needed_by": dl.isoformat() if dl else None}

    cts = []
    for c in extraction.get("creative_targets", []):
        if not quoted(c, "creative_targets"):
            continue
        if c["ad_id"] is not None and c["ad_id"] not in catalog.ad_ids:
            rej("creative_targets", "unknown_ad", c); continue
        if c["window_start_s"] is not None and c["window_end_s"] is not None and not (0 <= c["window_start_s"] < c["window_end_s"]):
            rej("creative_targets", "bad_window", c); continue
        cts.append({k: c[k] for k in ("ad_id", "element", "window_start_s", "window_end_s", "quote")})
    spec.creative_targets = tuple(cts)

    if (r := extraction.get("reference_delivery")) and quoted(r, "reference_delivery"):
        if r["delivery_id"] in catalog.delivery_ids:
            spec.reference_delivery = r["delivery_id"]
        else:
            rej("reference_delivery", "delivery_not_in_case", r)
    if (c := extraction.get("comparison_objective")) and quoted(c, "comparison_objective"):
        spec.comparison_objective = c["text"]
    for a in extraction.get("ambiguities", []):
        spec.ambiguities.append({"field": a["field"], "description": a["description"], "policy": "disclosed; conservative reading applied"})
    return spec, errors


# ---- generalized detectors: CROSS-CHECKS only (never the interpretation path) --------------------------
DETECTORS = {
    "shared_caps": re.compile(r"shared cap", re.I),
    "block_rule": re.compile(r"no partial blocks|indivisible|complete block", re.I),
    "min_evidence": re.compile(r"at least \d+ confirmed outcomes", re.I),
    "conditions": re.compile(r"\bonly if\b[^.]*\b(settled|zero|no confirmed)\b", re.I),
}


def detector_mismatches(spec: DecisionSpec) -> list:
    """Constraint families whose trigger phrase occurs in the text but which the extraction did not capture."""
    out = []
    for fld, rx in DETECTORS.items():
        if rx.search(spec.request.question) and not getattr(spec, fld):
            out.append({"code": "detector_extraction_mismatch", "field": fld, "message": f"text suggests {fld} but none was extracted"})
    return out
