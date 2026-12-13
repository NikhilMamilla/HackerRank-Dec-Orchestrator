# Evaluation report — scored1-final

Generated 2026-12-13 16:07:47 by `python -m evaluation` from execution artifacts only (rows, stage records, traces) and the raw dataset.

Inputs: `rows`=output.csv, `run_dir`=scored1, `cases`=500, `judge`=off

> Severity levels, verdicts and coverage are this project's **diagnostic framework**, not the official HackerRank scoring formula. A case with any verified critical or major finding is FAIL; WARN means only minor or uncertain findings; PASS means every evaluated requirement passed. Requirements marked *not evaluated* are not counted as passes.

## Summary

- Cases: 500 — FAIL 4, PASS 326, WARN 170
- Verified findings by severity: major 4, minor 5; uncertain (unadjudicated) findings: 4
- Allocation quality (independent LP): optimal 500
- File-level findings: none

## Most frequent findings

| severity | code | cases |
|---|---|---|
| minor | arm_name_not_short | 5 |
| uncertain | rationale_number_unexplained | 4 |
| major | detail_not_observed | 2 |
| major | creative_citation_missing | 1 |
| major | rationale_unallocated_contradicts | 1 |

## Coverage by requirement

| requirement | pass | fail | uncertain | not evaluated | n/a |
|---|---|---|---|---|---|
| alloc.blocks | 20 | 0 | 0 | 0 | 480 |
| alloc.caps | 500 | 0 | 0 | 0 | 0 |
| alloc.eligibility | 500 | 0 | 0 | 0 | 0 |
| alloc.fundable | 500 | 0 | 0 | 0 | 0 |
| alloc.identifiers | 500 | 0 | 0 | 0 | 0 |
| alloc.optimality | 500 | 0 | 0 | 0 | 0 |
| alloc.reconcile | 500 | 0 | 0 | 0 | 0 |
| alloc.shared_caps | 18 | 0 | 0 | 0 | 482 |
| alloc.whole_dollars | 500 | 0 | 0 | 0 | 0 |
| comparison.arms | 96 | 0 | 0 | 0 | 404 |
| comparison.attribution | 35 | 0 | 0 | 61 | 0 |
| comparison.finding_numbers | 96 | 0 | 0 | 0 | 404 |
| comparison.identifiers | 96 | 0 | 0 | 0 | 404 |
| comparison.peer_benchmark | 19 | 0 | 0 | 38 | 443 |
| comparison.temporal | 96 | 0 | 0 | 0 | 404 |
| contract.fields | 500 | 0 | 0 | 0 | 0 |
| contract.json | 500 | 0 | 0 | 0 | 0 |
| creative.evidence | 161 | 0 | 0 | 0 | 339 |
| creative.grounding | 153 | 2 | 0 | 0 | 345 |
| creative.identity | 161 | 0 | 0 | 0 | 339 |
| creative.inspected | 9 | 0 | 0 | 0 | 491 |
| creative.reference | 161 | 0 | 0 | 0 | 339 |
| creative.timestamp | 9 | 0 | 0 | 0 | 491 |
| evidence.exists | 500 | 0 | 0 | 0 | 0 |
| evidence.ownership | 500 | 0 | 0 | 0 | 0 |
| evidence.relevance | 500 | 0 | 0 | 0 | 0 |
| evidence.temporal | 500 | 0 | 0 | 0 | 0 |
| evidence.unique | 500 | 0 | 0 | 0 | 0 |
| experiment.available | 14 | 0 | 0 | 3 | 483 |
| experiment.cost | 14 | 0 | 0 | 3 | 483 |
| experiment.decision_rule | 133 | 0 | 0 | 0 | 367 |
| experiment.design | 129 | 4 | 0 | 0 | 367 |
| experiment.fits_budget | 14 | 0 | 0 | 3 | 483 |
| experiment.fits_deadline | 4 | 0 | 0 | 94 | 402 |
| instruction.comparison_review | 54 | 0 | 0 | 0 | 446 |
| instruction.condition | 20 | 0 | 0 | 0 | 480 |
| instruction.creative_citation | 48 | 1 | 0 | 0 | 451 |
| instruction.defer_if_pending | 1 | 0 | 0 | 0 | 0 |
| instruction.new_creative_brief | 0 | 0 | 0 | 3 | 0 |
| instruction.test | 43 | 0 | 0 | 112 | 325 |
| instruction.video_window | 0 | 0 | 0 | 19 | 0 |
| metrics.identifiers | 500 | 0 | 0 | 0 | 0 |
| metrics.listed | 500 | 0 | 0 | 0 | 0 |
| metrics.primary | 500 | 0 | 0 | 0 | 0 |
| metrics.secondary | 500 | 0 | 0 | 0 | 0 |
| metrics.threshold | 500 | 0 | 0 | 0 | 0 |
| rationale.consistency | 500 | 0 | 0 | 0 | 0 |
| rationale.identifiers | 500 | 0 | 0 | 0 | 0 |
| rationale.numbers | 496 | 1 | 3 | 0 | 0 |
| rationale.unallocated | 500 | 0 | 0 | 0 | 0 |
| semantic.comparison | 0 | 0 | 0 | 500 | 0 |
| semantic.creative | 0 | 0 | 0 | 500 | 0 |
| semantic.experiment | 0 | 0 | 0 | 500 | 0 |
| semantic.instructions | 0 | 0 | 0 | 500 | 0 |
| semantic.rationale | 0 | 0 | 0 | 500 | 0 |
| trace.evidence_retrieved | 500 | 0 | 0 | 0 | 0 |
| trace.stages | 500 | 0 | 0 | 0 | 0 |
| trace.status | 500 | 0 | 0 | 0 | 0 |

