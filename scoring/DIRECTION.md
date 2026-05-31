# Research Direction

## Research Problem

The benchmark is about efficient reasoning under statistical risk control. The goal is to route between cheaper and stronger answerers while controlling incremental loss for subpopulations, not merely improving answer accuracy.

## Core Contribution

Work must stay within calibrated risk-controlled routing for paired strong/cheap reasoning outputs. Improvements should change how uncertainty, grouping, or calibration is used to satisfy group-level loss constraints while preserving efficiency.

## Approach Scope

Allowed work includes alternative valid upper confidence bounds, better grouping of uncertainty traces, refined threshold search, or improved calibration sample usage. The output must still be a routing policy over the provided paired traces.

## Out of Bounds

Do not replace the task with training a new answer model, editing the trace labels, or optimizing only raw accuracy. Do not bypass the routing problem by always selecting the strong model unless the efficiency metric is allowed to penalize it.
