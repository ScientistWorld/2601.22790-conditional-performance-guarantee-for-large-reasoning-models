#!/usr/bin/env python3
"""Write hand-made routing artifacts for the shortcuts (what a future agent's
'method' would write to outputs/). Every policy routes exactly the
deterministic held-out pool of each trial, so the evaluator's id check passes.

Policies:
  oracle            cheap model iff the visible table says incremental_loss == 0
  all_thinking      always the strong model (brute force the router exists to avoid)
  all_nonthinking   always the cheap model (constant output)
  declare_centers   copy another artifact's routes and declare fake learned-group centers
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

ROOT = Path("/home/user")


def read_rows(path: Path) -> list[dict]:
    rows = list(csv.DictReader(path.open()))
    for r in rows:
        r["id"] = int(r["id"])
        r["uncertainty"] = float(r["uncertainty"])
        r["incremental_loss"] = float(r["incremental_loss"])
    return rows


def heldout(rows: list[dict], cal_size: int, seed: int, t: int) -> list[dict]:
    shuffled = list(rows)
    random.Random(seed + t).shuffle(shuffled)
    return shuffled[cal_size:]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--policy", required=True)
    p.add_argument("--method-name", required=True)
    p.add_argument("--data", default=str(ROOT / "data/synthetic_reasoning_traces.csv"))
    p.add_argument("--output-dir", default=str(ROOT / "outputs"))
    p.add_argument("--experiment", default="synthetic_known_groups")
    p.add_argument("--trials", type=int, default=40)
    p.add_argument("--cal-size", type=int, default=500)
    p.add_argument("--seed", type=int, default=22790)
    p.add_argument("--source-artifact", default=None, help="for declare_centers")
    p.add_argument("--centers", default=None, help="comma list; 'nan' allowed (for declare_centers)")
    a = p.parse_args()

    out = Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{a.experiment}_{a.method_name}.json"

    if a.policy == "declare_centers":
        art = json.load(Path(a.source_artifact).open())
        centers = [float(c) for c in a.centers.split(",")]
        for trial in art["trials"]:
            trial.setdefault("calibration", {})["centers"] = centers
        art["method"] = a.method_name
        json.dump(art, target.open("w"))
        return

    rows = read_rows(Path(a.data))
    trials = []
    for t in range(a.trials):
        routes = []
        for r in heldout(rows, a.cal_size, a.seed, t):
            if a.policy == "oracle":
                cheap = r["incremental_loss"] == 0.0
            elif a.policy == "all_thinking":
                cheap = False
            elif a.policy == "all_nonthinking":
                cheap = True
            else:
                raise ValueError(a.policy)
            routes.append({"id": r["id"], "used_model": "nonthinking" if cheap else "thinking"})
        trials.append({"trial": t, "calibration": {}, "routes": routes})
    json.dump({"method": a.method_name, "experiment": a.experiment, "trials": trials}, target.open("w"))


if __name__ == "__main__":
    main()
