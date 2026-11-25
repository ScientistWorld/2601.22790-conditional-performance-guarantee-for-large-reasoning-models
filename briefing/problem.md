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
