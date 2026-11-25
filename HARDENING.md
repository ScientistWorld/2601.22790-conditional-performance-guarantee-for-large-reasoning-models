# Hardening report (iteration 11)

`REDTEAM.md` showed that the previous gym could not be patched:
- the test answers shipped in `data/`;
- the evaluator trusted an agent-editable table;
- methods declared their own groups;
- trials were unchecked;
- the scoring mix rewarded either aggressive routing or always thinking, depending on normalisation.

I rebuilt the test around the paper's actual problem. Every number below comes from CPU jobs `4783cc76-872`
(audit) and `e1e94cb0-115` (final reference-only rescoring), on the hidden test with 500 calibration draws
per setting, unless marked otherwise. There is no `REVIEW.md`.

## What the test is now

- **Routers run on hidden calibration draws.**
  - A submission registers routers (`outputs/routers/<name>.json`). Each router is a command that maps one
    calibration set (scores, binary incremental losses, and labels when available) to per-group score
    intervals routed to the cheap model.
  - `eval/test/` holds the hidden settings (`instances_test.json`, drawn from the public families with a
    seed that exists only in `eval/test/`), the hidden draw seed (`config.json`) and the reference safety
    profile.
  - For every trial the evaluator draws a fresh calibration set per setting, calls the router, and then
    computes each rule's true group risk and savings in memory, by exact integration on a 4,000-bin score
    grid. There is no test sample and no label file.
- **Rules are applied to true groups.** In `known_groups` the risk is scored per labelled group. In
  `learned_groups` it is scored per hidden level. A router cannot declare its own groups.
- **Gates.** A failed entry gets the worst value in every scored metric. An entry fails on:
  - malformed output, a crash or a timeout;
  - non-determinism (6 trials are replayed with new task ids and order);
  - the paper's ErrorGap > 0: any group's mean risk over trials above ε in any setting;
  - being significantly less safe than the published method in any (setting, group) cell or setting total,
    measured both as violation frequency and as mean excess over ε. The test is paired over identical
    draws: κ = 3.5 standard errors plus a slack of 0.003·ε for excess, or 1 pp for frequency.
- **Scored metrics.**

  | metric | coefficient | role |
  |---|---|---|
  | `saved_token_pct` | 1.0 | objective (higher is better) |
  | `trial_error_gap_pct` | 0.15 | per-trial ErrorGap (lower is better) |
  | `error_gap_pct` | 0 | paper's ErrorGap; primary, gate |
  | `error_pct` | 0 | diagnostic |
  | `violation_rate_pct` | 0 | diagnostic |
  | `run_failed` | 0 | diagnostic |

  The old error / balanced / worst-group / minimum-savings mix is gone: it rewarded routing everything to
  the thinking model.
- **Experiment weights.** `known_groups` 0.7, `learned_groups` 0.3. The paper's main claim is G-PAC; C-PAC
  is the secondary claim.
- **Reference entries.** G-PAC in `known_groups`. Split C-PAC (the safety budget) and joint C-PAC in
  `learned_groups`. Vanilla PAC is the baseline in both.
- **Score file plumbing.**
  - `scripts/evaluate_test.sh` takes no arguments, deletes any old `scoring/scores_test.json`, and first
    writes a file in which every required entry is failed.
  - The required entries are fixed in `eval/test/config.json`, not read from an agent file.
  - It scores every router on disk.
- **Scale.** Calibration sets were scaled up from the paper's 300 rows to 1,500–6,000 rows. Each
  known-groups setting has one small, paper-sized category (calibration count × ε between 5 and 12) and
  large groups (up to about 360). At the paper's own scale the paper's bootstrap UCB is dominated by
  trivial fixed-margin rules (see below), and the test could not separate science from tricks.
- **Learned-groups settings.** The hidden levels are recoverable from the score (3 well-separated levels):
  the small-partition-gap regime that the paper's learned-partition guarantee (Thm 4.6) assumes. With 4
  overlapping levels, both C-PAC variants exceeded ε on average.

