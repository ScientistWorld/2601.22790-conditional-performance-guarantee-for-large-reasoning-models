# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-31 00:00] - method_runs
- Implemented the paper's PAC and G-PAC calibration and routing procedure on reasoning trace records.
- Verified that the end-to-end scripts produce routing artifacts and evaluation scores.

### [2026-05-31 00:00] - core_claim
- Reproduced the central known-group claim on the packaged heterogeneous trace benchmark.
- Vanilla PAC leaves a nonzero group error gap, while G-PAC reduces the reproduced group error gap to zero and retains positive saved-token percentage.
- `python validate.py` and `python validate.py --compare` pass.

## Stop Justification
- Completed at milestone `core_claim`.
