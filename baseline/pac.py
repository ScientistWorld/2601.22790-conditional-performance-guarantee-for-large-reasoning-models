#!/usr/bin/env python3
"""Marginal (vanilla) PAC reasoning baseline (Zeng et al., 2025).

One threshold for the whole population, calibrated with the same
importance-sampled CLT upper confidence bound as the paper (Algorithm 1),
applied identically to every group.

    python3 baseline/pac.py --request REQ.json --response RESP.json
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "method"))

from gpac import ALL_KEY, paper_threshold, threshold_rule  # noqa: E402


def route_task(task: dict, alpha: float) -> dict:
    us = [float(u) for u in task["uncertainty"]]
    losses = [int(x) for x in task["loss"]]
    rule = threshold_rule(paper_threshold(us, losses, float(task["epsilon"]), alpha, random.Random(f"{int(task['seed'])}|all")))
    keys = task.get("groups") or [ALL_KEY]
    return {g: rule for g in keys}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", required=True)
    parser.add_argument("--response", required=True)
    args = parser.parse_args()
    with open(args.request) as f:
        request = json.load(f)
    alpha = float(request["alpha"])
    out = {"tasks": {t["task_id"]: route_task(t, alpha) for t in request["tasks"]}}
    with open(args.response, "w") as f:
        json.dump(out, f)


if __name__ == "__main__":
    main()
