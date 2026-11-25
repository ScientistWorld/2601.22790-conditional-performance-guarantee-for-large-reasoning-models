# Evaluation Targets

Run `bash scripts/evaluate_train.sh` for the public slice. The hidden test runs
`bash scripts/evaluate_test.sh`, which writes `scoring/scores_test.json`. Both score every router
registered in `outputs/routers/`.

## known_groups (weight 0.7)

- **Primary (paper's claim, gate):** `error_gap_pct` must be 0.
  - It is each group's mean true risk over 500 calibration draws minus `epsilon`, floored at 0.
  - Summed over groups and averaged over settings.
  - Any group of any setting above `epsilon` on average fails the entry.
- **Benefit (scored, coefficient 1.0):** `saved_token_pct`, higher is better.
- **Constraint (scored, coefficient 0.15):** `trial_error_gap_pct`, lower is better. It is the per-trial
  ErrorGap, averaged.
- **Constraint (gate):** in every (setting, group) cell and every setting total, the entry may not be
  significantly less safe than the reference. Safety is compared both as violation frequency and as mean
  excess over `epsilon`.
- **Hidden-test reference:**
  - G-PAC: `saved_token_pct` 47.18, `trial_error_gap_pct` 0.489, `violation_rate_pct` 14.3.
  - Vanilla PAC: failed (mean ErrorGap 7.86 pp).

## learned_groups (weight 0.3)

- Same metrics and gates. Risk is scored per hidden group, and routers get no labels.
- **Hidden-test reference:**
  - Split C-PAC: 57.26 / 0.260.
  - Joint C-PAC: 58.77 / 0.182.
  - Vanilla PAC: failed (mean ErrorGap 4.76 pp).
