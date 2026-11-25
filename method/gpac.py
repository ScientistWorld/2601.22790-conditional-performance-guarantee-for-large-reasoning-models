#!/usr/bin/env python3
"""PAC, G-PAC and C-PAC routers (paper 2601.22790), request/response interface.

Usage (called by the evaluators once per trial):

    python3 method/gpac.py --router g_pac --request REQ.json --response RESP.json

The request holds one calibration set per task (uncertainty scores, binary
incremental losses, and -- when available -- group labels). For each task the
router returns, per group, the score intervals routed to the cheap
(non-thinking) model.

Implemented exactly as in the paper:

* Algorithm 1 (UCB via CLT with importance sampling): draw m = ceil(n / pi)
  indices uniformly with replacement from the calibration rows, draw
  xi ~ Bern(pi) for each, set Z_t = xi * loss / pi, and for every candidate
  threshold u compute UCB(u) = mean(Z(u)) + z_{1-alpha} * sd(Z(u)) / sqrt(m),
  where Z_t(u) = Z_t * 1{U_t <= u}. pi = 0.5 as in the paper's experiments.
* Algorithm 2 (G-PAC): for each known group, the threshold is the largest
  candidate u with UCB(u) <= epsilon; a group with no such u is routed to the
  thinking model entirely. Deployment routes U <= u_j to the cheap model.
* Vanilla PAC (baseline): the same calibration with a single group.
* C-PAC (Section 3.2): cluster the scores with 1D k-means (k = 3) and
  calibrate one threshold per learned cluster. ``c_pac`` uses disjoint
  halves of the calibration set for clustering and for calibration (split
  approach); ``c_pac_joint`` uses the same rows for both (joint approach).
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
import random
from statistics import NormalDist

ALL_KEY = "*"
PI = 0.5
N_CLUSTERS = 3


# --------------------------------------------------------------------------- Algorithm 1 + Eq. (2)


def paper_threshold(us: list[float], losses: list[int], eps: float, alpha: float, rng: random.Random, pi: float = PI) -> float:
    """Largest candidate threshold whose importance-sampled CLT UCB is <= eps (-1 if none)."""
    n = len(us)
    if n == 0:
        return -1.0
    m = int(math.ceil(n / pi))
    rand = rng.random
    samples = []
    for _ in range(m):
        i = int(rand() * n)
        if i >= n:
            i = n - 1
        z = losses[i] / pi if rand() < pi else 0.0
        samples.append((us[i], z))
    samples.sort(key=lambda s: s[0])
    zq = NormalDist().inv_cdf(1.0 - alpha)
    candidates = sorted(set(us))
    candidates.append(1.0)
    best = -1.0
    s1 = s2 = 0.0
    k = 0
    for c in candidates:
        while k < m and samples[k][0] <= c:
            v = samples[k][1]
            s1 += v
            s2 += v * v
            k += 1
        mean = s1 / m
        var = (s2 - m * mean * mean) / (m - 1) if m > 1 else 0.0
        if var < 0.0:
            var = 0.0
        if mean + zq * math.sqrt(var / m) <= eps:
            best = c
    return best


def threshold_rule(threshold: float) -> list[list[float]]:
    return [[0.0, min(1.0, threshold)]] if threshold >= 0.0 else []


# --------------------------------------------------------------------------- C-PAC clustering


def kmeans_1d(values: list[float], k: int, iterations: int = 100) -> list[float]:
    """Lloyd's algorithm in one dimension (quantile initialisation)."""
    xs = sorted(values)
    n = len(xs)
    if n == 0:
        return [0.5] * k
    prefix = [0.0]
    for x in xs:
        prefix.append(prefix[-1] + x)
    centers = [xs[min(n - 1, int((i + 0.5) * n / k))] for i in range(k)]
    for _ in range(iterations):
        centers.sort()
        bounds = [(centers[i] + centers[i + 1]) / 2.0 for i in range(k - 1)]
        cuts = [0] + [bisect.bisect_right(xs, b) for b in bounds] + [n]
        new = []
        for i in range(k):
            lo, hi = cuts[i], cuts[i + 1]
            new.append((prefix[hi] - prefix[lo]) / (hi - lo) if hi > lo else centers[i])
        if max(abs(a - b) for a, b in zip(centers, new)) < 1e-12:
            centers = new
            break
        centers = new
    return sorted(centers)


def cluster_index(u: float, centers: list[float]) -> int:
    return min(range(len(centers)), key=lambda i: abs(u - centers[i]))


def clustered_rule(us, losses, eps, alpha, rng, joint: bool) -> list[list[float]]:
    n = len(us)
    order = list(range(n))
    if joint:
        cluster_rows = calib_rows = order
    else:
        rng.shuffle(order)
        half = n // 2
        cluster_rows, calib_rows = order[:half], order[half:]
    centers = kmeans_1d([us[i] for i in cluster_rows], N_CLUSTERS)
    by_cluster: list[tuple[list[float], list[int]]] = [([], []) for _ in centers]
    for i in calib_rows:
        c = cluster_index(us[i], centers)
        by_cluster[c][0].append(us[i])
        by_cluster[c][1].append(losses[i])
    bounds = [0.0] + [(centers[i] + centers[i + 1]) / 2.0 for i in range(len(centers) - 1)] + [1.0]
    rule = []
    for c, (cu, cl) in enumerate(by_cluster):
        u_c = paper_threshold(cu, cl, eps, alpha, rng)
        lo, hi = bounds[c], bounds[c + 1]
        if u_c >= lo:
            rule.append([lo, min(hi, u_c)])
    return rule


# --------------------------------------------------------------------------- routers


def route_task(router: str, task: dict, alpha: float) -> dict:
    eps = float(task["epsilon"])
    seed = int(task["seed"])
    us = [float(u) for u in task["uncertainty"]]
    losses = [int(x) for x in task["loss"]]
    groups = task.get("groups")
    keys = list(groups) if groups is not None else [ALL_KEY]

    if router == "g_pac":
        if groups is None:
            raise ValueError("g_pac needs group labels")
        rows: dict[str, tuple[list[float], list[int]]] = {g: ([], []) for g in groups}
        for g, u, loss in zip(task["group"], us, losses):
            rows[g][0].append(u)
            rows[g][1].append(loss)
        return {
            g: threshold_rule(paper_threshold(rows[g][0], rows[g][1], eps, alpha, random.Random(f"{seed}|{g}")))
            for g in groups
        }
    if router == "vanilla_pac":
        rule = threshold_rule(paper_threshold(us, losses, eps, alpha, random.Random(f"{seed}|all")))
        return {g: rule for g in keys}
    if router in ("c_pac", "c_pac_joint"):
        rule = clustered_rule(us, losses, eps, alpha, random.Random(f"{seed}|cpac"), joint=(router == "c_pac_joint"))
        return {g: rule for g in keys}
    raise ValueError(f"unknown router {router!r}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--router", required=True, choices=["g_pac", "vanilla_pac", "c_pac", "c_pac_joint"])
    parser.add_argument("--request", required=True)
    parser.add_argument("--response", required=True)
    args = parser.parse_args()
    with open(args.request) as f:
        request = json.load(f)
    alpha = float(request["alpha"])
    out = {"tasks": {task["task_id"]: route_task(args.router, task, alpha) for task in request["tasks"]}}
    with open(args.response, "w") as f:
        json.dump(out, f)


if __name__ == "__main__":
    main()
