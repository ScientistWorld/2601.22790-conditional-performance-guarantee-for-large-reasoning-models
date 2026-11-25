# Paper's Method

## Key Contribution

The paper introduces group-conditional PAC reasoning: a routing framework that gives a PAC-style loss
guarantee separately for each input group, instead of only on the whole population.

## Approach (as implemented in `method/gpac.py`)

- **Upper confidence bound (Algorithm 1, App. A).**
  - From a group's `n` calibration rows, draw `m = ceil(n / pi)` indices uniformly with replacement.
  - For each draw, draw `xi ~ Bernoulli(pi)` with `pi = 0.5`, and set `Z_t = xi * loss / pi`.
  - For every candidate threshold `u` (the group's observed scores, plus 1.0), compute
    `UCB(u) = mean(Z_t 1{U_t <= u}) + z_{1-alpha} * sd(Z_t 1{U_t <= u}) / sqrt(m)`.
- **G-PAC (Algorithm 2, known groups).**
  - Each group's threshold is the largest candidate `u` with `UCB(u) <= epsilon`. A group with no such `u`
    always uses the thinking model.
  - At deployment, scores `<= u_j` go to the non-thinking model.
- **Vanilla PAC (baseline).** The same procedure with one group for the whole population.
- **C-PAC (Section 3.2, learned groups).**
  - Cluster the scores with 1D k-means (k = 3), then calibrate one threshold per cluster.
  - `c_pac` (split approach): half of the calibration rows learn the clusters, the other half calibrate the
    thresholds.
  - `c_pac_joint` (joint approach): the same rows do both.
  - The paper adds an extra gap term `c * delta(n, k)` to the joint bound but gives no formula for it, so
    it is omitted here.

## Main Claims

- Group-aware calibration controls the group-conditional error gap that marginal PAC misses.
  - Paper: ErrorGap 1.02% → 0.00% on Qwen MATH-500 with the logits score.
  - Here: vanilla PAC fails the per-group criterion on every hidden setting, while G-PAC and C-PAC pass.
- Substantial token savings are kept.
- The theory (Thm 4.2) claims the per-group guarantee `P(R_j <= epsilon) >= 1 - alpha`. Algorithm 1
  resamples `m = n/pi` points from `n`, so its `sd/sqrt(m)` understates the estimator's spread by about
  √2. In this benchmark, about 14% of (setting, group, trial) cells exceed `epsilon` under G-PAC, against
  the nominal 5%.
