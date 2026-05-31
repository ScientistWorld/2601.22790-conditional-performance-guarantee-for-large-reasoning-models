#!/usr/bin/env python3
"""Evaluate PAC routing artifacts without importing method code."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


METHOD_NAMES = {"pac": "vanilla_pac", "g_pac": "g_pac", "c_pac": "c_pac"}


def stp(route: dict) -> float:
    if route["used_model"] == "nonthinking":
        spent = route["nonthinking_tokens"]
    else:
        spent = route["nonthinking_tokens"] + route["thinking_tokens"]
    return 100.0 * (1.0 - spent / route["thinking_tokens"])


def evaluate_artifact(path: Path) -> tuple[str, str, dict]:
    with path.open() as f:
        artifact = json.load(f)
    epsilon = artifact["epsilon"]
    trial_errors = []
    trial_stp = []
    group_errors: dict[str, list[float]] = defaultdict(list)

    for trial in artifact["trials"]:
        routes = trial["routes"]
        trial_errors.append(100.0 * sum(r["incremental_loss"] for r in routes) / len(routes))
        trial_stp.append(sum(stp(r) for r in routes) / len(routes))
        by_group: dict[str, list[dict]] = defaultdict(list)
        for route in routes:
            # Known-group G-PAC is guaranteed on dataset groups. C-PAC learns an
            # uncertainty partition, so its conditional-risk target is the
            # learned routing group rather than the unavailable original label.
            group_field = "routing_group" if artifact["method"] == "c_pac" else "true_group"
            by_group[route[group_field]].append(route)
        for group, items in by_group.items():
            group_errors[group].append(sum(r["incremental_loss"] for r in items) / len(items))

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
    args = parser.parse_args()

    scores = {"experiments": {args.experiment: {"results": {}}}}
    for path in sorted(Path(args.input_dir).glob(f"{args.experiment}_*.json")):
        experiment, method, result = evaluate_artifact(path)
        scores["experiments"].setdefault(experiment, {"results": {}})
        scores["experiments"][experiment]["results"][method] = result

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as f:
        json.dump(scores, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
