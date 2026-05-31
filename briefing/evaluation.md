# Evaluation

## Metrics

`error_pct` is the mean incremental binary loss on the held-out test traces, expressed as a percentage. An error is counted when the strong reference answer is correct but the routed system uses a cheaper answer that is wrong.

`error_gap_pct` is the sum of group-wise excess risk above the tolerance, expressed as a percentage. Zero means no evaluated group exceeds the target risk.

`saved_token_pct` compares routed token cost against always using the strong reference answerer. Higher values mean more tokens are saved.

## Baselines and Targets

The main baseline is marginal PAC routing, which calibrates one threshold for the whole population. The target behavior is group-conditional risk control with comparable token savings.

The paper reports, for Qwen models on MATH-500 with logits-based uncertainty at `epsilon = 0.05`, marginal PAC `ErrorGap = 1.02%` and `STP = 56.86%`, while G-PAC reaches `ErrorGap = 0.00%` with `STP = 43.44%`.

## Evaluation Protocol

Use a fixed calibration/test split size, seed, cluster count, and risk tolerance over repeated trials. Evaluation reads routing artifacts produced by the candidate method, verifies that each trial covers exactly the deterministic held-out split, joins routes by `id` to the immutable trace table in `data/`, recomputes C-PAC cluster labels from the reported calibration centers, and computes metrics from the trusted trace labels, losses, and token counts. Evaluation code must not recalibrate thresholds or import the candidate method.