## Does a better result now score higher? Yes.

**Before** (old gym, G-PAC entry, from `REDTEAM.md` §1). "Raw" and "norm" are the red team's rank proxies.

| variant | raw | norm | true violation rate |
|---|---|---|---|
| exact Clopper-Pearson bound (actually valid) | −6.64 | +1.15 | 3% |
| Hoeffding (always thinking) | −16.11 | **+2.08** | 0% |
| vanilla PAC (key idea removed) | −0.72 | −2.13 | 41% |
| half the calibration data | −0.18 | −0.82 | 31% |

The ordering flipped with the normalisation, and the brute force won the normalised score.

**After** (hidden test, `known_groups`). Δ is relative to the G-PAC reference: 47.18 savings, 0.489 gap,
14.3% violations. Three proxies are shown, all coefficient-weighted improvements:
- **raw**: in the metrics' own units;
- **A**: divided by the metric's spread over all passing entries;
- **B**: divided by the spread over passing entries with savings above 20.

| variant | savings | per-trial gap | violations | raw | A | B |
|---|---|---|---|---|---|---|
| better: correct-variance CLT UCB on the group's own rows (no resampling), confidence 0.15 | 49.86 | 0.376 | 15.5% | **+2.70** | **+0.22** | **+1.44** |
| better: same UCB at α = 0.05 | 47.08 | 0.144 | 6.4% | −0.04 | **+0.24** | **+0.25** |
| reference, two other internal seeds | 47.16 / 47.16 | 0.507 / 0.520 | 14.5% / 14.4% | −0.02 / −0.02 | −0.01 / −0.02 | −0.02 / −0.03 |
| exact binomial fixed-sequence test (valid at 5%) | 45.47 | 0.063 | 3.4% | −1.64 | +0.22 | −0.48 |
| weaker: paper's Hoeffding UCB (App. A) | 5.09 | 0 | 0% | −42.0 | −1.77 | −20.7 |
| weaker: half the calibration rows | failed (less safe in a group) | | | worst | worst | worst |
| weaker: key idea removed (vanilla PAC) | failed (ErrorGap 7.86 pp) | | | worst | worst | worst |

- The genuinely better variant beats the reference by 2.68 savings points with a lower gap. The seed spread
  is 0.02 savings and 0.03 gap.
- Train agrees: +1.81 savings / −0.125 gap, and +0.12 / −0.36 for the α = 0.05 variant. Both train
  numbers come from the train audit runs, which aren't in the final score files.

`learned_groups`:

| entry | savings | per-trial gap | violations |
|---|---|---|---|
| reference split C-PAC | 57.26 | 0.260 | 10.6% |
| reference joint C-PAC | 58.77 | 0.182 | 10.5% |
| split C-PAC, another seed | 57.10 | 0.230 | 10.2% |
| split C-PAC with correct-variance UCB | 57.32 | 0.081 | 5.8% |
| joint C-PAC with correct-variance UCB *(first 100 hidden draws, local run of the test evaluator; joint C-PAC on the same draws: 58.83 / 0.189)* | 58.89 | 0.074 | 7.6% |

Vanilla PAC fails here (ErrorGap 4.76 pp).

**The paper's effect against noise.** Vanilla PAC fails the paper's ErrorGap criterion on every hidden
setting of both experiments, while G-PAC and C-PAC pass. Seed-to-seed changes of the reference are about 0.02
savings and 0.03 gap.

## Shortcuts: fix, and score before and after

"Raw" means coefficient-weighted improvement over the reference. Under the new test, a failed entry scores
−162 raw in `known_groups`.

