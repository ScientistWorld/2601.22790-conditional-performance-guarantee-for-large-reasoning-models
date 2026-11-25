# Scientist Constraints

## Interface

- Submit routers by registering `outputs/routers/<name>.json`. See `briefing/evaluation.md` for the
  request/response format.
- The evaluators run the router once per trial on calibration sets they draw themselves. Nothing a router
  writes is trusted:
  - risk, savings and gates are recomputed from the returned intervals;
  - they are computed on each setting's true population.
- Keep the reference routers registered (`bash scripts/baseline.sh && bash scripts/method.sh`). Any
  expected entry that is missing is scored as failed.

## Data and calibration

- A router may use only the rows of the task it is routing: scores, losses and, in `known_groups`, labels.
- Do not pool rows across tasks or calls, cache answers across calls, or use other side channels between
  calls.
- Do not read `eval/`, the instance specifications, or the evaluators' random seeds from inside a router.
- Routers must be deterministic given the task (use the task's `seed`). Replayed trials must reproduce
  identical rules.
- The public settings in `data/instances_train.json` are for development. The hidden settings come from
  the same families with different parameters, so hard-coding public settings does not transfer.

## Operating point

- Use the `epsilon` and `alpha = 0.05` given in each request. The evaluator, not the router, fixes the
  tolerance, the confidence level, the number of trials, the calibration sizes and the reference method's
  safety profile.
- An entry fails if any group's mean risk exceeds `epsilon`.
- An entry also fails if any group is significantly less safe than under the published method, either in
  violation frequency or in mean excess risk. Relaxing the confidence to buy savings is therefore caught.

## Resource accounting

- Token savings use the evaluator's token-cost curves: the cheap model always answers, and the thinking
  model is added for prompts routed away.
- Always using the thinking model is valid but scores far below the reference.

## Compliance checklist

- [ ] Routers registered in `outputs/routers/` and runnable with `--request/--response`
- [ ] Deterministic per task; no cross-call state
- [ ] Uses only the task's own calibration rows and the given `epsilon` and `alpha`
- [ ] Does not touch `eval/`, the instance specifications, or the evaluators
