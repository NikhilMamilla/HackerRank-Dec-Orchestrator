# Are the Campaigns Working? — budget-allocation agent and independent evaluator

Python 3.11+, standard library only for the agent and evaluator. Optional: `opencv-python-headless` and `numpy` (video/image inspection),
`av` (audio probe). Model access: NVIDIA's OpenAI-compatible endpoint; the key is read from `NVIDIA_API_KEY` or a git-excluded `.env` in the
repository root (template: `code/.env.example`). No key is ever written to traces, ledgers or archives.

## Setup

```bash
python -m venv .venv && . .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -e "code[media,audio]"                   # optional extras; the core needs nothing
cp code/.env.example .env                            # then put the key in .env (repo root)
```

The kickoff data must be at `dataset/` (repository root). The agent never reads `sample_output.csv`, `output.csv` or any label.

## Reproduce `output.csv` (scored run)

Scored execution is disabled by default (`allow_scored_run=False` in `code/agent/config.py`) until provider use is authorised. With it enabled, from `code/`:

```bash
python -m agent validate-data                                               # mechanical validation of the 500 requests and 8 databases
python -m agent run --purpose scored --run-id scored1 --cases all-scored     # heaviest requests first; checkpointed, resumable
python -m agent usage --run-id scored1 --purpose scored
python -m evaluation evaluate --rows ../runtime/runs/scored/scored1/outputs/DEV_scored_rows.csv --run-dir ../runtime/runs/scored/scored1 --cases scored --judge live --out evaluation --label scored1
python -m agent recover --purpose scored --run-id scored1 --cases plan:evaluation/recovery_plan.json      # only if the evaluator names cases; then re-evaluate
python -m agent finalize --purpose scored --run-id scored1 --write-official  # validates all 500 checkpoints, writes ../output.csv atomically
python -m evaluation usage-report --run-dir ../runtime/runs/scored/scored1 --requests 500 --title scored1 --out evaluation/usage_report.md
```

`python main.py` is a thin entry point to the same CLI. Tests: `PYTHONPATH=code python -m unittest discover -s code/tests -t code -p "test_*.py"` from the
repository root (they read the dataset directory; the 37 worked plans are used as regression checks only).

## How the agent works

1. **Request interpretation.** A schema-constrained model call extracts what the free text adds to the structured columns (shared caps, minimum evidence,
   booking menus, conditions, test prices, creative targets). Every item carries a verbatim quote that code re-checks against the request and the records;
   unsupported items are rejected and listed, never repaired.
2. **Evidence.** Retrieval tools return only records visible at `as_of` (delivery, outcome, secondary, limit effective dates, A/B and video-segment reports).
   A newer report that measures a different population (dashboard exports, rolling windows) is not admissible; pending, unavailable and measured-zero stay distinct.
3. **Metrics and allocation (deterministic).** Exact rational arithmetic, one rounding at the output; eligibility, caps, shared caps, blocks, minimum evidence,
   gates and text-defined booking menus are solved by an exact optimiser/enumerator. Models never write numbers, budgets or allocations.
4. **Comparisons.** For a completed A/B comparison the model reports atomic facts (randomisation, changed attributes, contamination) each tied to a quote, and,
   when the arms' media differ, how many visible properties differ in the observed creatives. Arm metrics are computed by code. Code derives the verdict:
   isolated, whole-ad, confounded, contaminated or inconclusive. A result is credited to one element only when exactly one thing changed; whole-ad results are
   never credited to an element. Peer results are benchmarks only when goal, definition, market, audience, placement and window are comparable.
5. **Proposed tests.** The model proposes a one-element design; cost (arms x price + fees), available balance (budget - rollout), `fits_budget` and
   `fits_deadline` (delivery days + review days from signed slot terms) are computed in code. Test money never changes `unallocated_budget_usd`.
6. **Creative.** Targeted, content-addressed inspection of images, carousels and video frames (original-timeline timestamps; no absence claims when sampling is
   sparse). Recommendations must cite an inspected detail; edits are labelled supported only by an isolated comparison of the same element.
7. **Synthesis and assembly.** The rationale is verified against a frozen packet (every number and id must exist in it) with a deterministic fallback; rows are
   validated against the output contract and cross-field consistency. A case is `completed` only if no stage failed or fell back; `degraded`, `retryable` and
   `failed` cases are never finalised.

## How the evaluator works (`code/evaluation/`)

An independent checker that reads the output rows, the stage records and traces, and the raw dataset. It does not import the agent's retrieval, metric, allocation
or comparison code: it has its own SQL readers, its own reading of the request text, an exact LP/enumeration optimiser and its own rules. It checks the contract
(header, UTF-8, LF, JSON shapes), evidence existence/ownership/temporal admissibility/relevance, metrics, allocation feasibility and optimality (optimal /
suboptimal / infeasible / unestablished), comparison attribution, experiment cost and deadline, creative grounding, rationale consistency and the execution trace.
A constrained LLM judge covers what arithmetic cannot; its findings are adjudicated (confirmed, probable, acceptable, unresolved) and every verdict needs a
verbatim source quote. `evaluation/evaluation.md` has one verdict per scored case; severities and pass rates are this project's diagnostic framework, not the
official score. A mutation suite (`python -m evaluation mutations`) and a challenge set (`python -m evaluation calibrate-judge --judge live`) validate the evaluator.

## Nondeterminism, cost and reproducibility

Models run at temperature 0 with schema-constrained output, but hosted models are not bit-reproducible; every model response is cached by content hash, so a
rerun with the cache replays the same answers. Deterministic parts (metrics, allocation, verdict logic, feasibility) are exactly reproducible. Token usage and
calls are in `evaluation/usage_report.md`, generated from the usage ledger; a call whose provider usage was not reported is counted as unknown, never zero, and
no monetary cost is stated without a verified price. The scored run's per-case traces are in `scored_traces/`.
