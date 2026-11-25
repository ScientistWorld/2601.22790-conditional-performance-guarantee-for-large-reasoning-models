# Research Direction

## Research Problem

Risk-controlled routing between a thinking model and a cheap model, under group-conditional guarantees:
- maximise the share of prompts answered cheaply;
- keep every group's incremental loss within `epsilon` with confidence `1 - alpha`;
- do this from a finite labelled calibration set, with known or hidden groups.

## Core Contribution Expected

Better calibration procedures. A better procedure either:
- turns the same calibration data into thresholds or rules that save more while keeping every group at
  least as safe as the published approach;
- or delivers the nominal guarantee more faithfully at equal savings.

## Approach Scope

Allowed:
- different upper confidence bounds or tests;
- different threshold-selection rules;
- routing rules beyond a single threshold (any set of score intervals per group);
- better ways to discover or approximate hidden groups from scores;
- better use of the rows a task provides (sampling, splitting, sharing information across a task's own
  groups).

## Out of Bounds

- Using data other than the task's own calibration rows: pooling across tasks or calls, caching, or
  reading `eval/` or the instance specifications.
- Hard-coding parameters of the public train settings.
- Changing the tolerance or confidence level given in the request.
- Non-deterministic routers.
- Bypassing the problem by always using the thinking model. This is allowed but scores far below the
  reference.
