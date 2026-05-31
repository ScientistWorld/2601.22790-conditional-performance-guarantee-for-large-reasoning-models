#!/usr/bin/env python3
"""G-PAC and C-PAC calibration/routing on reasoning traces."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import NormalDist

STANDARD_NORMAL = NormalDist()


def read_traces(path: Path) -> list[dict]:
    with path.open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["id"] = int(row["id"])
        row["uncertainty"] = float(row["uncertainty"])
        row["incremental_loss"] = float(row["incremental_loss"])
        row["thinking_tokens"] = float(row["thinking_tokens"])
        row["nonthinking_tokens"] = float(row["nonthinking_tokens"])
    return rows


def draw_importance_samples(rows: list[dict], pi: float, seed: int) -> list[tuple[dict, float]]:
    """Draw the paper's importance-sampling variables for one calibration set."""
    if not rows:
        return []
    rng = random.Random(seed)
    m = max(1, int(math.ceil(len(rows) / pi)))
    samples = []
    for _ in range(m):
        row = rows[rng.randrange(len(rows))]
        xi = 1.0 if rng.random() < pi else 0.0
        samples.append((row, xi))
    return samples


def ucb_for_threshold(samples: list[tuple[dict, float]], threshold: float, alpha: float, pi: float) -> float:
    values = [
        row["incremental_loss"] * (xi / pi) * (1.0 if row["uncertainty"] <= threshold else 0.0)
        for row, xi in samples
    ]
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    if len(values) == 1:
        return mean
    var = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    z_alpha = STANDARD_NORMAL.inv_cdf(1.0 - alpha)
    return mean + z_alpha * math.sqrt(var) / math.sqrt(len(values))


def candidate_thresholds(rows: list[dict]) -> list[float]:
    values = sorted({row["uncertainty"] for row in rows})
    return [-1.0] + values + [1.0]


def calibrate_threshold(rows: list[dict], epsilon: float, alpha: float, pi: float, seed: int) -> tuple[float, float]:
    samples = draw_importance_samples(rows, pi, seed)
    best = -1.0
    best_ucb = 0.0
    for threshold in candidate_thresholds(rows):
        ucb = ucb_for_threshold(samples, threshold, alpha, pi)
        if ucb <= epsilon and threshold >= best:
            best = threshold
            best_ucb = ucb
    return best, best_ucb


def split(rows: list[dict], cal_size: int, seed: int) -> tuple[list[dict], list[dict]]:
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    return shuffled[:cal_size], shuffled[cal_size:]


def group_thresholds(cal_rows: list[dict], epsilon: float, alpha: float, pi: float, seed: int) -> tuple[dict, dict]:
    by_group: dict[str, list[dict]] = defaultdict(list)
    for row in cal_rows:
        by_group[row["group"]].append(row)
    thresholds = {}
    ucbs = {}
    for offset, (group, rows) in enumerate(sorted(by_group.items())):
        thresholds[group], ucbs[group] = calibrate_threshold(rows, epsilon, alpha, pi, seed + 7919 * offset)
    return thresholds, ucbs


def global_threshold(cal_rows: list[dict], epsilon: float, alpha: float, pi: float, seed: int) -> tuple[float, float]:
    return calibrate_threshold(cal_rows, epsilon, alpha, pi, seed)


def one_dim_kmeans(values: list[float], k: int, iterations: int = 50) -> list[float]:
    ordered = sorted(values)
    centers = [ordered[int((i + 0.5) * len(ordered) / k)] for i in range(k)]
    for _ in range(iterations):
        buckets = [[] for _ in range(k)]
        for v in values:
            idx = min(range(k), key=lambda i: abs(v - centers[i]))
            buckets[idx].append(v)
        new_centers = [sum(b) / len(b) if b else centers[i] for i, b in enumerate(buckets)]
        if max(abs(a - b) for a, b in zip(centers, new_centers)) < 1e-9:
            break
        centers = new_centers
    return sorted(centers)


def cluster_label(value: float, centers: list[float]) -> str:
    idx = min(range(len(centers)), key=lambda i: abs(value - centers[i]))
    return f"cluster_{idx}"


def assign_clusters(rows: list[dict], centers: list[float]) -> list[dict]:
    clustered = []
    for row in rows:
        new_row = dict(row)
        new_row["group"] = cluster_label(row["uncertainty"], centers)
        clustered.append(new_row)
    return clustered


