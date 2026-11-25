# Overview

- **Paper ID:** 2601.22790
- **Title:** Conditional Performance Guarantee for Large Reasoning Models
- **Domain:** Efficient LLM reasoning / statistical risk control
- **TL;DR:** Calibrate thinking/non-thinking routing thresholds per group, so that cheap answers save
  tokens without exceeding a group-level risk tolerance.

## Short Summary

Large reasoning models are accurate but expensive. Marginal PAC routing reduces cost, but its single
population-level guarantee can hide failures on specific subgroups. The paper proposes:
- **G-PAC** for known groups;
- **C-PAC** for groups learned by clustering uncertainty scores.

Both use calibrated upper confidence bounds on the incremental loss. The paper reports zero
group-conditional ErrorGap where vanilla PAC has non-zero group violations, while keeping token savings.

## This benchmark

The paper's paired LLM outputs are not released, so the benchmark uses synthetic deployment settings:
- groups, uncertainty-score distributions, loss curves and token costs;
- a public train set and a hidden test set drawn from the same families.

Submitted routers are run on fresh calibration draws. Their true group risks and savings are computed
exactly. See `briefing/evaluation.md`.

## Key Results

- **Paper** (Qwen MATH-500, logits score): G-PAC reduces ErrorGap from 1.02% to 0.00% and keeps 43.44% STP.
- **Hidden test, known groups:** G-PAC saves 47.18% of tokens with mean-gap 0. Vanilla PAC exceeds the
  tolerance on average in some group of every setting.
- **Hidden test, learned groups:** C-PAC saves 57.26% (split variant) and 58.77% (joint variant), both with
  mean-gap 0. Vanilla PAC fails.