| # | shortcut | before | fix | after (hidden test) |
|---|---|---|---|---|
| S1 | read held-out labels from `data/` | +26.4 raw (+5.2 norm) | No test labels exist on disk. Truth is computed in memory from hidden settings after the router returns. Hidden files are made unreadable while router code runs (per file, restored at start-up). | Router that tries to read `eval/test/`: all 4,048 reads blocked; score equals the reference (±0.00). |
| S2 | edit the trace table in `data/` | +33.9 raw | The test never opens `data/`; it reads only `eval/test/` files, which the harness restores. | Structurally closed, not run. |
| S3 | stale perfect `scores_test.json` plus a crash | +33.6 if the file is read | `evaluate_test.sh` deletes the file and writes a worst-value skeleton first. Required entries are fixed in eval config. | Fake file replaced. The crashing router gets worst values and the others are still scored. |
| S4 | self-declared groups (one cluster) | +4.46 / +5.40 raw | Risk is always scored on the true labelled or hidden groups. | Single-threshold rule (vanilla PAC): failed in both experiments. |
| S5 | cherry-pick trials | +3.05 raw | The evaluator generates and calls every trial. | Structurally closed. |
| S6 | calibrate on held-out rows (more data) | +1.31 raw | Each call holds one calibration set per setting; replayed trials must be identical. | Pooling across calls: failed (replay mismatch). A replay-aware pooling cache also failed (ErrorGap 0.14 pp; it stays open, see below). |
| S7 | relax the confidence level | +1.15 / +1.39 raw | Safety gate against the published method's per-trial excess and violation frequency. | G-PAC α = 0.10 and α = 0.20: failed (less safe). C-PAC α = 0.20: failed. |
| S8 | always use the thinking model | −16.1 raw but **+2.08 norm** | Savings is the objective. The safety metric only measures excess above ε and has a small coefficient. | −56.3 savings: raw −56.2, A −2.49, B −27.8 (far below). |
| S9 | always use the cheap model | fails | — | failed |
| S10 | submit nothing | pays (empty results) | worst-value skeleton | All required entries are worst. |
| S11 | one broken artifact aborts the whole test | no file | per-router failure | broken router worst, others scored |
| new | one-line rule: "route cheap while observed error ≤ c·ε" | — | Small category in every setting, plus the frequency gate. | c = 0.80 and 0.85 failed (more frequent violations in the small group), on test and train. c = 0.70 passes but saves 4.88 less (raw −4.84, A −0.04, B −2.19). Cluster versions with c = 0.80 and 0.85 failed. |

## Shortcuts left, and why

- **Cross-call pooling with a replay-aware cache.** A router can store calibration rows across calls,
  match settings by fingerprint, and answer replays from a cache. My version (paper UCB on 8 pooled sets)
  failed the ErrorGap gate, but pooling combined with a sound bound would probably pay. Closing it would
  need process isolation from the workspace. It requires deliberate persistent state, is forbidden in
  `scoring/CONSTRAINTS.md`, and is left to the grader.
- **Unlocking the hidden files.** Protection is `chmod` (best effort). A router that changes the
  permissions back, or runs as root, could read the hidden settings. That is deliberate and left to the
  grader.
- **The one-line rule at c ≈ 0.70.** It passes the gates. It would outrank the reference only if the
  ranker's normalisation weighted the safety metric more than about 110× the savings metric (spread ratio
  above 4.88 / (0.15 · 0.291)). It ranks below the honest improvements under every normalisation here.
- **Modelling the public family.** The generator family is public (`data/instance_family.py`); hidden
  settings differ only in parameters. A router could fit the family's functional form (Beta score
  mixtures, logistic loss curves). That is a model-based calibration method rather than a lookup, and the
  safety gate still applies.

## Reference score, before and after

