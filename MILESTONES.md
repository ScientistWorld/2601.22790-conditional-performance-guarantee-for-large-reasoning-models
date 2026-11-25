# Reproduction Milestones

**Current: core_claim_plus**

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

### [2026-05-31 13:36] - core_claim_plus
- Compute job `8f18092a-02b` reran `scripts/reproduce.sh` and `python validate.py --compare` inside the packaged container with exit code 0.
- Restored `core_claim_plus`: the packaged benchmark validates both the known-group G-PAC claim and the learned-group C-PAC extension.
- Higher milestones are not claimed because the paper's original LLM trace datasets are unavailable in this workspace.

### [2026-05-31 13:56] - core_claim_plus
- Final verification confirmed `python validate.py --compare` passes after documentation and evaluator hardening.
- Removed method-name leakage from strict method-agnostic documentation and made learned-group evaluation depend on artifact structure instead of a specific method name.
- Updated the standalone evaluator to report all nonzero-coefficient metrics in `scoring/scores.json`.

### [2026-05-31 14:12] - core_claim_plus
- Added the paper's joint learned-partition C-PAC variant as `c_pac_joint`, while keeping disjoint C-PAC as `c_pac`.
- Local `bash scripts/reproduce.sh && python validate.py --compare && bash scripts/evaluate_train.sh && bash scripts/evaluate_test.sh` passes with `c_pac_joint` reaching zero measured conditional error gap.
- Compute job `1f676a35-f19` reran `scripts/run.sh` inside the packaged container with exit code 0, validating the joint learned-partition variant in the full scoring pipeline.

### [2026-05-31 14:06] - core_claim_plus
- Final verification confirmed `python validate.py --compare`, `bash scripts/evaluate.sh`, `bash scripts/evaluate_train.sh`, and `bash scripts/evaluate_test.sh` all pass.
- Tightened method-agnostic experiment and evaluation wording, and documented which reference metrics are paper-reported versus gym-hardening metrics.
- Kept milestone at `core_claim_plus` because the benchmark remains a deterministic synthetic trace substitute for unavailable original LLM traces.

### [2026-11-25] - core_claim_plus (hardening, iteration 11)
- Rebuilt the evaluation: routers run on hidden calibration draws, true group risk is integrated exactly, gates are well-formed/deterministic output, paper ErrorGap = 0, and no less safe per group than the published method; savings is the objective.
- Hidden test: G-PAC 47.18 savings with ErrorGap 0 while vanilla PAC fails; split/joint C-PAC 57.26/58.77 with ErrorGap 0 while vanilla PAC fails.
- Audit jobs `4783cc76-872` and `e1e94cb0-115`: better variants score higher, red-team shortcuts S1-S11 closed or failed, one-line-rule shortcuts fail or rank below; see HARDENING.md.

## Stop Justification
- Completed at milestone `core_claim_plus`.
