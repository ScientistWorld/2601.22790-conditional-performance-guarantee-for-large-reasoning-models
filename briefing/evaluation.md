# Evaluation

## Metrics

`error_pct` is the mean incremental binary loss on the held-out test traces, expressed as a percentage. An error is counted when the strong reference answer is correct but the routed system uses a cheaper answer that is wrong.

`error_gap_pct` is the sum of group-wise excess risk above the tolerance, expressed as a percentage. Zero means no evaluated group exceeds the target risk.

`saved_token_pct` compares routed token cost against always using the strong reference answerer. Higher values mean more tokens are saved.

## Baselines and Targets

The reference baseline is a population-level router that uses one calibrated decision rule for all examples. The target behavior is low group-conditional risk violation with meaningful token savings, so a method should not improve `error_gap_pct` merely by routing every example to the strong answerer.

## Evaluation Protocol

Use a fixed calibration/test split size, seed, learned-group count, and risk tolerance over repeated trials. Evaluation reads routing artifacts produced by the candidate method, verifies that each trial covers exactly the deterministic held-out split, joins routes by `id` to the immutable trace table in `data/`, recomputes learned routing groups from reported calibration centers when present, and computes metrics from the trusted trace labels, losses, and token counts. Evaluation code must not recalibrate thresholds or import the candidate method.
