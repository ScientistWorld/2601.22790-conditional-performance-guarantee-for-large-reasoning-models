#!/usr/bin/env python3
"""Generate deterministic heterogeneous reasoning traces for G-PAC experiments.

The real paper evaluates on stored outputs from thinking and non-thinking LLMs.
This generator creates the same kind of trace table: group labels, uncertainty
scores, answer correctness indicators, and output token counts. It is a data
substitute only; the PAC/G-PAC algorithms are implemented in method/.
"""

from __future__ import annotations

import argparse
import csv
import math
import random
from pathlib import Path


GROUPS = [
    ("algebra", 0.44, 0.025, 0.42),
    ("precalculus", 0.10, 0.520, 0.24),
    ("geometry", 0.28, 0.045, 0.50),
    ("number_theory", 0.18, 0.015, 0.36),
]


def clipped(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def generate(output: Path, n: int, seed: int) -> None:
    rng = random.Random(seed)
    output.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for idx in range(n):
        r = rng.random()
        acc = 0.0
        group_name = GROUPS[-1][0]
        base_loss = GROUPS[-1][2]
        mean_u = GROUPS[-1][3]
        for name, mass, loss, mu in GROUPS:
            acc += mass
            if r <= acc:
                group_name = name
                base_loss = loss
                mean_u = mu
                break

        uncertainty = clipped(rng.gauss(mean_u, 0.18))
        # The thinking model is highly reliable but not perfect. The binary
        # incremental loss is counted only when it is correct and the cheaper
        # model is wrong, matching Eq. (16) in the paper.
        thinking_correct = rng.random() > 0.035
        loss_prob = clipped(base_loss + 0.46 * uncertainty - 0.18 * (1.0 - uncertainty) ** 2)
        nonthinking_correct = thinking_correct and (rng.random() > loss_prob)
        incremental_loss = int(thinking_correct and not nonthinking_correct)

        think_tokens = int(max(80, rng.gauss(720 + 520 * uncertainty, 115)))
        cheap_tokens = int(max(18, rng.gauss(90 + 80 * uncertainty, 25)))
        gold = f"answer_{idx}"
        thinking_answer = gold if thinking_correct else f"thinking_wrong_{idx}"
        cheap_answer = gold if nonthinking_correct else f"cheap_wrong_{idx}"
        prompt_len = int(35 + 30 * math.sin(idx * 0.07) + rng.random() * 15)

        rows.append(
            {
                "id": idx,
                "prompt": f"Synthetic reasoning item {idx} with prompt length {prompt_len}",
                "group": group_name,
                "uncertainty": f"{uncertainty:.8f}",
                "gold_answer": gold,
                "thinking_answer": thinking_answer,
                "nonthinking_answer": cheap_answer,
                "thinking_correct": int(thinking_correct),
                "nonthinking_correct": int(nonthinking_correct),
                "incremental_loss": incremental_loss,
                "thinking_tokens": think_tokens,
                "nonthinking_tokens": cheap_tokens,
            }
        )

    with output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/synthetic_reasoning_traces.csv")
    parser.add_argument("--n", type=int, default=1200)
    parser.add_argument("--seed", type=int, default=260122790)
    args = parser.parse_args()
    generate(Path(args.output), args.n, args.seed)


if __name__ == "__main__":
    main()
