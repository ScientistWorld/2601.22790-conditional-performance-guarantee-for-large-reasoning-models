# Evaluation Targets

## Primary: synthetic_known_groups

Tests whether a routing system can keep every predefined reasoning group under the tolerated incremental loss.
For methods that report learned routing groups, the same metric is computed on
the learned groups because that is the conditional target for unknown groups.
The packaged reference includes both split and joint learned-group variants.

- **Metric**: `error_gap_pct` (lower is better; zero means no group exceeds tolerance)
- **Run**: `bash scripts/reproduce.sh`, then inspect `scoring/scores.json`

## Constraint: synthetic_known_groups

Tests whether the same system still saves computation instead of always falling back to the strong answerer.

- **Metric**: `saved_token_pct` (higher is better)
- **Run**: `bash scripts/evaluate.sh` after routing artifacts have been produced

## Benefit: synthetic_known_groups

Tracks the overall incremental error introduced by routing.

- **Metric**: `error_pct` (lower is better)
- **Run**: `bash scripts/evaluate.sh` after routing artifacts have been produced