def clustered_thresholds(cal_rows: list[dict], epsilon: float, alpha: float, pi: float, k: int, seed: int) -> tuple[dict, dict, list[float]]:
    """C-PAC with disjoint clustering and calibration subsets.

    The paper gives exact learned-group coverage for sample splitting. We use
    half of the calibration rows to learn 1D uncertainty clusters and the other
    half to calibrate thresholds for those learned groups.
    """
    cluster_rows, threshold_rows = split(cal_rows, max(1, len(cal_rows) // 2), seed)
    centers = one_dim_kmeans([r["uncertainty"] for r in cluster_rows], k)
    clustered = assign_clusters(threshold_rows, centers)
    thresholds, ucbs = group_thresholds(clustered, epsilon, alpha, pi, seed)
    for idx in range(k):
        group = f"cluster_{idx}"
        thresholds.setdefault(group, -1.0)
        ucbs.setdefault(group, 0.0)
    return thresholds, ucbs, centers


def clustered_thresholds_joint(
    cal_rows: list[dict], epsilon: float, alpha: float, pi: float, k: int, seed: int
) -> tuple[dict, dict, list[float]]:
    """C-PAC with joint clustering and calibration on the same rows.

    This matches the paper's sample-efficient learned-partition variant. The
    theoretical guarantee includes an additional partition-gap term; the
    evaluator measures the resulting empirical conditional gap directly.
    """
    centers = one_dim_kmeans([r["uncertainty"] for r in cal_rows], k)
    clustered = assign_clusters(cal_rows, centers)
    thresholds, ucbs = group_thresholds(clustered, epsilon, alpha, pi, seed)
    for idx in range(k):
        group = f"cluster_{idx}"
        thresholds.setdefault(group, -1.0)
        ucbs.setdefault(group, 0.0)
    return thresholds, ucbs, centers


def make_routes(test_rows: list[dict], method: str, threshold_info: dict) -> list[dict]:
    routes = []
    for row in test_rows:
        if method == "pac":
            group_key = "all"
            threshold = threshold_info["threshold"]
        elif method == "g_pac":
            group_key = row["group"]
            threshold = threshold_info["thresholds"].get(group_key, -1.0)
        elif method in {"c_pac", "c_pac_joint"}:
            group_key = cluster_label(row["uncertainty"], threshold_info["centers"])
            threshold = threshold_info["thresholds"].get(group_key, -1.0)
        else:
            raise ValueError(method)
        use_nonthinking = row["uncertainty"] <= threshold
        routes.append(
            {
                "id": row["id"],
                "true_group": row["group"],
                "routing_group": group_key,
                "uncertainty": row["uncertainty"],
                "threshold": threshold,
                "used_model": "nonthinking" if use_nonthinking else "thinking",
                "incremental_loss": row["incremental_loss"] if use_nonthinking else 0.0,
                "thinking_tokens": row["thinking_tokens"],
                "nonthinking_tokens": row["nonthinking_tokens"],
            }
        )
    return routes


def run_method(rows: list[dict], method: str, args: argparse.Namespace) -> dict:
    trials = []
    for t in range(args.trials):
        cal_rows, test_rows = split(rows, args.cal_size, args.seed + t)
        sample_seed = args.seed + 104729 * (t + 1)
        if method == "pac":
            threshold, ucb = global_threshold(cal_rows, args.epsilon, args.alpha, args.pi, sample_seed)
            info = {"threshold": threshold, "ucb": ucb}
        elif method == "g_pac":
            thresholds, ucbs = group_thresholds(cal_rows, args.epsilon, args.alpha, args.pi, sample_seed)
            info = {"thresholds": thresholds, "ucbs": ucbs}
        elif method == "c_pac":
            thresholds, ucbs, centers = clustered_thresholds(cal_rows, args.epsilon, args.alpha, args.pi, args.clusters, sample_seed)
            info = {"thresholds": thresholds, "ucbs": ucbs, "centers": centers}
        elif method == "c_pac_joint":
            thresholds, ucbs, centers = clustered_thresholds_joint(
                cal_rows, args.epsilon, args.alpha, args.pi, args.clusters, sample_seed
            )
            info = {"thresholds": thresholds, "ucbs": ucbs, "centers": centers}
        else:
            raise ValueError(method)
        trials.append({"trial": t, "calibration": info, "routes": make_routes(test_rows, method, info)})
    return {
        "method": method,
        "experiment": args.experiment,
        "epsilon": args.epsilon,
        "alpha": args.alpha,
        "pi": args.pi,
        "cal_size": args.cal_size,
        "trials": trials,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/synthetic_reasoning_traces.csv")
    parser.add_argument("--output-dir", default="outputs")
    parser.add_argument("--experiment", default="synthetic_known_groups")
    parser.add_argument("--methods", default="pac,g_pac,c_pac")
    parser.add_argument("--epsilon", type=float, default=0.08)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--pi", type=float, default=0.5)
    parser.add_argument("--cal-size", type=int, default=500)
    parser.add_argument("--trials", type=int, default=40)
    parser.add_argument("--clusters", type=int, default=3)
    parser.add_argument("--seed", type=int, default=22790)
    args = parser.parse_args()

    rows = read_traces(Path(args.data))
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for method in [m.strip() for m in args.methods.split(",") if m.strip()]:
        artifact = run_method(rows, method, args)
        with (out_dir / f"{args.experiment}_{method}.json").open("w") as f:
            json.dump(artifact, f, indent=2)


if __name__ == "__main__":
    main()
