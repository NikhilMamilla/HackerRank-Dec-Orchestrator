import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))

from agent.config import load_settings  # noqa: E402
from agent.data import Dataset, build_request  # noqa: E402
from agent.metrics import UnitValue, compute_option, frac  # noqa: E402
from agent.retrieval import Retriever  # noqa: E402

_SETTINGS = load_settings()
DS = Dataset(_SETTINGS.dataset_dir)


def request(case_id: str, include_samples=True):
    for row in DS.request_rows(include_samples=include_samples):
        if row["case_id"] == case_id:
            return build_request(row)
    raise KeyError(case_id)


def option_metrics(case_id: str, assessor=None):
    req = request(case_id)
    rt = Retriever(DS, req, assessor)
    ev = rt.gather()
    uv = UnitValue(frac(req.outcome_value_usd), "request_column") if req.outcome_value_usd is not None else None
    scopes = {s.scope_id: s for s in ev.scopes}
    out = {}
    for (ad, sc), dl in rt.option_deliveries().items():
        out[(ad, sc)] = compute_option(req, scopes[sc], ad, dl, ev.outcomes, ev.secondaries, uv)
    return req, ev, out


def decide_offline(case_id: str, spec_extraction=None, assessor=None, interps=None):
    """Deterministic path with an explicit (possibly empty) extraction: no provider involved."""
    from agent.assess import fallback_limits
    from agent.decision import build_decision
    from agent.interpret import build_catalog
    from agent.spec import build_spec
    req = request(case_id)
    rt = Retriever(DS, req, assessor)
    cat = build_catalog(rt)
    spec, _ = build_spec(req, spec_extraction if spec_extraction is not None else {}, cat, method="llm" if spec_extraction is not None else "none")
    ev = rt.gather()
    interps = interps if interps is not None else fallback_limits(ev.all_limit_rows)
    return build_decision(req, ev, rt, spec, interps, [], rt.option_deliveries()), ev
