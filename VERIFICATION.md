# Verification Report

## Initial Assessment

The workspace already had a working reproduction with scheduler validation for the packaged synthetic trace benchmark. The claimed milestone was justified by prior container job `8f18092a-02b`: the population-level baseline retained a conditional error gap, while the reproduced group-sensitive methods reached zero measured gap with positive token savings.

## Issues Found

- Minor: `briefing/evaluation.md`, `scoring/EXPERIMENTS.md`, `scoring/TARGETS.md`, and `scoring/CONSTRAINTS.md` leaked reproduced method names in files intended to be method-agnostic or method-safe.
- Minor: `eval/` special-cased learned-group scoring by one reproduced method name instead of by the generic artifact contract.
- Minor: `scoring/reference.json` declared nonzero-coefficient group-balance metrics that the main `scoring/scores.json` did not yet report.
- Cosmetic: stale Python caches and temporary trace files were present locally.

## Fixes Applied

- Reworded method-agnostic and method-safe documentation to describe the routing task, artifact contract, and metrics without naming the paper methods.
- Updated standalone, train, and test evaluators so learned-group scoring is triggered by reported calibration centers, not by a hardcoded method name.
- Updated `eval/evaluate_routes.py` and regenerated `scoring/scores.json` so the main scores include `balanced_error_pct`, `worst_group_error_pct`, and `min_group_saved_token_pct`.
- Removed local Python cache files and temporary trace sweeps.
- Re-ran `bash scripts/evaluate.sh` and `python validate.py --compare`; all checks pass.

## Final Judgment

The workspace is ready to serve as a research gym in both improve and from-scratch modes. The problem-facing documentation and evaluator are method-agnostic, the scoring contract includes benefit and constraint metrics, and the existing results provide a nontrivial baseline to improve.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: high
- Key limitation: The benchmark uses deterministic synthetic reasoning traces because the paper's original paired LLM traces were not released.
