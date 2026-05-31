#!/usr/bin/env python3
"""Evaluate PAC routing artifacts without importing method code."""

from __future__ import annotations

import argparse
import json
import csv
from collections import defaultdict
from pathlib import Path


METHOD_NAMES = {"pac": "vanilla_pac", "g_pac": "g_pac", "c_pac": "c_pac"}


def read_trace_table(path: Path) -> dict[int, dict]:
    with path.open() as f:
        rows = list(csv.DictReader(f))
    traces = {}
    for row in rows:
        row["id"] = int(row["id"])
        row["incremental_loss"] = float(row["incremental_loss"])
        row["thinking_tokens"] = float(row["thinking_tokens"])
        row["nonthinking_tokens"] = float(row["nonthinking_tokens"])
        traces[row["id"]] = row
    return traces


def stp(route: dict, trace: dict) -> float:
    if route["used_model"] == "nonthinking":
        spent = trace["nonthinking_tokens"]
    else:
        spent = trace["nonthinking_tokens"] + trace["thinking_tokens"]
    return 100.0 * (1.0 - spent / trace["thinking_tokens"])


def evaluate_artifact(path: Path, traces: dict[int, dict]) -> tuple[str, str, dict]:
    with path.open() as f:
        artifact = json.load(f)
    epsilon = artifact["epsilon"]
    trial_errors = []
    trial_stp = []
    group_errors: dict[str, list[float]] = defaultdict(list)

    for trial in artifact["trials"]:
        routes = trial["routes"]
        losses = []
        savings = []
        by_group: dict[str, list[dict]] = defaultdict(list)
        for route in routes:
            trace = traces[int(route["id"])]
            loss = trace["incremental_loss"] if route["used_model"] == "nonthinking" else 0.0
            losses.append(loss)
            savings.append(stp(route, trace))
            # Known-group G-PAC is guaranteed on dataset groups. C-PAC learns an
            # uncertainty partition, so its conditional-risk target is the
            # learned routing group rather than the unavailable original label.
            group_field = "routing_group" if artifact["method"] == "c_pac" else "true_group"
            group = route[group_field] if group_field == "routing_group" else trace["group"]
            by_group[group].append({"loss": loss})
        trial_errors.append(100.0 * sum(losses) / len(losses))
        trial_stp.append(sum(savings) / len(savings))
        for group, items in by_group.items():
            group_errors[group].append(sum(r["loss"] for r in items) / len(items))

    mean_group_errors = {g: sum(vals) / len(vals) for g, vals in group_errors.items()}
    error_gap = sum(max(0.0, value - epsilon) for value in mean_group_errors.values())
    result = {
        "error_pct": sum(trial_errors) / len(trial_errors),
        "error_gap_pct": 100.0 * error_gap,
        "saved_token_pct": sum(trial_stp) / len(trial_stp),
    }
    return artifact["experiment"], METHOD_NAMES[artifact["method"]], result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", default="outputs")
    parser.add_argument("--output", default="scoring/scores.json")
    parser.add_argument("--experiment", default="synthetic_known_groups")
    parser.add_argument("--data", default="data/synthetic_reasoning_traces.csv")
    args = parser.parse_args()

    traces = read_trace_table(Path(args.data))
    scores = {"experiments": {args.experiment: {"results": {}}}}
    for path in sorted(Path(args.input_dir).glob(f"{args.experiment}_*.json")):
        experiment, method, result = evaluate_artifact(path, traces)
        scores["experiments"].setdefault(experiment, {"results": {}})
        scores["experiments"][experiment]["results"][method] = result

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as f:
        json.dump(scores, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