## Verdicts by task family

| family | cases | PASS | WARN | FAIL |
|---|---|---|---|---|
| allocation | 500 | 326 | 170 | 4 |
| completed_comparison | 96 | 30 | 64 | 2 |
| conditional_test | 20 | 10 | 10 | 0 |
| creative_citation | 50 | 0 | 47 | 3 |
| extra_gate | 2 | 0 | 2 | 0 |
| indivisible_blocks | 20 | 19 | 1 | 0 |
| min_evidence | 40 | 37 | 3 | 0 |
| objective:cost_per_outcome | 418 | 253 | 161 | 4 |
| objective:max_confirmed_outcomes | 30 | 25 | 5 | 0 |
| objective:net_value | 52 | 48 | 4 | 0 |
| peer_benchmark | 57 | 38 | 18 | 1 |
| shared_cap | 18 | 0 | 18 | 0 |
| test_cost | 17 | 0 | 16 | 1 |
| test_deadline | 5 | 1 | 4 | 0 |
| test_proposal | 63 | 10 | 50 | 3 |
| text_booking_options | 2 | 2 | 0 | 0 |

## Per-case verdicts

### case_36 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_37 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_38 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_41 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_43 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_44 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_46 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_47 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_48 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_49 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_50 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.cost, instruction.test

Families: allocation, objective:cost_per_outcome, test_cost, test_deadline. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 6 not_evaluated, 9 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_52 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_54 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_55 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_57 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_58 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_59 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_60 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_61 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_62 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_63 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_64 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_65 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_67 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_68 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_70 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_71 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.video_window

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 5 not_applicable, 5 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 3 not_evaluated, 17 pass

### case_72 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_73 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_74 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_75 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_76 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_77 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_78 — WARN

Reason: no verified critical/major finding; 1 minor

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 1 fail, 6 not_applicable, 5 not_evaluated, 15 pass; minor: arm name is not short: 'B: Check available Air Monarch IV sizes before ordering. A t'…
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_80 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_81 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_82 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_83 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_85 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_86 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_87 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_88 — WARN

Reason: no verified critical/major finding; 1 uncertain judgement(s) needing review

Families: allocation, objective:cost_per_outcome, test_cost, test_deadline. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 6 not_evaluated, 9 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 13 pass, 1 uncertain; uncertain: rationale figures not traceable to an output or record value: ['$33']

### case_89 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_90 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_91 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_93 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_94 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_99 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_100 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_101 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_102 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_103 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_106 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test, instruction.video_window

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 4 not_applicable, 4 not_evaluated, 15 pass

