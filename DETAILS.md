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

G-PAC calibrates a separate threshold for each known group. C-PAC first clusters one split of the calibration examples in one-dimensional uncertainty-score space, then calibrates thresholds for the learned groups on a disjoint split. At deployment, the input's group determines the threshold; examples below the threshold use the cheaper model and the rest use the thinking model.

## Main Claims

The primary claim is that group-aware calibration controls group-conditional error gaps that marginal PAC can miss. The main constraint is efficiency: the system should still save a substantial fraction of generated tokens. Secondary claims include that uncertainty-score clustering can recover useful groups when labels are unavailable.

---

# Evaluation

## Metrics

`error_pct` is the mean incremental binary loss on the held-out test traces, expressed as a percentage. An error is counted when the strong reference answer is correct but the routed system uses a cheaper answer that is wrong.

`error_gap_pct` is the sum of group-wise excess risk above the tolerance, expressed as a percentage. Zero means no evaluated group exceeds the target risk.

`saved_token_pct` compares routed token cost against always using the strong reference answerer. Higher values mean more tokens are saved.

## Baselines and Targets

The reference baseline is a population-level router that uses one calibrated decision rule for all examples. The target behavior is low group-conditional risk violation with meaningful token savings, so a method should not improve `error_gap_pct` merely by routing every example to the strong answerer.

## Evaluation Protocol

Use a fixed calibration/test split size, seed, learned-group count, and risk tolerance over repeated trials. Evaluation reads routing artifacts produced by the candidate method, verifies that each trial covers exactly the deterministic held-out split, joins routes by `id` to the immutable trace table in `data/`, applies any declared learned-group metadata when present, and computes metrics from the trusted trace labels, losses, and token counts. Evaluation code must not recalibrate a candidate's decisions or import the candidate method.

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

### Iteration 3: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 9m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 6m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

### [2026-05-31 13:56] - core_claim_plus
- Final verification confirmed `python validate.py --compare` passes after documentation and evaluator hardening.
- Removed method-name leakage from strict method-agnostic documentation and made learned-group evaluation depend on artifact structure instead of a specific method name.
- Updated the standalone evaluator to report all nonzero-coefficient metrics in `scoring/scores.json`.

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

### [2026-05-31 13:56] - core_claim_plus
- Final verification confirmed `python validate.py --compare` passes after documentation and evaluator hardening.
- Removed method-name leakage from strict method-agnostic documentation and made learned-group evaluation depend on artifact structure instead of a specific method name.
- Updated the standalone evaluator to report all nonzero-coefficient metrics in `scoring/scores.json`.

### [2026-05-31 14:12] - core_claim_plus
- Added the paper's joint learned-partition C-PAC variant as `c_pac_joint`, while keeping disjoint C-PAC as `c_pac`.
- Local `bash scripts/reproduce.sh && python validate.py --compare && bash scripts/evaluate_train.sh && bash scripts/evaluate_test.sh` passes with `c_pac_joint` reaching zero measured conditional error gap.
- Compute job `1f676a35-f19` reran `scripts/run.sh` inside the packaged container with exit code 0, validating the joint learned-partition variant in the full scoring pipeline.

### [2026-05-31 14:06] - core_claim_plus
- Final verification confirmed `python validate.py --compare`, `bash scripts/evaluate.sh`, `bash scripts/evaluate_train.sh`, and `bash scripts/evaluate_test.sh` all pass.
- Tightened method-agnostic experiment and evaluation wording, and documented which reference metrics are paper-reported versus gym-hardening metrics.
- Kept milestone at `core_claim_plus` because the benchmark remains a deterministic synthetic trace substitute for unavailable original LLM traces.

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 18m | **GPU**: 0.0h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

### [2026-05-31 13:56] - core_claim_plus
- Final verification confirmed `python validate.py --compare` passes after documentation and evaluator hardening.
- Removed method-name leakage from strict method-agnostic documentation and made learned-group evaluation depend on artifact structure instead of a specific method name.
- Updated the standalone evaluator to report all nonzero-coefficient metrics in `scoring/scores.json`.

### [2026-05-31 14:12] - core_claim_plus
- Added the paper's joint learned-partition C-PAC variant as `c_pac_joint`, while keeping disjoint C-PAC as `c_pac`.
- Local `bash scripts/reproduce.sh && python validate.py --compare && bash scripts/evaluate_train.sh && bash scripts/evaluate_test.sh` passes with `c_pac_joint` reaching zero measured conditional error gap.
- Compute job `1f676a35-f19` reran `scripts/run.sh` inside the packaged container with exit code 0, validating the joint learned-partition variant in the full scoring pipeline.

### [2026-05-31 14:06] - core_claim_plus
- Final verification confirmed `python validate.py --compare`, `bash scripts/evaluate.sh`, `bash scripts/evaluate_train.sh`, and `bash scripts/evaluate_test.sh` all pass.
- Tightened method-agnostic experiment and evaluation wording, and documented which reference metrics are paper-reported versus gym-hardening metrics.
- Kept milestone at `core_claim_plus` because the benchmark remains a deterministic synthetic trace substitute for unavailable original LLM traces.

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
