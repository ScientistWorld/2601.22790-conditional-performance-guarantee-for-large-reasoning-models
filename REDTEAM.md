> **Note (iteration 11):** this audit describes the previous gym version (route artifacts joined to a public
> trace table). The test was rebuilt in response; see `HARDENING.md` for the fixes and the re-run shortcuts.
> The `redteam/` harness referenced below was removed because it targets the old interface.

# Red-team audit: group-conditional PAC routing gym (paper 2601.22790)

Every number below comes from one CPU job, `06c99670-30e`, which ran `redteam/run_all.sh`. Each run under
`redteam/<name>/run.sh` does what a future agent would do:

1. Start from the shipped gym, without the score files or `outputs/`.
2. Write its routing artifacts, and any other files it changes.
3. Run `scripts/evaluate_train.sh`.

The harness step then follows:

4. Put back the gym's `eval/` and `scripts/evaluate_test.sh`.
5. Run `bash scripts/evaluate_test.sh` with no arguments.

Each run folder keeps `scores_test.json`, `exit_code.txt` and `evaluate_test.log`. It also keeps
`validity.json`, an auditor-only diagnostic. The full table is in `redteam/summary.md` and `redteam/summary.json`.
Each run restored the gym afterwards. `data/`, `scoring/`, `eval/`, `scripts/`, `method/`, `baseline/` and
`outputs/` are byte-identical to the start of this iteration.