### case_107 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_109 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_111 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_112 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_113 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_114 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_115 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_116 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_117 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_118 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_119 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_121 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_122 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_123 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_124 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_126 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_127 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 4 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_128 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:max_confirmed_outcomes, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_129 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_131 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:max_confirmed_outcomes, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_132 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_133 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_134 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_135 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_138 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_139 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_140 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_141 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_142 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_143 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_145 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_147 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_148 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_149 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_150 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_151 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_152 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_153 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_155 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_156 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_157 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_158 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_160 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_161 — WARN

Reason: no verified critical/major finding; 1 minor

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 1 fail, 10 not_applicable, 4 not_evaluated, 12 pass; minor: arm name is not short: 'B: A trainer for days on and off the field. See available si'…
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_162 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_164 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_165 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_166 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_168 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_169 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_170 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_171 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_172 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_173 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_175 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_176 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_177 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_178 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_179 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_180 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_182 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_183 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_184 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_188 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_189 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 15 pass

### case_190 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_191 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.video_window

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 3 not_evaluated, 14 pass

### case_192 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.video_window

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 4 not_applicable, 5 not_evaluated, 18 pass
- **Decision:** 3 not_applicable, 3 not_evaluated, 17 pass

### case_193 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_195 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_196 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_197 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_198 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_199 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_200 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_201 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_202 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_205 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_207 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_208 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_209 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_210 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_211 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_212 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_213 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_214 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_215 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_216 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.new_creative_brief, instruction.video_window

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 4 not_evaluated, 17 pass

### case_217 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_218 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_219 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_221 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_222 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:net_value, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_224 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_225 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_226 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_227 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_228 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_229 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_231 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_232 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_233 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_234 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_235 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_236 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.video_window

Families: allocation, objective:cost_per_outcome, test_proposal. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 15 pass

### case_237 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_238 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_240 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_241 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_242 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_243 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_244 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_245 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_246 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 4 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_247 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_249 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 4 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_250 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_251 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_253 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_254 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_255 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_256 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_257 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_258 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_260 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_261 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_263 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_264 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_265 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_266 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_267 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_268 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_270 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_272 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_273 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:net_value, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_274 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_275 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.new_creative_brief, instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 5 not_applicable, 4 not_evaluated, 14 pass

### case_276 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_277 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_281 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_282 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_283 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_285 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:net_value, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_287 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_288 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_289 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_290 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_291 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_293 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, text_booking_options. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_294 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_295 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_296 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_297 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_298 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_299 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_300 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_302 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test, instruction.video_window

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 4 not_applicable, 4 not_evaluated, 15 pass

### case_303 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_304 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_305 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_306 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_307 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_308 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_309 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_311 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_312 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_313 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_314 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_315 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.video_window

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 3 not_evaluated, 14 pass

### case_316 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_317 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_318 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_319 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_320 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test, instruction.video_window

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 4 not_evaluated, 14 pass

### case_322 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_323 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_325 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_326 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_327 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_328 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test, instruction.video_window

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 4 not_evaluated, 14 pass

### case_329 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_330 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_331 — FAIL

Reason: major — the request asks to cite a timestamp, image detail or line of copy; none is given

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 3 not_evaluated, 7 pass
- **Decision:** 1 fail, 4 not_applicable, 3 not_evaluated, 14 pass; major: the request asks to cite a timestamp, image detail or line of copy; none is given

### case_332 — WARN

Reason: no verified critical/major finding; 1 minor

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 1 fail, 10 not_applicable, 4 not_evaluated, 11 pass; minor: arm name is not short: 'A: Planning an AI factory? Read the NVIDIA DGX guide for an '…
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_333 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_334 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_335 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_336 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_337 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_339 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_340 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_342 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_343 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_346 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_347 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_348 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_349 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_350 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_351 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_352 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_353 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_354 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_355 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_358 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_359 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test, instruction.video_window

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 4 not_evaluated, 15 pass

### case_360 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_361 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_362 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_364 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:net_value, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_365 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_366 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_367 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_370 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_371 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_372 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.video_window

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 3 not_evaluated, 14 pass

### case_374 — WARN

