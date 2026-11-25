# Reproduction Checklist

## Briefing
- [x] `briefing/problem.md` (method-agnostic)
- [x] `briefing/evaluation.md` (method-agnostic; router interface, metrics, gates)
- [x] `briefing/method.md`
- [x] `briefing/overview.md`

## Scoring
- [x] `scoring/reference.json`: paper numbers under `_paper_reported`; ErrorGap = 0 claims as results
- [x] `scoring/scores.json`, `scores_train.json`, `scores_test.json` from reference-only runs
- [x] `scoring/EXPERIMENTS.md`, `TARGETS.md`, `CONSTRAINTS.md`, `DIRECTION.md`
- [x] `python validate.py --post-design` passes

## Code
- [x] Evaluators in `eval/train/` and `eval/test/` (independent; no `method/` imports)
- [x] Hidden settings, seeds and the reference safety profile only in `eval/test/`
- [x] Method routers in `method/gpac.py`; baseline router in `baseline/pac.py`

## Scripts
- [x] `scripts/download.sh` (regenerates the public instances; no external artifacts)
- [x] `scripts/baseline.sh`, `scripts/method.sh`, `scripts/register_router.sh`
- [x] `scripts/evaluate.sh`, `evaluate_train.sh`, `evaluate_test.sh` (no arguments)
- [x] `scripts/reproduce.sh`, `scripts/run.sh` (end to end)

## Environment
- [x] `environment/container.def` + `environment/setup.sh` (standard library only)

## Milestones
- [x] `core_claim_plus`: G-PAC (known groups) and C-PAC (learned groups) remove the group violations that vanilla PAC leaves, with substantial token savings, on the hidden test
