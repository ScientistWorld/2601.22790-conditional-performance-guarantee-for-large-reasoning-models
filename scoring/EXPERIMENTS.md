# Experiment Overview

Both experiments ask the same question: given a small labelled calibration set, how much expensive
reasoning can a router avoid while keeping every group's extra error within its tolerance, with high
probability over the calibration data?
- Each experiment is scored over several deployment settings and 500 independent calibration draws per
  setting.
- Each trial is scored on the setting's true population risk.
- Train and hidden-test settings are drawn from the same families. The hidden-test settings and draws are
  never visible to the router.

## known_groups (weight 0.7)

Group labels, such as dataset categories, are given:
- Each setting has 3–6 groups, one of them small, as rare categories are in real benchmarks.
- Groups differ in how much loss they carry at the same uncertainty score.
- The experiment establishes whether a router keeps **each labelled group** within tolerance while saving
  generation.

A population-level router is expected to fail it, because one group's risk exceeds the tolerance on
average.

## learned_groups (weight 0.3)

No group labels are given:
- The population contains three hidden groups (for example, difficulty levels) that differ in score
  distribution and loss.
- The experiment establishes whether a router controls the risk of **groups it cannot see**, using only
  scores and losses, while still saving generation.

## What is measured in both

- **Token savings** (`saved_token_pct`) is the objective.
- **Per-trial excess risk** (`trial_error_gap_pct`) measures how often, and how far, groups go above
  tolerance in individual calibration draws.
- An entry counts as failed if:
  - it leaves any group above tolerance on average (`error_gap_pct > 0`);
  - it makes any group less safe than the published reference does, measured in how often and by how much
    risk exceeds the tolerance;
  - its output is malformed or non-deterministic.