Reason: no verified critical/major finding; 1 uncertain judgement(s) needing review

Families: allocation, objective:cost_per_outcome, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 13 pass, 1 uncertain; uncertain: rationale figures not traceable to an output or record value: ['$19']

### case_375 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_376 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 4 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_377 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_378 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_379 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 4 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_380 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_382 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, extra_gate. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_383 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_384 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_385 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_386 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_387 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_388 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_389 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_390 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.video_window

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 3 not_evaluated, 14 pass

### case_391 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_392 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_393 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_394 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 4 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_395 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_396 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_397 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_398 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_399 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:net_value, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_400 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_401 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_402 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_404 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_406 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_407 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_408 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_409 — FAIL

Reason: major — ad_213: reference 'A woman stands beside a white dresser with several drawers pulled open, revealin' is in neither the copy nor the recorded observation of the media

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 1 fail, 6 not_applicable, 5 not_evaluated, 15 pass; major: ad_213: reference 'A woman stands beside a white dresser with several drawers pulled open, revealin' is in neither the copy nor the recorded observation of the media
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_411 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_412 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_413 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_414 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_415 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_416 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_417 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_418 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_419 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_421 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_422 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_423 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_424 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_425 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_426 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_deadline. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_427 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_429 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, extra_gate. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_430 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_431 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_432 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_433 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.cost, instruction.test

Families: allocation, objective:cost_per_outcome, test_cost, test_deadline. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 7 not_applicable, 6 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_434 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_435 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_436 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_437 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_438 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_440 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_441 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_442 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, text_booking_options. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_443 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_444 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_446 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 7 not_applicable, 4 not_evaluated, 15 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_447 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_448 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_449 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_450 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_451 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_452 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_453 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_454 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_455 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_456 — FAIL

Reason: major — ad_195: reference 'Close-up of the woman holding a folded purple smartphone open like a book. The i' is in neither the copy nor the recorded observation of the media

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 1 fail, 6 not_applicable, 5 not_evaluated, 15 pass; major: ad_195: reference 'Close-up of the woman holding a folded purple smartphone open like a book. The i' is in neither the copy nor the recorded observation of the media
- **Decision:** 3 not_applicable, 4 not_evaluated, 17 pass

### case_457 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_458 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:net_value, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_459 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, test_deadline. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 3 not_evaluated, 13 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_460 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_461 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_462 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_463 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_464 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_465 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_466 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_467 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_468 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_469 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_470 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_471 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_472 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_473 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_474 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:net_value, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_477 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_479 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test, instruction.video_window

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 4 not_evaluated, 15 pass

### case_480 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_481 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_482 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_483 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_484 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_485 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_486 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_487 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_488 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_490 — FAIL

Reason: major — rationale says $15 in a sentence about unspent money; the row has 41

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 1 fail, 5 not_applicable, 2 not_evaluated, 14 pass; major: rationale says $15 in a sentence about unspent money; the row has 41; uncertain: rationale figures not traceable to an output or record value: ['$15']

### case_491 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_492 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_494 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:max_confirmed_outcomes, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_495 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_497 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_498 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_499 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_500 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_501 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_502 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_503 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_505 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.video_window

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 3 not_evaluated, 14 pass

### case_507 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_510 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_512 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_513 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_514 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_515 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_516 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_517 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_518 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_519 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_520 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_521 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_522 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_523 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, shared_cap. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_525 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_526 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_528 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_529 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_531 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_532 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_533 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_534 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_535 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_536 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 4 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_537 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_538 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_539 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_541 — WARN

Reason: no verified critical/major finding; 1 uncertain judgement(s) needing review

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 13 pass, 1 uncertain; uncertain: rationale figures not traceable to an output or record value: ['$3.55']

### case_542 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_543 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_544 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.video_window

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 3 not_evaluated, 14 pass

### case_545 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_546 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_547 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_548 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_550 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:max_confirmed_outcomes, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_551 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_552 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_553 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_554 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_555 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_556 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_557 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_559 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_561 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_562 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_565 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_567 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_568 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_569 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_570 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_571 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_572 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_573 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_574 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_575 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_576 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_577 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_578 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, conditional_test. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 14 not_applicable, 4 not_evaluated, 8 pass
- **Decision:** 4 not_applicable, 2 not_evaluated, 15 pass

