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
