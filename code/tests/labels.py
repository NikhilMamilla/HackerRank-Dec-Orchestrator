"""TEST-ONLY access to the worked sample outputs (validation labels). Never imported by agent/."""
import csv
import json
from pathlib import Path

DATASET = Path(__file__).resolve().parents[2] / "dataset"


def sample_outputs() -> dict:
    with open(DATASET / "sample_output.csv", encoding="utf-8", newline="") as f:
        return {r["case_id"]: r for r in csv.DictReader(f)}


def sample_allocations(cid: str) -> dict:
    o = sample_outputs()[cid]
    return {(a["ad_variant_id"], a["scope"]["scope_id"]): a["allocation_usd"] for a in json.loads(o["allocations_json"])}


def sample_metrics(cid: str) -> dict:
    o = sample_outputs()[cid]
    return {(m["ad_variant_id"], m["scope"]["scope_id"]): m for m in json.loads(o["decision_metrics_json"])}


def folds() -> list:
    p = Path(__file__).resolve().parents[2] / "dev_notes" / "validation_split.json"
    return json.loads(p.read_text(encoding="utf-8"))["folds"]
