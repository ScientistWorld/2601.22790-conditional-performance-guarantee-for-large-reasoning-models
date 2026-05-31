# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

### [2026-05-31 13:32] - core_claim
- Audited continuation state and found the method implements the paper's PAC, G-PAC, and C-PAC calibration steps.
- Fixed evaluation to use a fixed tolerance and verify exact deterministic held-out route IDs per trial.
- Fixed threshold search to include `u = 1.0` and made evaluation recompute C-PAC learned groups from calibration centers.
- Local `bash scripts/reproduce.sh && python validate.py --compare` passes; scheduler validation is pending before restoring a higher milestone.

## Stop Justification
- Completed at milestone `core_claim`.
