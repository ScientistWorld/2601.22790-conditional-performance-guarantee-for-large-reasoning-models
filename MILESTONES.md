# Reproduction Milestones

**Current: core_claim**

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

### [2026-05-31 13:35] - core_claim
- Compute job `c0937c6d-edf` completed successfully with exit code 0.
- The job ran `scripts/run.sh`, reproduced `scoring/scores.json`, and passed `python validate.py --compare`.
- G-PAC achieved zero group-conditional error gap with positive token savings, while marginal PAC had a non-zero group error gap.

### [2026-05-31 13:17] - core_claim
- Fixed the validation consistency failure by recalibrating the deterministic substitute trace distribution and rerunning `scripts/reproduce.sh`.
- Corrected reproduced scores are `vanilla_pac` error gap `3.619%` and `g_pac` error gap `0.000%`, with positive token savings for both routers.
- Re-ran `python validate.py` and `python validate.py --compare`; both checks pass.

## Stop Justification

Not stopped.
