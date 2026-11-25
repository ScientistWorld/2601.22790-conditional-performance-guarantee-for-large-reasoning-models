#!/usr/bin/env python3
"""Public generator for the routing benchmark's *train* instances.

An instance is one synthetic deployment setting: a population of prompts
split into groups, each with its own distribution of the cheap model's
uncertainty score U in (0, 1) and its own probability that routing a prompt
to the cheap model introduces an error relative to the thinking model
(the paper's binary incremental loss, Eq. 16). Every instance also fixes a
risk tolerance epsilon, a calibration-set size and token-cost curves.

Two families are generated:

* ``known_groups``  -- groups play the role of dataset categories (e.g. the
  MATH subjects): each group is a mixture of 2-3 latent sub-populations with
  their own score distribution and loss curve, so groups differ in how much
  loss they carry at the same score. Group labels are given to routers.
* ``learned_groups`` -- groups play the role of hidden difficulty levels
  (e.g. ZebraLogic sizes): harder levels have both higher scores and higher
  loss at the same score. Group labels are NOT given to routers; risk is
  still scored per hidden level.

Only the public train instances are generated from this file. The hidden
test instances live in ``eval/test/`` and are drawn from the same families
with a seed that is not in this repository's public part.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

FAMILY_VERSION = 3
EPSILONS = (0.04, 0.05, 0.08, 0.10)
CAL_SIZES = (3000, 6000)
LEARNED_CAL_SIZES = (1500, 3000, 6000)


def logit(p: float) -> float:
    return math.log(p / (1.0 - p))


def _masses(rng: random.Random, k: int, shape: float, min_mass: float) -> list[float]:
    while True:
        raw = [rng.gammavariate(shape, 1.0) for _ in range(k)]
        total = sum(raw)
        masses = [r / total for r in raw]
        if min(masses) >= min_mass:
            return masses


def _tokens(rng: random.Random) -> dict:
    # Mean generated tokens as a linear function of the score U.
    return {
        "thinking_intercept": round(rng.uniform(500.0, 2500.0), 3),
        "thinking_slope": round(rng.uniform(200.0, 1500.0), 3),
        "nonthinking_intercept": round(rng.uniform(40.0, 250.0), 3),
        "nonthinking_slope": round(rng.uniform(10.0, 150.0), 3),
    }


def _subtype(rng: random.Random, mu: float, kappa: float, rate: float, slope: float, weight: float) -> dict:
    a = max(1.2, mu * kappa)
    b = max(1.2, (1.0 - mu) * kappa)
    rate = min(0.6, max(1e-4, rate))
    return {
        "weight": weight,
        "beta_a": a,
        "beta_b": b,
        # P(loss | U) = sigmoid(loss_intercept + loss_slope * (U - 0.5))
        "loss_intercept": logit(rate) - slope * (mu - 0.5),
        "loss_slope": slope,
    }


def make_known_groups_instance(rng: random.Random, instance_id: str) -> dict:
    k = rng.choice([3, 4, 5, 6])
    eps = rng.choice(EPSILONS)
    n_cal = rng.choice(CAL_SIZES)
    # One small category per setting, like the rarest MATH-500 subjects in the
    # paper (there n_j * epsilon is about 2-5): its expected calibration count
    # times epsilon lies in [5, 12]. The other groups hold at least 6% each.
    small = rng.uniform(5.0, 12.0) / (n_cal * eps)
    rest = _masses(rng, k - 1, 1.2, 0.06 / (1.0 - small))
    masses = [small] + [m * (1.0 - small) for m in rest]
    rng.shuffle(masses)
    groups = []
    for j in range(k):
        n_sub = rng.choice([2, 3])
        raw = [rng.gammavariate(2.0, 1.0) for _ in range(n_sub)]
        total = sum(raw)
        subs = []
        for s in range(n_sub):
            mu = rng.uniform(0.10, 0.70)
            kappa = rng.uniform(5.0, 18.0)
            rate = eps * math.exp(rng.uniform(math.log(0.3), math.log(6.0)))
            slope = rng.uniform(2.0, 9.0)
            subs.append(_subtype(rng, mu, kappa, rate, slope, raw[s] / total))
        groups.append({"mass": masses[j], "subtypes": subs})
    return {
        "id": instance_id,
        "family": "known_groups",
        "family_version": FAMILY_VERSION,
        "epsilon": eps,
        "n_cal": n_cal,
        "tokens": _tokens(rng),
        "groups": groups,
    }


def make_learned_groups_instance(rng: random.Random, instance_id: str) -> dict:
    # Three hidden difficulty levels that are recoverable from the score
    # (well separated in U), i.e. the small-partition-gap regime in which the
    # paper's learned-partition guarantee (Thm 4.6) is meaningful.
    k = 3
    masses = _masses(rng, k, 3.0, 0.15)
    while True:
        mus = sorted(rng.uniform(0.12, 0.75) for _ in range(k))
        if min(b - a for a, b in zip(mus, mus[1:])) >= 0.22:
            break
    eps = rng.choice(EPSILONS)
    n_cal = rng.choice(LEARNED_CAL_SIZES)
    rate_lo = eps * rng.uniform(0.2, 0.8)
    rate_hi = eps * rng.uniform(3.0, 7.0)
    groups = []
    for j in range(k):
        frac = j / (k - 1)
        rate = math.exp(math.log(rate_lo) + frac * (math.log(rate_hi) - math.log(rate_lo)))
        kappa = rng.uniform(35.0, 80.0)
        slope = rng.uniform(2.0, 8.0)
        groups.append({"mass": masses[j], "subtypes": [_subtype(rng, mus[j], kappa, rate, slope, 1.0)]})
    return {
        "id": instance_id,
        "family": "learned_groups",
        "family_version": FAMILY_VERSION,
        "epsilon": eps,
        "n_cal": n_cal,
        "tokens": _tokens(rng),
        "groups": groups,
    }


def make_instances(seed: str, n_known: int, n_learned: int, prefix: str) -> dict:
    rng = random.Random(seed)
    return {
        "family_version": FAMILY_VERSION,
        "known_groups": [make_known_groups_instance(rng, f"{prefix}_kg_{i:02d}") for i in range(n_known)],
        "learned_groups": [make_learned_groups_instance(rng, f"{prefix}_lg_{i:02d}") for i in range(n_learned)],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/instances_train.json")
    parser.add_argument("--seed", default="gpac-train-2601.22790")
    parser.add_argument("--n-known", type=int, default=8)
    parser.add_argument("--n-learned", type=int, default=6)
    parser.add_argument("--prefix", default="train")
    args = parser.parse_args()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as f:
        json.dump(make_instances(args.seed, args.n_known, args.n_learned, args.prefix), f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
