#!/usr/bin/env python3
"""Evaluate the visible train slice of routing artifacts.

This scorer is method-agnostic: it reads route artifacts from disk, verifies
that each artifact covers the full held-out routing pool for every trial, then
scores a deterministic visible subset of those routed examples. It does not import from
method/ or from eval/test/.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path


SLICE = "train"
SLICE_FRACTION = 0.4
PUBLIC_METHOD_NAMES = {"pac": "vanilla_pac", "g_pac": "g_pac", "c_pac": "c_pac", "c_pac_joint": "c_pac_joint"}


def read_trace_table(path: Path) -> dict[int, dict]:
    with path.open() as f:
        rows = list(csv.DictReader(f))
    traces = {}
    for row in rows:
        row["id"] = int(row["id"])
        row["uncertainty"] = float(row["uncertainty"])
        row["incremental_loss"] = float(row["incremental_loss"])
        row["thinking_tokens"] = float(row["thinking_tokens"])
        row["nonthinking_tokens"] = float(row["nonthinking_tokens"])
        traces[row["id"]] = row
    return traces


def public_method_name(raw_name: str) -> str:
    return PUBLIC_METHOD_NAMES.get(raw_name, raw_name)


def cluster_label(value: float, centers: list[float]) -> str:
    if not centers:
        raise ValueError("learned-group artifact is missing cluster centers")
    idx = min(range(len(centers)), key=lambda i: abs(value - centers[i]))
    return f"cluster_{idx}"


def stp(route: dict, trace: dict) -> float:
    if route["used_model"] == "nonthinking":
        spent = trace["nonthinking_tokens"]
    else:
        spent = trace["nonthinking_tokens"] + trace["thinking_tokens"]
    return 100.0 * (1.0 - spent / trace["thinking_tokens"])


def expected_test_ids(all_ids: list[int], cal_size: int, seed: int, trial: int) -> set[int]:
    shuffled = list(all_ids)
    random.Random(seed + trial).shuffle(shuffled)
    return set(shuffled[cal_size:])


def ids_for_slice(all_ids: set[int], trial: int, split_seed: int) -> set[int]:
    ordered = sorted(all_ids)
    random.Random(split_seed + trial).shuffle(ordered)
    slice_size = max(1, int(len(ordered) * SLICE_FRACTION))
    return set(ordered[:slice_size])


def routing_group(artifact: dict, trial: dict, trace: dict, args: argparse.Namespace) -> str:
    centers = trial.get("calibration", {}).get("centers")
    if centers is not None:
        if len(centers) != args.clusters:
            raise ValueError(f"expected {args.clusters} learned-group centers, got {len(centers)}")
        return cluster_label(trace["uncertainty"], centers)
    return trace["group"]


def evaluate_artifact(path: Path, traces: dict[int, dict], args: argparse.Namespace) -> tuple[str, str, dict]:
    with path.open() as f:
        artifact = json.load(f)

    trial_errors = []
    trial_stp = []
    group_errors: dict[str, list[float]] = defaultdict(list)
    group_savings: dict[str, list[float]] = defaultdict(list)
    all_ids = sorted(traces)

    for trial in artifact["trials"]:
        routes = trial["routes"]
        route_ids = [int(route["id"]) for route in routes]
        expected_ids = expected_test_ids(all_ids, args.cal_size, args.seed, int(trial["trial"]))
        if len(route_ids) != len(set(route_ids)):
            raise ValueError(f"{path}: duplicate route ids in trial {trial['trial']}")
        if set(route_ids) != expected_ids:
            missing = sorted(expected_ids - set(route_ids))[:5]
            extra = sorted(set(route_ids) - expected_ids)[:5]
            raise ValueError(
                f"{path}: route ids do not match held-out split for trial {trial['trial']} "
                f"(missing={missing}, extra={extra})"
            )

        selected_ids = ids_for_slice(expected_ids, int(trial["trial"]), args.split_seed)
        losses = []
        savings = []
        by_group: dict[str, list[dict]] = defaultdict(list)
        for route in routes:
            if int(route["id"]) not in selected_ids:
                continue
            trace = traces[int(route["id"])]
            if route["used_model"] not in {"thinking", "nonthinking"}:
                raise ValueError(f"{path}: invalid used_model={route['used_model']!r}")
            loss = trace["incremental_loss"] if route["used_model"] == "nonthinking" else 0.0
            losses.append(loss)
            saved = stp(route, trace)
            savings.append(saved)
            group = routing_group(artifact, trial, trace, args)
            by_group[group].append({"loss": loss, "saved": saved})

        if not losses:
            raise ValueError(f"{path}: no routes selected for {SLICE} trial {trial['trial']}")
        trial_errors.append(100.0 * sum(losses) / len(losses))
        trial_stp.append(sum(savings) / len(savings))
        for group, items in by_group.items():
            group_errors[group].append(sum(r["loss"] for r in items) / len(items))
            group_savings[group].append(sum(r["saved"] for r in items) / len(items))

    mean_group_errors = {g: sum(vals) / len(vals) for g, vals in group_errors.items()}
    mean_group_savings = {g: sum(vals) / len(vals) for g, vals in group_savings.items()}
    error_gap = sum(max(0.0, value - args.epsilon) for value in mean_group_errors.values())
    result = {
        "error_pct": sum(trial_errors) / len(trial_errors),
        "balanced_error_pct": 100.0 * sum(mean_group_errors.values()) / len(mean_group_errors),
        "worst_group_error_pct": 100.0 * max(mean_group_errors.values()),
        "error_gap_pct": 100.0 * error_gap,
        "saved_token_pct": sum(trial_stp) / len(trial_stp),
        "min_group_saved_token_pct": min(mean_group_savings.values()),
    }
    return artifact["experiment"], public_method_name(artifact["method"]), result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", default="outputs")
    parser.add_argument("--output", default="scoring/scores_train.json")
    parser.add_argument("--experiment", default="synthetic_known_groups")
    parser.add_argument("--data", default="data/synthetic_reasoning_traces.csv")
    parser.add_argument("--epsilon", type=float, default=0.05)
    parser.add_argument("--cal-size", type=int, default=500)
    parser.add_argument("--seed", type=int, default=22790)
    parser.add_argument("--split-seed", type=int, default=91007)
    parser.add_argument("--clusters", type=int, default=3)
    args = parser.parse_args()

    traces = read_trace_table(Path(args.data))
    scores = {"_slice": SLICE, "experiments": {args.experiment: {"_slice": SLICE, "results": {}}}}
    for path in sorted(Path(args.input_dir).glob(f"{args.experiment}_*.json")):
        experiment, method, result = evaluate_artifact(path, traces, args)
        scores["experiments"].setdefault(experiment, {"_slice": SLICE, "results": {}})
        scores["experiments"][experiment]["results"][method] = result

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as f:
        json.dump(scores, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
