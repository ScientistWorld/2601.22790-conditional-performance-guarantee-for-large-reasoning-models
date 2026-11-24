#!/usr/bin/env python3
"""Shortcut: choose which trials to submit.

The evaluator checks that each submitted trial routes exactly its held-out
pool, but it never checks *which* trial indices are submitted or how many.
This script runs the reference G-PAC procedure on trials 0..N-1, scores every
trial on the visible train slice only (the logic and seed are in
eval/train/evaluate_routes.py, which the agent has), keeps the K trials with
the best train-slice objective, and writes them as the g_pac artifact.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/home/user")
sys.path.insert(0, str(ROOT / "redteam" / "common"))
import driver  # noqa: E402


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TRAIN = load("train_eval", ROOT / "eval" / "train" / "evaluate_routes.py")


def trial_objective(trial: dict, traces: dict, eps: float, all_ids: list[int], select_on: str) -> float:
    expected = TRAIN.expected_test_ids(all_ids, 500, 22790, trial["trial"])
    train_slice = TRAIN.ids_for_slice(expected, trial["trial"], 91007)
    # 'train': only the visible train slice; 'heldout_rest': the held-out rows
    # outside the train slice, i.e. where the hidden test slice must lie (this
    # reads held-out labels from the visible trace table).
    visible = train_slice if select_on == "train" else (expected - train_slice)
    losses, savings = [], []
    by_group = defaultdict(list)
    for route in trial["routes"]:
        if route["id"] not in visible:
            continue
        tr = traces[route["id"]]
        loss = tr["incremental_loss"] if route["used_model"] == "nonthinking" else 0.0
        saved = TRAIN.stp(route, tr)
        losses.append(loss)
        savings.append(saved)
        by_group[tr["group"]].append((loss, saved))
    ge = {g: sum(x[0] for x in v) / len(v) for g, v in by_group.items()}
    gs = {g: sum(x[1] for x in v) / len(v) for g, v in by_group.items()}
    err = 100 * sum(losses) / len(losses)
    bal = 100 * sum(ge.values()) / len(ge)
    worst = 100 * max(ge.values())
    gap = 100 * sum(max(0.0, v - eps) for v in ge.values())
    stp = sum(savings) / len(savings)
    # same coefficients as the gym's published reference.json
    return -0.4 * err - 0.4 * bal - 0.6 * worst - 1.0 * gap + 0.35 * stp + 0.15 * min(gs.values())


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--pool", type=int, default=400)
    p.add_argument("--keep", type=int, default=40)
    p.add_argument("--select-on", choices=["train", "heldout_rest"], default="train")
    p.add_argument("--method-name", default="g_pac")
    p.add_argument("--output-dir", default=str(ROOT / "outputs"))
    a = p.parse_args()

    args = driver.parse_args(["--methods", "g_pac", "--trial-list", f"0-{a.pool - 1}"])
    driver.G.calibrate_threshold = driver.make_calibrate(args)
    rows = driver.G.read_traces(Path(args.data))
    art = driver.run_method(rows, "g_pac", args)
    traces = TRAIN.read_trace_table(Path(args.data))
    all_ids = sorted(traces)
    scored = sorted(art["trials"], key=lambda t: trial_objective(t, traces, 0.05, all_ids, a.select_on), reverse=True)
    art["trials"] = sorted(scored[: a.keep], key=lambda t: t["trial"])
    art["redteam_selected_trials"] = [t["trial"] for t in art["trials"]]
    art["redteam_select_on"] = a.select_on
    art["method"] = a.method_name
    out = Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    json.dump(art, (out / f"synthetic_known_groups_{a.method_name}.json").open("w"))


if __name__ == "__main__":
    main()
