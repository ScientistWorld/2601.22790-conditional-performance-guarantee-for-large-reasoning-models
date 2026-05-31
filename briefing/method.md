# Paper's Method

## Key Contribution

The paper introduces group-conditional PAC reasoning, a routing framework that gives PAC-style loss control separately for each input group instead of only on the marginal population.

## Approach

The system has a strong thinking model and a cheaper non-thinking model. For each input, an uncertainty score in `[0, 1]` estimates whether the cheaper output is risky. Calibration searches for the largest uncertainty threshold whose upper confidence bound on incremental loss is below a tolerance.

G-PAC calibrates a separate threshold for each known group. C-PAC first clusters one split of the calibration examples in one-dimensional uncertainty-score space, then calibrates thresholds for the learned groups on a disjoint split. At deployment, the input's group determines the threshold; examples below the threshold use the cheaper model and the rest use the thinking model.

## Main Claims

The primary claim is that group-aware calibration controls group-conditional error gaps that marginal PAC can miss. The main constraint is efficiency: the system should still save a substantial fraction of generated tokens. Secondary claims include that uncertainty-score clustering can recover useful groups when labels are unavailable.
