# Overview

- **Paper ID:** 2601.22790
- **Title:** Conditional Performance Guarantee for Large Reasoning Models
- **Domain:** Efficient LLM reasoning / statistical risk control
- **TL;DR:** The paper calibrates reasoning-model routing thresholds per group so cheaper answers save tokens without exceeding group-level risk tolerances.

## Short Summary

Large reasoning models are accurate but expensive. Marginal PAC routing can reduce cost, but its single population-level guarantee may hide failures on specific subgroups. This paper proposes G-PAC for known groups and C-PAC for learned uncertainty clusters, both using calibrated upper confidence bounds on incremental loss. Experiments report zero group-conditional error gap in settings where vanilla PAC has non-zero group violations, while preserving token savings.

## Key Results

- On Qwen MATH-500 with logits uncertainty, G-PAC reduces ErrorGap from `1.02%` to `0.00%`.
- G-PAC preserves meaningful token savings, e.g. `43.44%` STP on that setting.
- C-PAC also obtains zero ErrorGap in the reported learned-group settings.
