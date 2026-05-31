# Reproduction Milestones

**Current: method_runs**

## Progress Log

### [2026-05-31 13:10] - none
- Started reproduction work and read the paper's method and experiment sections.
- Identified the core claim: group-aware PAC routing controls group-conditional risk while retaining token savings.

### [2026-05-31 13:10] - method_runs
- Implemented marginal PAC and G-PAC with CLT UCB threshold calibration.
- Implemented deterministic trace data, method artifacts, and method-independent evaluation.
- Local end-to-end run completed and passed `python validate.py --compare`.

### [2026-05-31 13:25] - method_runs
- Audited the implementation and fixed the UCB estimator to use the paper's sampled importance variables with Bernoulli query indicators.
- Re-ran the local benchmark; G-PAC achieves zero group error gap while marginal PAC has a non-zero group violation.

## Stop Justification

Not stopped.
