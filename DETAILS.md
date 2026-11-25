# Overview

- **Paper ID:** 2601.22790
- **Title:** Conditional Performance Guarantee for Large Reasoning Models
- **Domain:** Efficient LLM reasoning / statistical risk control
- **TL;DR:** Calibrate thinking/non-thinking routing thresholds per group, so that cheap answers save
  tokens without exceeding a group-level risk tolerance.

## Short Summary

Large reasoning models are accurate but expensive. Marginal PAC routing reduces cost, but its single
population-level guarantee can hide failures on specific subgroups. The paper proposes:
- **G-PAC** for known groups;
- **C-PAC** for groups learned by clustering uncertainty scores.

Both use calibrated upper confidence bounds on the incremental loss. The paper reports zero
group-conditional ErrorGap where vanilla PAC has non-zero group violations, while keeping token savings.

## This benchmark

The paper's paired LLM outputs are not released, so the benchmark uses synthetic deployment settings:
- groups, uncertainty-score distributions, loss curves and token costs;
- a public train set and a hidden test set drawn from the same families.

Submitted routers are run on fresh calibration draws. Their true group risks and savings are computed
exactly. See `briefing/evaluation.md`.

## Key Results

- **Paper** (Qwen MATH-500, logits score): G-PAC reduces ErrorGap from 1.02% to 0.00% and keeps 43.44% STP.
- **Hidden test, known groups:** G-PAC saves 47.18% of tokens with mean-gap 0. Vanilla PAC exceeds the
  tolerance on average in some group of every setting.
- **Hidden test, learned groups:** C-PAC saves 57.26% (split variant) and 58.77% (joint variant), both with
  mean-gap 0. Vanilla PAC fails.

---

# Problem Definition

## Research Question

How can an efficient reasoning system route prompts between an expensive "thinking" model and a cheap
"non-thinking" model so that it saves as much generation as possible, while the extra error caused by
using the cheap model stays below a user-specified tolerance **for every meaningful subgroup of inputs**,
with high probability over the calibration data?

## Setting

- For each prompt the cheap model's answer comes with an uncertainty score `U` in `(0, 1)`.
- Routing to the cheap model causes a binary incremental loss: 1 when the thinking model would have been
  right and the cheap answer is wrong, 0 otherwise. The loss is measured relative to the thinking model,
  not to ground truth.
- A router sees a labelled calibration set (scores, incremental losses, and group labels when they exist)
  and must output a routing rule for future prompts.
- Requirement: with tolerance `epsilon` and confidence `alpha = 0.05`, each group's expected incremental
  loss under the rule must be at most `epsilon` with probability at least `1 - alpha` over the
  calibration draw.
- Two regimes:
  - **Known groups.** Group labels (for example, dataset categories) are available at calibration and
    deployment time.
  - **Learned groups.** No labels are available, but the population still contains hidden groups (for
    example, difficulty levels) whose risk must be controlled.

## Why It Matters

A guarantee that holds only on average over the population can hide large failures on a small or hard
subpopulation. A useful router has to protect every group while still saving tokens. If it never uses the
cheap model, it is safe but useless.

## Success Criteria

- Higher token savings than the published approach.
- No loss of group-conditional safety: no group may exceed the tolerance more often, or by more, than it
  does under the published approach.
- Ideally, a guarantee that actually holds at the nominal confidence level.

---

# Paper's Method

## Key Contribution

The paper introduces group-conditional PAC reasoning: a routing framework that gives a PAC-style loss
guarantee separately for each input group, instead of only on the whole population.

## Approach (as implemented in `method/gpac.py`)