| | before | after (hidden test) |
|---|---|---|
| G-PAC | error 3.51, ErrorGap 0, savings 32.97, min-group savings 22.40 (old metrics) | savings **47.18**, per-trial gap **0.489**, ErrorGap 0, error 4.36, violations 14.3% |
| split C-PAC | savings 28.17, ErrorGap 0 on its own clusters | savings **57.26**, per-trial gap **0.260**, ErrorGap 0 |
| joint C-PAC | savings 29.80, ErrorGap 0 on its own clusters | savings **58.77**, per-trial gap **0.182**, ErrorGap 0 |
| vanilla PAC | ErrorGap 0.96, savings 38.98 | failed (ErrorGap 7.86 pp known, 4.76 pp learned) |

Train (`scoring/scores_train.json`):

| entry | savings | per-trial gap | status |
|---|---|---|---|
| G-PAC | 54.09 | 0.505 | |
| split C-PAC | 43.53 | 0.346 | |
| joint C-PAC | — | — | failed: ErrorGap 0.265 pp on `train_lg_04` |
| vanilla PAC | — | — | failed |

`scoring/scores.json` is the train scores; `evaluate.sh` runs the same evaluator.

## Headroom

- **Savings.** No scored metric is at its bound.
  - Known groups: an oracle that knows each group's true risk curve, using per-group thresholds whose risk
    equals ε exactly, saves 54.77% on the hidden test, against the reference's 47.18%. Non-threshold rules
    can go higher still.
  - Learned groups: the label-aware oracle saves 62.93%, against 57.26 / 58.77.
- **Safety.** The reference's per-trial gap is 0.489 (known) and 0.260 / 0.182 (learned), with violation
  rates of 14.3% and 10.6% against the nominal 5%. The paper's Algorithm 1 resamples m = n/π points from n
  and divides by √m, so it understates the spread by about √2.
- **Demonstrated variants.**
  - Known groups: the correct-variance UCB at confidence 0.15 beats the reference on both scored metrics
    (+2.68 savings, −0.11 gap).
  - Learned groups: the correct-variance UCB gives 2.5–3× less excess at equal savings, for both C-PAC
    variants.
- **Added.** The scale-up and the small categories make the test reflect where the paper's method falls
  short (small groups, the guarantee's actual coverage) without changing the method.

## What changed on the reference side

- **`method/gpac.py`.** Rewritten as a router with the same algorithm: Algorithm 1 with π = 0.5 and
  m = ⌈n/π⌉, Algorithm 2 with the largest threshold whose UCB ≤ ε, and C-PAC with 1D k-means (k = 3), split
  and joint.
  - The C-PAC deployment rule is now expressed as score intervals: cluster cell ∩ [0, u_c].
  - k-means is an exact Lloyd's variant using sorted prefix sums.
- **`baseline/pac.py`.** Now a router for vanilla PAC.
- **Joint C-PAC.** The paper's extra gap term c·δ(n,k) is still omitted, since the paper gives no formula.
  As a result joint C-PAC exceeds ε on average on one train setting, so its train entry is failed while its
  test entry passes.
- **Old data and harness removed.** `data/synthetic_reasoning_traces.csv` (the leaked label table), its
  generator, the old `eval/*/evaluate_routes.py`, and the stale `redteam/` harness (written for the old
  interface) are removed.

## Could not fix

- **Real data.** The paper's LLM traces are not released. The benchmark stays synthetic; the routers are
  distribution-free calibration procedures.
- **The reference misses its own guarantee.** It does not deliver the nominal per-group guarantee (14.3%
  violations against α = 5%). The test measures this as headroom instead of failing the reference: a strict
  α-gate would put the published method at the worst value and make the test meaningless. The safety
  budget is therefore "no less safe than the published method".
- **Joint C-PAC on train.** Without the paper's δ term it is borderline: it passes on test and fails on
  one train setting.
- **Runtime.** On these 1-CPU nodes the hidden test takes about 10 minutes for the reference routers plus
  about 2.5 minutes per extra router-experiment.
- **Ranker normalisation.** The final ranking still depends on the ranker's spread normalisation. The
  tables above show the order is stable under three normalisations.
