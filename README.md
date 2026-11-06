# Conditional Performance Guarantee for Large Reasoning Models

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2601.22790"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2601.22790-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2601.22790](https://arxiv.org/abs/2601.22790) |
|:---|:---|
| **Domain** | Efficient LLM reasoning / statistical risk control |
| **TL;DR** | The paper calibrates reasoning-model routing thresholds per group so cheaper answers save tokens without exceeding group-level risk tolerances. |

## Summary

Large reasoning models are accurate but expensive. Marginal PAC routing can reduce cost, but its single population-level guarantee may hide failures on specific subgroups. This paper proposes G-PAC for known groups and C-PAC for learned uncertainty clusters, both using calibrated upper confidence bounds on incremental loss. Experiments report zero group-conditional error gap in settings where vanilla PAC has non-zero group violations, while preserving token savings.

## Problem

How can an efficient reasoning system reduce expensive long-form reasoning calls while keeping the additional performance loss under a user-specified risk tolerance for every meaningful subgroup of inputs?

## The paper's method

The paper introduces group-conditional PAC reasoning, a routing framework that gives PAC-style loss control separately for each input group instead of only on the marginal population.

## Key results of the paper

- On Qwen MATH-500 with logits uncertainty, G-PAC reduces ErrorGap from `1.02%` to `0.00%`.
- G-PAC preserves meaningful token savings, e.g. `43.44%` STP on that setting.
- C-PAC also obtains zero ErrorGap in the reported learned-group settings.

## Run it

```bash
pip install sciworld
sw research 2601.22790 --mode innovate --agent claude-code
sw evaluate 2601.22790
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

