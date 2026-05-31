# Verification Report

## Initial Assessment

The workspace started at `core_claim_plus` with a working synthetic trace reproduction of the paper's group-conditional routing claim. The claimed milestone is justified: prior job `8f18092a-02b` validated the known-group and learned-group pipeline, and continuation job `1f676a35-f19` validated the added joint learned-group variant with `scripts/run.sh` returning exit code 0.

## Issues Found

- Minor: `scoring/EXPERIMENTS.md` and `scoring/TARGETS.md` still mentioned reproduced implementation variants in method-agnostic or method-safe guidance.
- Minor: `briefing/evaluation.md` described learned-group handling too specifically for a from-scratch-facing problem document.
- Minor: `scoring/reference.json` included additional gym-hardening metrics that are not paper-reported, but did not explain why reference results omit them.
- Cosmetic/infrastructure: tracked root files `README.md`, `manifest.json`, and `trajectory/*.jsonl` appear dirty because local system-managed paths are device-backed or read-only. A targeted `git restore` failed with `Device or resource busy` / `Read-only file system`. These paths are unrelated to the benchmark code and were not committed.

## Fixes Applied

- Reworded `scoring/EXPERIMENTS.md` and `scoring/TARGETS.md` to describe the experiment objective without naming method variants.
- Reworded `briefing/evaluation.md` to describe generic submitted routing artifacts and learned-group metadata.
- Added a `notes` field to `scoring/reference.json` documenting that Error, ErrorGap, and STP are paper-reported, while group-balance and minimum-savings metrics are additional gym scoring metrics computed from artifacts.
- Removed local Python cache directories.
- Re-ran `python validate.py --compare`, `bash scripts/evaluate.sh`, `bash scripts/evaluate_train.sh`, and `bash scripts/evaluate_test.sh`; all passed.

## Final Judgment

The workspace is ready to serve as a research gym in both improve and from-scratch modes. The problem-facing documents are method-agnostic, evaluation is separated from `method/`, scoring includes both risk-control and efficiency metrics, train/test scoring artifacts are present and independent, and the packaged reproduction has been validated in the container.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: medium
- Key limitation: The benchmark uses deterministic synthetic reasoning traces because the paper's original paired LLM traces were not released.