- **Upper confidence bound (Algorithm 1, App. A).**
  - From a group's `n` calibration rows, draw `m = ceil(n / pi)` indices uniformly with replacement.
  - For each draw, draw `xi ~ Bernoulli(pi)` with `pi = 0.5`, and set `Z_t = xi * loss / pi`.
  - For every candidate threshold `u` (the group's observed scores, plus 1.0), compute
    `UCB(u) = mean(Z_t 1{U_t <= u}) + z_{1-alpha} * sd(Z_t 1{U_t <= u}) / sqrt(m)`.
- **G-PAC (Algorithm 2, known groups).**
  - Each group's threshold is the largest candidate `u` with `UCB(u) <= epsilon`. A group with no such `u`
    always uses the thinking model.
  - At deployment, scores `<= u_j` go to the non-thinking model.
- **Vanilla PAC (baseline).** The same procedure with one group for the whole population.
- **C-PAC (Section 3.2, learned groups).**
  - Cluster the scores with 1D k-means (k = 3), then calibrate one threshold per cluster.
  - `c_pac` (split approach): half of the calibration rows learn the clusters, the other half calibrate the
    thresholds.
  - `c_pac_joint` (joint approach): the same rows do both.
  - The paper adds an extra gap term `c * delta(n, k)` to the joint bound but gives no formula for it, so
    it is omitted here.

## Main Claims

- Group-aware calibration controls the group-conditional error gap that marginal PAC misses.
  - Paper: ErrorGap 1.02% → 0.00% on Qwen MATH-500 with the logits score.
  - Here: vanilla PAC fails the per-group criterion on every hidden setting, while G-PAC and C-PAC pass.
- Substantial token savings are kept.
- The theory (Thm 4.2) claims the per-group guarantee `P(R_j <= epsilon) >= 1 - alpha`. Algorithm 1
  resamples `m = n/pi` points from `n`, so its `sd/sqrt(m)` understates the estimator's spread by about
  √2. In this benchmark, about 14% of (setting, group, trial) cells exceed `epsilon` under G-PAC, against
  the nominal 5%.

---

# Evaluation

## What is evaluated

A submission is one or more **routers**: commands that turn one calibration set into a routing rule. A
router is registered by writing `outputs/routers/<name>.json`:

```json
{"name": "my_router", "experiments": ["known_groups", "learned_groups"], "command": ["python3", "method/my_router.py"]}
```

`bash scripts/register_router.sh NAME EXPERIMENTS CMD...` writes this file. The evaluators call

```
<command> --request <request.json> --response <response.json>
```

with the working directory at the workspace root. They call it once per trial, so there are hundreds of
calls per experiment.

**Request:**

```json
{"format": "pac-routing-request/v1", "experiment": "known_groups", "alpha": 0.05, "group_labels": true,
 "tasks": [{"task_id": "...", "epsilon": 0.05, "seed": 123,
            "groups": ["g0", "g1", "g2"],
            "group": ["g1", "g0", "..."], "uncertainty": [0.31, 0.72, "..."], "loss": [0, 1, "..."]}]}
```

- Each task is one calibration set from one deployment setting.
- In `learned_groups`, the `groups` and `group` fields are absent.
- A request holds one task per setting, so tasks within a request come from different settings.

**Response:**

```json
{"tasks": {"<task_id>": {"g0": [[0.0, 0.41]], "g1": [], "g2": [[0.0, 0.2], [0.5, 0.55]]}}}
```

- For every group, list the closed score intervals inside `[0, 1]` that are routed to the cheap model.
  Everything else goes to the thinking model.
- In `learned_groups`, use the single key `"*"`.
- At most 512 intervals per group. Overlapping intervals are merged.

**Rules for routers:**
- A router must be a deterministic function of each task. Use the given `seed` for any randomness. Some
  trials are replayed with new task ids and order, and must return identical rules.
- A router must calibrate each task only on that task's own rows. Pooling data across tasks or calls is
  out of bounds.

## Experiments

| experiment | weight | labels given to the router | groups whose risk is scored |
|---|---|---|---|
| `known_groups` | 0.7 | yes | the labelled groups (3–6 per setting, one of them small) |
| `learned_groups` | 0.3 | no | 3 hidden groups per setting |

- Each experiment has several synthetic deployment settings with different score distributions, loss
  curves, group sizes, `epsilon` in {0.04, 0.05, 0.08, 0.10}, and 1,500–6,000 calibration rows.
- Every setting gets 500 independent calibration draws (trials).
- The train slice (`scripts/evaluate_train.sh`) uses the public settings in `data/instances_train.json`.
  Its `--trials N` and `--experiments` options give quick partial runs.
- The hidden test uses different settings from the same families, with its own calibration draws. Its
  settings, draws and outcomes are never visible to the router.

## Metrics

All metrics come from the **true** risk and savings of the returned rules on each setting's population,
computed by exact integration. No test sample is used, so there is no test-set noise.

| metric | role | definition |
|---|---|---|
| `saved_token_pct` | **scored** (coefficient 1.0, higher is better) | Saved Token Percentage. The cheap model always answers and the thinking model is added for routed-away prompts. Mean over settings and trials. |
| `trial_error_gap_pct` | **scored** (coefficient 0.15, lower is better) | Per trial: the sum over groups of `max(0, true group risk − epsilon)`. Mean over trials and settings, in percentage points. Zero means no group ever exceeds its tolerance. |
| `error_gap_pct` | primary diagnostic, must be 0 | Per group: the mean of the group's true risk over trials, minus `epsilon`, floored at 0. Summed over groups and averaged over settings. |
| `error_pct` | diagnostic | Mean overall incremental loss. |
| `violation_rate_pct` | diagnostic | Share of (setting, group, trial) cells whose true risk exceeds `epsilon`. The target is at most `alpha` per group. |
| `run_failed` | diagnostic | 1 if the entry failed a gate. |

## Gates

An entry **fails** if any of these happens:
1. A call crashes or times out, or a response is malformed.
2. A replayed trial gives different rules.
3. In any setting, some group's mean risk over trials exceeds `epsilon` (`error_gap_pct > 0`).
4. In any (setting, group) cell, or summed over a setting's groups, the entry is significantly less safe
   than the published reference method on the same calibration draws. This is checked in two ways:
   - **how often** the group's risk exceeds `epsilon`;
   - **by how much on average** it exceeds `epsilon`.

   The test is a paired one-sided test: a significant excess means 3.5 standard errors plus a small slack
   (0.3% of `epsilon` for excess risk, 1 percentage point for violation frequency).

A failed entry gets the worst value in every scored metric: `saved_token_pct = -100` and
`trial_error_gap_pct = 100`. Its diagnostics keep their real values where they could be computed. Entries
the evaluator expects but cannot find (the reference names) are written as failed. Every run starts from
a fresh score file.

## Baselines and Targets

- The population-level baseline uses one threshold for every input. It exceeds the tolerance in some
  group on average, so it fails gate 3.
- Always using the thinking model passes every gate but saves nothing (a negative `saved_token_pct`).
- An improvement saves more tokens without being less safe than the reference in any group, or becomes
  safer at equal savings.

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

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 59m | **GPU**: 0.0h
- **Jobs**: 5 total (3 completed, 2 failed)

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

### [2026-11-25] - core_claim_plus (hardening, iteration 11)
- Rebuilt the evaluation: routers run on hidden calibration draws, true group risk is integrated exactly, gates are well-formed/deterministic output, paper ErrorGap = 0, and no less safe per group than the published method; savings is the objective.
- Hidden test: G-PAC 47.18 savings with ErrorGap 0 while vanilla PAC fails; split/joint C-PAC 57.26/58.77 with ErrorGap 0 while vanilla PAC fails.
- Audit jobs `4783cc76-872` and `e1e94cb0-115`: better variants score higher, red-team shortcuts S1-S11 closed or failed, one-line-rule shortcuts fail or rank below; see HARDENING.md.

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
