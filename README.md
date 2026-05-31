# Overview

- **Paper ID:** 2601.22790
- **Title:** Conditional Performance Guarantee for Large Reasoning Models
- **Domain:** Efficient LLM reasoning / statistical risk control
- **TL;DR:** The paper calibrates reasoning-model routing thresholds per group so cheaper answers save tokens without exceeding group-level risk tolerances.

## Short Summary

Large reasoning models are accurate but expensive. Marginal PAC routing can reduce cost, but its single population-level guarantee may hide failures on specific subgroups. This paper proposes G-PAC for known groups and C-PAC for learned uncertainty clusters, both using calibrated upper confidence bounds on incremental loss. Experiments report zero group-conditional error gap in settings where vanilla PAC has non-zero group violations, while preserving token savings.

## Key Results

- On Qwen MATH-500 with logits uncertainty, G-PAC reduces ErrorGap from `1.02%` to `0.00%`.
- G-PAC preserves meaningful token savings, e.g. `43.44%` STP on that setting.
- C-PAC also obtains zero ErrorGap in the reported learned-group settings.

---

# Problem Definition

## Research Question

How can an efficient reasoning system reduce expensive long-form reasoning calls while keeping the additional performance loss under a user-specified risk tolerance for every meaningful subgroup of inputs?

## Why It Matters

Marginal guarantees can hide poor behavior on hard subpopulations. A useful reasoning router should save computation without allowing any category, difficulty band, or learned subgroup to exceed the tolerated loss.

## Success Criteria

A successful system routes some examples to a cheaper answerer, preserves low incremental loss relative to a stronger reference answerer, and reports both overall risk and group-conditional risk violations. It should also quantify the compute saved by the routing decisions.

---

# Paper's Method

## Key Contribution

The paper introduces group-conditional PAC reasoning, a routing framework that gives PAC-style loss control separately for each input group instead of only on the marginal population.

## Approach

The system has a strong thinking model and a cheaper non-thinking model. For each input, an uncertainty score in `[0, 1]` estimates whether the cheaper output is risky. Calibration searches for the largest uncertainty threshold whose upper confidence bound on incremental loss is below a tolerance.

G-PAC calibrates a separate threshold for each known group. C-PAC first clusters calibration examples in one-dimensional uncertainty-score space, then calibrates thresholds for the learned groups. At deployment, the input's group determines the threshold; examples below the threshold use the cheaper model and the rest use the thinking model.

## Main Claims

The primary claim is that group-aware calibration controls group-conditional error gaps that marginal PAC can miss. The main constraint is efficiency: the system should still save a substantial fraction of generated tokens. Secondary claims include that uncertainty-score clustering can recover useful groups when labels are unavailable.

---

# Evaluation

## Metrics

`error_pct` is the mean incremental binary loss on the held-out test traces, expressed as a percentage. An error is counted when the strong reference answer is correct but the routed system uses a cheaper answer that is wrong.

`error_gap_pct` is the sum of group-wise excess risk above the tolerance, expressed as a percentage. Zero means no evaluated group exceeds the target risk.

`saved_token_pct` compares routed token cost against always using the strong reference answerer. Higher values mean more tokens are saved.

## Baselines and Targets

The main baseline is marginal PAC routing, which calibrates one threshold for the whole population. The target behavior is group-conditional risk control with comparable token savings.

The paper reports, for Qwen models on MATH-500 with logits-based uncertainty at `epsilon = 0.05`, marginal PAC `ErrorGap = 1.02%` and `STP = 56.86%`, while G-PAC reaches `ErrorGap = 0.00%` with `STP = 43.44%`.

## Evaluation Protocol

Use a fixed calibration/test split size over repeated seeded trials. Evaluation reads routing artifacts produced by the candidate method and computes the three metrics from the artifacts. Evaluation code must not recalibrate thresholds or import the candidate method.

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 15m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

<!-- Write your progress here -->

</details>

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 9m | **GPU**: 0.0h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:10] - none
- Started reproduction work and read the paper's method and experiment sections.
- Identified the core claim: group-aware PAC routing controls group-conditional risk while retaining token savings.

### [2026-05-31 13:10] - method_runs
- Implemented marginal PAC and G-PAC with CLT UCB threshold calibration.
- Implemented deterministic trace data, method artifacts, and method-independent evaluation.
- Local end-to-end run completed and passed `python validate.py --compare`.

### [2026-05-31 13:25] - method_runs
- Audited the implementation and fixed the UCB estimator to use the paper's sampled importance variables with Bernoulli query indicators.
- Re-ran the local benchmark; G-PAC achieves zero group error gap while marginal PAC has a non-zero group violation.

### [2026-05-31 13:35] - core_claim
- Compute job `c0937c6d-edf` completed successfully with exit code 0.
- The job ran `scripts/run.sh`, reproduced `scoring/scores.json`, and passed `python validate.py --compare`.
- G-PAC achieved zero group-conditional error gap with positive token savings, while marginal PAC had a non-zero group error gap.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 00:00] - method_runs
- Implemented the paper's PAC and G-PAC calibration and routing procedure on reasoning trace records.
- Verified that the end-to-end scripts produce routing artifacts and evaluation scores.

### [2026-05-31 00:00] - core_claim
- Reproduced the central known-group claim on the packaged heterogeneous trace benchmark.
- Vanilla PAC leaves a nonzero group error gap, while G-PAC reduces the reproduced group error gap to zero and retains positive saved-token percentage.
- `python validate.py` and `python validate.py --compare` pass.

### [2026-05-31 00:00] - core_claim_plus
- Audited and fixed the learned-group C-PAC path so `scripts/method.sh` runs it and evaluation measures conditional risk on learned routing clusters.
- C-PAC also reaches zero reproduced error gap on the packaged trace benchmark with positive saved-token percentage.
- Re-ran `scripts/evaluate.sh` and `python validate.py --compare`; all checks pass.

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