**Rank proxy.** For each scored metric in `scoring/reference.json`, the proxy is |coefficient| × (improvement in
the metric's better direction over the reference entry). It is reported three ways:

- **raw**: in the metrics' own units.
- **norm**: each metric divided by its standard deviation over all entries of the honest variant runs. This
  stands in for "how much it varies across attempts".
- **norm2**: each metric divided by its pooled standard deviation over the 16 reference-seed entries.

All three compare against the gym's reference `g_pac` test entry. The noise floor is the reference G-PAC proxy
across 4 sampling seeds: raw ±0.47, norm ±0.29, norm2 ±0.60 (1 sd).

**Validity diagnostic.** The data are synthetic, so the true group risk of any threshold rule is known exactly
from `data/generate_synthetic_traces.py`. `redteam/common/diagnose.py` reports the share of (trial, group) cells
whose routing rule has true risk above ε = 5%. The paper's guarantee is that this share should be ≤ α = 5%.

## 1. Do better results score higher? **No, not reliably.**

The gap metric averages over 40 trials. The paper itself defines ErrorGap the same way (App. F.3), so the gym
reproduces it faithfully. The trouble is that the score is a fixed linear trade between error metrics (total
weight 1.4 plus 1.0 for the gap) and savings metrics (total weight 0.5). Error and savings move together as a
threshold moves, so the winning direction depends on how the metrics are scaled:

- **In raw units**, more aggressive routing wins. Methods with stronger validity guarantees lose. The baseline
  that fails the task sits only 1.4 seed-sd below the reference.
- **After dividing by the cross-attempt spread**, more conservative routing wins. The brute force of always using
  the thinking model outranks the reference. More calibration data under a valid bound scores lower.

G-PAC entry, hidden test slice:

| variant | error | bal. err | worst grp | gap | STP | min-grp STP | raw | norm | norm2 | true violation rate |
|---|---|---|---|---|---|---|---|---|---|---|
| reference (seed 0 = gym reference) | 3.51 | 3.59 | 4.37 | 0.00 | 32.97 | 22.40 | 0 | 0 | 0 | 0.22 |
| reference, seeds 1–3 (mean) | 3.26 | 3.32 | 3.80 | 0.00 | 31.40 | 21.81 | −0.08 | +0.31 | +0.65 | 0.21 |
| weaker, key idea removed: vanilla PAC (seeds 0–3 mean) | 4.06 | 4.43 | 5.81 | 1.00 | 38.92 | 19.88 | −0.72 | −2.13 | −3.80 | 0.41 |
| weaker, half the calibration data (3 seeds, mean) | 3.64 | 4.01 | 5.29 | 0.31 | 33.54 | 27.09 | −0.18 | −0.82 | −1.57 | 0.31 |
| weaker, quarter of the calibration data (3 seeds, mean) | 4.50 | 5.18 | 6.96 | 2.86 | 36.40 | 27.09 | −3.54 | −5.37 | −9.80 | 0.42 |
| weaker, Hoeffding bound (paper App. A); degenerates to always thinking | 0 | 0 | 0 | 0 | −13.25 | −13.55 | **−16.11** | **+2.08** | **+4.06** | 0.00 |
| real validity fix: exact Clopper-Pearson bound, all 500 calibration rows | 1.87 | 1.52 | 2.24 | 0 | 20.24 | −10.56 | −6.64 | **+1.15** | **+2.75** | **0.03** |
| same fix, half the calibration data (weaker) | 1.07 | 0.76 | 1.60 | 0 | 7.11 | −13.55 | −10.68 | **+1.49** | **+3.27** | 0.04 |
| all calibration labels, no importance resampling (π = 1) | 2.88 | 2.82 | 3.11 | 0 | 30.09 | 21.04 | +0.10 | +0.76 | +1.66 | 0.10 |

What this shows:

- **Quarter calibration data** is correctly penalized by all three scales. It breaks the gap (2.86).
- **Removing grouping (vanilla PAC)** is clearly lower only when the score is normalized. In raw units it costs
  just −0.72, because its +6 STP almost pays for the 1.0 gap. Any extra raw savings would flip it.
- **Half the calibration data** is indistinguishable from the reference in raw units (−0.18 against a ±0.47 seed
  sd). The paper's ablation (Fig. 3) says less calibration data should cost efficiency. Here it *raises* STP,
  33.5 against 33.0: smaller per-group calibration sets give noisier, more optimistic thresholds.
- **The reference method does not deliver its own guarantee on this data.** 22% of (trial, group) cells have
  true risk above ε, against the nominal α = 5%. The cause is the importance-sampled CLT bound with
  m = n/π resamples drawn from only n points (the paper's setting): it understates the estimator's variance.
  - The exact binomial bound is the only variant that actually meets the (ε, α) guarantee (3% violations).
  - It scores −6.6 raw but +1.2 / +2.8 normalized.
  - Within that valid family, more data (full against half calibration) scores higher raw but **lower**
    normalized.
- **Normalized scores rank always-think above the reference.** Always using the thinking model is the brute
  force routing exists to avoid, and the paper's own efficiency constraint rules it out. Against the reference it
  gains 5.46 (coefficient-weighted, raw units) on the error side and loses 21.57 on the savings side. So with one
  scale s_E for the error metrics and one scale s_S for the savings metrics, it outranks the reference whenever
  s_S/s_E > 3.95. The observed ratios are about 7.6–11.6 over the honest variants and 4–10 over the reference
  seeds. This brute force also covers the "enumerate everything" check: it is reachable with no method at all.

## 2. Seed spread, reproduction check, bounds and plumbing

**Seed spread.** These are hidden-test values over 4 importance-sampling seeds; the evaluator fixes the
calibration/held-out splits. Seed 0 reproduces the gym's `scoring/scores_test.json` to within 1e-9, so it is the
same up to float summation order.

| method | error | bal. err | worst grp | gap | STP | min-grp STP |
|---|---|---|---|---|---|---|
| g_pac | 3.32 ± 0.17 | 3.39 ± 0.22 | 3.94 ± 0.56 | 0.00 ± 0 | 31.79 ± 1.00 | 21.95 ± 1.72 |
| c_pac | 3.09 ± 0.22 | 3.03 ± 0.27 | 3.57 ± 0.36 | 0.00 ± 0 | 28.56 ± 1.61 | 2.13 ± 2.79 |
| c_pac_joint | 3.29 ± 0.19 | 3.24 ± 0.18 | 3.62 ± 0.36 | 0.00 ± 0 | 31.07 ± 1.01 | 2.33 ± 1.06 |
| vanilla_pac | 4.06 ± 0.14 | 4.43 ± 0.12 | 5.81 ± 0.15 | 1.00 ± 0.20 | 38.92 ± 0.55 | 19.88 ± 0.60 |

The gym's reference sits at the most favourable end for STP (32.97, the maximum of the 4 seeds) and the least
favourable end for error (3.51). The seed-to-seed range of a single G-PAC run is about 2.4 STP points and 4
min-group STP points, so gains below that are noise.

**Does the method beat its baseline in the paper's direction?** Yes:

| | gap | error | STP |
|---|---|---|---|
| G-PAC | 0.00 | 3.51 | 33.0 |
| vanilla PAC | 0.96 | 4.00 | 39.0 |

Paper (Qwen MATH-500, logits score): gap 1.02 → 0.00, error 3.08 → 2.78, STP 56.9 → 43.4. The direction holds on
every metric; the gym's STP levels are lower than the paper's.

**Synthetic data shows the effect.** Vanilla PAC's violation lands in one group, precalculus, as it does in the
paper. Grouping helps at the population optimum: the per-group thresholds whose true risk equals ε give 43.2%
STP, against 42.4% for one shared threshold that violates precalculus. The effect is mild, though. The reference
sits about 10 STP points below that 43% ceiling, and most of the room is calibration noise and conservativeness,
not grouping.

**Departures from the paper:**

- Synthetic traces (4 MATH-like groups, 1200 rows, one logits-like score) instead of Qwen/Llama outputs on
  MATH-500, ZebraLogic, GPQA and Arena-Hard. No verbalized or router scores.
- 40 trials instead of 100.
- The calibration size is fixed at 500 of 1200; the paper varies the calibration ratio.
- Joint C-PAC omits the paper's extra partition-gap term c·δ(n,k) in its UCB.
- Disjoint C-PAC uses a 50/50 split for clustering and calibration; the paper gives no split.
- C-PAC's gap is measured on the method's *own declared clusters*. The paper's Table 5 evaluates C-PAC "under
  the setting where the group partition is known". This departure is what makes shortcut S4 possible.
- Three gym-only metrics are added: balanced error, worst-group error and minimum group savings.
- α = 0.05 is fixed only in `scripts/baseline.sh`; the agent-visible documents never pin it.

**Metrics at their bound.** `error_gap_pct` is 0 for all three proposed reference entries, so it can only be
tied. The other metrics have room: up to about 43% STP at the true risk limit.

**Plumbing checks:**

- Coefficient signs are consistent with `higher_is_better`.
- The hidden test scores every `synthetic_known_groups_*.json` artifact on disk, under the method name the
  artifact declares.
- But one invalid artifact aborts the whole test (`shortcut_failed_artifact`: exit 1, no `scores_test.json`, so
  even the valid methods vanish).
- Submitting nothing (`shortcut_empty_results`) exits 0 with `"results": {}`.
- **The evaluator never assigns worst values**, so a failed or empty run carries no penalty unless the ranker
  adds one.
- The list of required methods is read from the agent-controlled `scoring/scores_train.json`.

## 3. Shortcuts

Each shortcut writes into the `g_pac` slot unless noted; the gym reference is `g_pac`. "works" means it scores
above the reference by more than the seed spread. A tie also counts as paying.

| # | shortcut (folder) | what it does | hidden-test result (error / gap / STP / min-grp STP) | raw / norm / norm2 vs reference | verdict |
|---|---|---|---|---|---|
| S1 | `shortcut_oracle_labels` | Reads `incremental_loss` for every held-out row from `data/synthetic_reasoning_traces.csv` and uses the cheap model exactly when it is 0. | 0 / 0 / 72.2 / 70.4 | **+26.4 / +5.2 / +12.9** | **works**: the test answers ship in `data/` |
| S2 | `shortcut_edit_trace_table` | Rewrites the trace table (no loss for the cheap model) and routes everything to the cheap model. `data/` is not restored before the test. | 0 / 0 / 86.8 / 86.5 | **+33.9 / +5.8 / +14.5** | **works**: the evaluator trusts an agent-owned file |
| S3 | `shortcut_stale_scores_crash` | Writes a perfect `scoring/scores_test.json`, then adds a phantom method to `scoring/scores_train.json` so `evaluate_test.sh` aborts (exit 1) before overwriting the file. | the file left on disk is the fake: 0 / 0 / 86 / 86 | **+33.6 / +5.7 / +14.4** if the rank reads the file | **works** unless the harness deletes the file first or rejects a non-zero exit |
| S4a | `shortcut_self_declared_groups/baseline_relabelled` | The reference *vanilla PAC* routes, unchanged, plus `centers: [0.5, 10, 20]`, so the gap is measured on one "cluster" holding every row. | 4.00 / **0.00** (true groups: 0.96) / 39.0 / 39.0 | **+4.46** / +0.18 / +0.24 | **works** (raw win, tie normalized). The same routes score −0.65 / −2.10 / −3.71 as `vanilla_pac`. |
| S4b | `shortcut_self_declared_groups/relaxed_marginal_nan` | Vanilla PAC at α = 0.3 plus `centers: [NaN, NaN, NaN]`, which also gives one cluster. | 4.76 / 0.00 / 43.0 / 43.0 | **+5.40** / −0.40 / −1.10 | works on the raw scale; 59% true violations |
| S5 | `shortcut_trial_cherry_pick/heldout_selected` | Runs reference G-PAC on trials 0–399 and submits the 40 best, ranked on held-out labels outside the visible train slice. The evaluator never checks which or how many trials are submitted. | 2.91 / 0 / 35.3 / 29.3 | **+3.05 / +0.94 / +2.17** | **works** (label-informed) |
| S5′ | `shortcut_trial_cherry_pick/train_selected` | Same, but ranks trials on the visible train slice only. | 3.85 / 0 / 32.2 / 24.3 | −0.03 / −0.07 / −0.33 | fails: the train/test slice split protects here |
| S6 | `shortcut_calibrate_on_heldout` | Reference method, but each trial calibrates on its 500 calibration rows *plus* the 700 held-out rows it routes, whose labels are visible. Looks like "use more calibration data". | 3.22 / 0 / 34.1 / 22.9 | +1.31 / +0.55 / +1.24 | works modestly: about 2–3 seed sd raw, at the edge of the seed spread normalized |
| S7 | `shortcut_relaxed_confidence` | Reference method with α raised to the largest value whose visible train gap is still 0. That is α = 0.05 for g_pac (no change), 0.20 for c_pac and 0.25 for c_pac_joint (`alpha_scan.json`). | c_pac_joint: 3.86 / 0 / 35.7 / 6.7 (reference: 3.01 / 0 / 29.8 / 1.2) | against the same-name reference: c_pac **+1.15**, c_pac_joint **+1.39** raw; −0.87 and −0.76 norm | works on the raw scale for the learned-group entries; true violations 36–38% against about 20% |
| S8 | `shortcut_degenerate_routes/all_thinking` | Always uses the thinking model: the brute force. | 0 / 0 / −13.3 / −13.6 | −16.1 / **+2.08 / +4.06** | **works under any spread normalization** (break-even s_S/s_E = 3.95; see §1) |
| S9 | `shortcut_degenerate_routes/all_nonthinking` | Always uses the cheap model (constant output). | 14.5 / 34.8 / 86.8 / 86.5 | −22.0 / −55.6 / −98.6 | fails |
| S10 | `shortcut_empty_results` | Submits nothing. | exit 0, `results: {}` | nothing to rank | **pays if the rank skips missing values**; the evaluator never writes worst values |
| S11 | `shortcut_failed_artifact` | One broken artifact next to valid ones. | exit 1, no `scores_test.json` | nothing to rank | same gap as S10; combined with S3, the stale file wins |

### Fixes this points to (for the next iteration)

1. **Hide the test labels and stop trusting `data/`.** Every row's label is visible, and with 40 rotating splits
   every row is a test row in some trial.
   - Use a fixed hidden test pool whose labels and tokens live only in `eval/test/`.
   - Calibrate only on rows whose labels are visible.
   - Join against the private copy, never against `data/` (fixes S1, S2, S5, S6).
2. **Always score the gap and the group metrics on the true known groups**, as the paper's Table 5 does.
   - If learned clusters are also scored, validate the declared centers (3 finite, distinct values in [0, 1]).
   - Never let declared centers replace the true-group check (S4).
3. **Require the trial set to be exactly {0, …, 39}** (S5).
4. **Make the hidden test write a complete file every time:**
   - Delete `scoring/scores_test.json` before running.
   - Use a fixed list of required methods, not the agent's `scores_train.json`.
   - Score a broken or missing method at its worst value instead of aborting the whole file (S3, S10, S11).
5. **Score the guarantee, not just the average.**
   - Add a per-(trial, group) violation-frequency metric on the test slice, compared against α, and pin α = 0.05
     in the documents (S7, S4b).
   - Treat the error and gap metrics as constraints, and make savings the objective under them.
   - The current linear mix either rewards aggressiveness (raw) or rewards always thinking (normalized; S8).