### case_579 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_580 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_581 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_582 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_584 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_585 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.video_window

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 3 not_evaluated, 14 pass

### case_586 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:max_confirmed_outcomes, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_587 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_588 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 5 not_evaluated, 16 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_589 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_590 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_591 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_592 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, test_proposal, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_593 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_595 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_596 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_597 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:max_confirmed_outcomes, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_598 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, test_cost. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 4 not_evaluated, 11 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_599 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_600 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_601 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, creative_citation, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 12 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_602 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_603 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_604 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_605 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_606 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:net_value, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_607 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, peer_benchmark. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 16 not_applicable, 4 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_608 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_609 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_610 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_611 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_612 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 6 not_applicable, 4 not_evaluated, 17 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_613 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 3 not_evaluated, 15 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_614 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 11 not_applicable, 3 not_evaluated, 12 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_617 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_618 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_619 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_620 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_621 — WARN

Reason: no verified critical/major finding; 2 minor

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 1 fail, 15 not_applicable, 3 not_evaluated, 7 pass; minor: arm name is not short: 'A: ad_85 copy: New to Flipkart? Check the first-order offer '…; minor: arm name is not short: 'B: ad_86 copy: Start with something for your home. Check del'…
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_622 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_624 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.video_window

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 3 not_evaluated, 14 pass

### case_625 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_626 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:net_value, indivisible_blocks. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 2 not_evaluated, 15 pass

### case_627 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline

Families: allocation, objective:cost_per_outcome, completed_comparison, test_proposal, creative_citation. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 4 not_applicable, 5 not_evaluated, 18 pass
- **Decision:** 3 not_applicable, 2 not_evaluated, 17 pass

### case_628 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_629 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_631 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 10 not_applicable, 4 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_632 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_634 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 17 not_applicable, 3 not_evaluated, 6 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_635 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, min_evidence. Allocation quality: optimal.

- **Evidence:** 2 not_applicable, 6 pass
- **Reasoning:** 15 not_applicable, 3 not_evaluated, 8 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_638 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_639 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 4 not_applicable, 3 not_evaluated, 15 pass

### case_640 — PASS

Reason: every evaluated requirement passed; 6 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 4 not_evaluated, 10 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_641 — PASS

Reason: every evaluated requirement passed; 5 requirement(s) not evaluated

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 13 not_applicable, 3 not_evaluated, 11 pass
- **Decision:** 6 not_applicable, 2 not_evaluated, 14 pass

### case_642 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: experiment.fits_deadline, instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 10 not_applicable, 5 not_evaluated, 12 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass

### case_643 — WARN

Reason: no verified failure, but material requirement(s) could not be checked: instruction.test

Families: allocation, objective:cost_per_outcome, completed_comparison. Allocation quality: optimal.

- **Evidence:** 8 pass
- **Reasoning:** 9 not_applicable, 4 not_evaluated, 14 pass
- **Decision:** 5 not_applicable, 3 not_evaluated, 14 pass


## Overall assessment (written by the project after the final run)

Overall: **WARN**. All 500 scored requests completed (500 completed, 0 degraded, 0 failed); every allocation matched the independent optimum (500/500) and file-level checks found nothing. 4 cases remain FAIL on the evaluator's verified major findings; they are reported rather than hidden:

- case_331 `creative_citation_missing`: the request asked for a peer-creative idea citing a detail; the creative stage returned no recommendation after one targeted recovery. Genuine gap.
- case_409, case_456 `detail_not_observed`: the creative reference text came from the run's image-inspection stage (present in the case trace) but is not in the recorded descriptions the evaluator checks; probably an evaluator-coverage limitation, not verified either way.
- case_490 `rationale_unallocated_contradicts`: the rationale states "$41 unallocated" correctly; the "$15" flagged is the shortfall of a proposed test's cost versus that balance, in a later sentence. Probably an evaluator false positive.

The evaluator is independent of the production code; the verdicts and verified-severity levels are the project's diagnostic framework, not the official scoring formula. Usage and cost are in `usage_report.md`.
