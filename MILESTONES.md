# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-05-31 13:29] - core_claim
- Verified the packaged reproduction with `bash scripts/reproduce.sh` and `python validate.py --compare`.
- Hardened evaluation to score immutable trace data by route ID instead of trusting method-authored losses or token counts.
- Updated C-PAC to use disjoint uncertainty clustering and threshold calibration, matching the exact learned-group guarantee.

## Stop Justification
- Completed at milestone `core_claim`.
