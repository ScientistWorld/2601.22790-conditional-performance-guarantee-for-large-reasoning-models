# Progress

## What Works

- The paper's routers are implemented behind a request/response interface in `method/gpac.py`, with the
  baseline in `baseline/pac.py`:
  - PAC (baseline);
  - G-PAC (Algorithm 1 importance-sampled CLT UCB plus Algorithm 2 per-group thresholds);
  - C-PAC (1D k-means with k = 3, split and joint).
- The evaluators (`eval/train/`, `eval/test/`, independent code) work as follows:
  - they run every registered router on fresh calibration draws from synthetic deployment settings;
  - they score the true group-conditional risk and token savings exactly;
  - they apply gates: well-formed and deterministic output, the paper's ErrorGap = 0, and no less safe
    than the published method per group.
- The hidden test settings and seeds live only in `eval/test/`.

## Results (hidden test, 500 calibration draws per setting)

- **known_groups:** G-PAC saves 47.18% of tokens, per-trial gap 0.489, ErrorGap 0. Vanilla PAC fails
  (ErrorGap 7.86 pp).
- **learned_groups:** split C-PAC 57.26 / 0.260 and joint C-PAC 58.77 / 0.182, both with ErrorGap 0.
  Vanilla PAC fails (4.76 pp).
- The paper's claim reproduces in the paper's direction: group-aware calibration removes the group
  violations that marginal PAC leaves, while keeping substantial savings.
- Headroom: oracle savings are 54.77 (known groups) and 62.93 (learned groups). A correct-variance UCB
  variant beats the reference by +2.68 savings with a lower gap.

## Deviations from Paper

- The paper's Qwen/Llama traces are unavailable, so the benchmark uses synthetic settings.
- Calibration sets are scaled up to 1,500–6,000 rows, and each known-groups setting has one small
  category.
- Joint C-PAC omits the paper's unspecified δ(n,k) term.
- See `HARDENING.md` for details and for the audit of shortcuts and variants.
