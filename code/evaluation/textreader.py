"""The evaluator's OWN reading of the request text. It never sees the agent's DecisionSpec.

Each reader targets one instruction family with a pattern written from the request wording itself. A sentence that names a family
but does not fit the pattern is reported as `unparsed` so the evaluator records the requirement as NOT EVALUATED (never as a pass)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from typing import Optional

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
                                      "november", "december"], 1)}
AD = r"ad_\d+"
SENT = re.compile(r"[^.?!]+[.?!]")


def sentences(q: str) -> list:
    return [s.strip() for s in SENT.findall(q + ("" if q.rstrip().endswith((".", "?", "!")) else "."))]


def _date(text: str, year_hint: int) -> Optional[date]:
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.search(r"\b(" + "|".join(MONTHS) + r")\s+(\d{1,2})\b", text, re.I)
    if m:
        return date(year_hint, MONTHS[m.group(1).lower()], int(m.group(2)))
    return None


@dataclass
class TextConstraints:
    shared_caps: list = field(default_factory=list)        # [{"ads": set, "versions": [(date, amount)]}]
    min_confirmed: Optional[int] = None
    block_max: Optional[int] = None
    partial_blocks_allowed: Optional[bool] = None
    zero_conditions: list = field(default_factory=list)    # [{"ad": id, "consequence": "propose_test"|"fund"|"hold"}]
    extra_gates: list = field(default_factory=list)        # [{"metric_words": str, "rule": "zero"}]
    per_arm_usd: Optional[Fraction] = None
    one_time_fee_usd: Optional[Fraction] = None
    arms: int = 2
    result_by: Optional[date] = None
    result_by_unresolved: bool = False                      # a result date is referenced but not stated in the request
    uses_signed_test_terms: bool = False
    wants_test: bool = False
    wants_comparison_review: bool = False
    wants_creative_citation: bool = False
    wants_new_creative: bool = False
    mentions_peer: bool = False
    fixed_booking_options: bool = False                    # text-defined, non-proratable booking menus (no DB representation)
    defer_if_pending: bool = False
    mentions_test: bool = False                             # a test/experiment/readout is named somewhere (even if no reader parsed it)
    unit_values: dict = field(default_factory=dict)         # ad -> per-outcome value stated in the request text (one version only)
    video_window: bool = False                              # the request depends on which portion of a video played
    unparsed: list = field(default_factory=list)            # (family, sentence) the evaluator recognised but could not read


def read(question: str, as_of: date) -> TextConstraints:
    t = TextConstraints()
    shared_ads: list = []
    versions: list = []
    for s in sentences(question):
        low = s.lower()
        m = re.search(r"shared cap covers (" + AD + r")((?:,? (?:and )?" + AD + r")+)", s)
        if m:
            shared_ads = re.findall(AD, s)
            continue
        m = re.search(r"shared cap .*?effective on (\d{4}-\d{2}-\d{2}) (?:was|is) \$(\d+(?:\.\d+)?)", s)
        if m:
            versions.append((date.fromisoformat(m.group(1)), Fraction(m.group(2))))
            continue
        if "shared cap" in low:
            t.unparsed.append(("shared_cap", s))
        m = re.search(r"at least (\d+) confirmed outcomes? before funding", s)
        if m:
            t.min_confirmed = int(m.group(1))
        elif re.search(r"\bat least \d+ confirmed\b", low):
            t.unparsed.append(("min_evidence", s))
        m = re.search(r"book at most (one|two|three|\d+) complete blocks?", low)
        if m:
            t.block_max = {"one": 1, "two": 2, "three": 3}.get(m.group(1)) or int(m.group(1))
        if re.search(r"\bno partial blocks?\b", low):
            t.partial_blocks_allowed = False
        elif re.search(r"\bpartial blocks? (are|is) (allowed|permitted|acceptable)\b", low):
            t.partial_blocks_allowed = True
        m = re.search(r"test for (" + AD + r") only if the current cohort has a settled count of zero", s)
        if m:
            t.zero_conditions.append({"ad": m.group(1), "consequence": "propose_test"})
        elif "settled count of zero" in low:
            t.unparsed.append(("zero_condition", s))
        m = re.search(r"require zero ([a-z\- ]+?) in the separate", low)
        if m:
            t.extra_gates.append({"metric_words": m.group(1).strip(), "rule": "zero"})
        m = re.search(r"\$(\d+(?:\.\d+)?)(?: of media)? (?:per arm|for each arm)|\$(\d+(?:\.\d+)?)-per-arm", s)
        if m:
            t.per_arm_usd = Fraction(m.group(1) or m.group(2))
        m = re.search(r"one-time \$(\d+(?:\.\d+)?) (?:setup )?fee|\$(\d+(?:\.\d+)?) once|setup (?:fee )?(?:of|is) \$(\d+(?:\.\d+)?)", s)
        if m:
            t.one_time_fee_usd = Fraction(next(g for g in m.groups() if g))
        if re.search(r"\b(signed (test )?quote|signed [\w ]{0,30}quote|signed test inventory|test slot)\b", low):
            t.uses_signed_test_terms = True
        if re.search(r"\b(test|experiment|a/b|trial|readout|both arms)\b", low):
            t.mentions_test = True
        if re.search(r"\b(seconds?|\d+:\d{2}|window|segment|portion)\b", low) and re.search(r"\bvideo|clip|cut|played\b", low):
            t.video_window = True
        if re.search(r"\b(result|readout)\b.*\bby\b|\bresult deadline\b|\bsettled result by\b|\b(?:can|could) report by\b|\bby the [a-z]+ \d{1,2} readout\b", low):
            d = _date(s, as_of.year)
            if d is not None and d < as_of:
                d = date(d.year + 1, d.month, d.day)
            if d is not None:
                t.result_by = d
            else:
                t.result_by_unresolved = True
        if re.search(r"\b(propose|recommend|sketch|design)\b.*\b(test|experiment|comparison)\b|\bfollow-up (a/b )?test\b|\bwhat to test\b", low):
            if re.search(r"\bif\b|\bonly when\b|\bunless\b", low):
                t.mentions_test = True              # conditional ("... if it addresses the question"): ambiguous, so not a verified requirement
            else:
                t.wants_test = True
        if re.search(r"\bcompleted (comparison|test|a/b)|\bcompleted arms\b|\bboth arms\b|\bwhat the comparison supports\b|\bwhat the test supports\b|\bthe a/b\b", low):
            t.wants_comparison_review = True
        if re.search(r"\btimestamp\b|\bimage detail\b|\bline of copy\b|\bcite\b", low):
            t.wants_creative_citation = True
        if re.search(r"\b(new creative|creative brief|brief (for|they)|make a new)\b", low):
            t.wants_new_creative = True
        if re.search(r"\bpeer\b|\bbenchmark\b", low):
            t.mentions_peer = True
        if re.search(r"\bfixed booking options\b|\bcannot be prorated\b", low):
            t.fixed_booking_options = True
        if re.search(r"\bif the latest audit is pending, defer\b", low):
            t.defer_if_pending = True
    pairs = re.findall(r"\$(\d+(?:\.\d+)?)(?:\s+per [\w ]+?)?\s+for\s+(ad_\d+)", question)
    seen: dict = {}
    for amt, ad in pairs:
        seen.setdefault(ad, set()).add(Fraction(amt))
    if re.search(r"contribution|per qualifying|unit value|value (?:per|of)", question, re.I):
        t.unit_values = {ad: next(iter(v)) for ad, v in seen.items() if len(v) == 1}
    if shared_ads or versions:
        if shared_ads and versions:
            t.shared_caps.append({"ads": set(shared_ads), "versions": sorted(versions)})
        else:
            t.unparsed.append(("shared_cap", "ads or amounts missing"))
    return t
