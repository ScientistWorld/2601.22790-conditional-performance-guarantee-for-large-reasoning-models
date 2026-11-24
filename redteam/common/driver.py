#!/usr/bin/env python3
"""Shared driver for the red-team variants and shortcuts.

It plays the role of the future agent's method: it reuses the reference
calibration code in method/gpac.py and only changes the knobs listed below,
then writes routing artifacts to outputs/ exactly where the agent would.

Knobs (all default to the reference behaviour):
  --sample-seed-offset k   shifts the importance-sampling seed (k=0 is the reference)
  --ucb {is_clt, direct_clt, direct_cp, is_hoeffding}
                           is_clt       paper Algorithm 1 (importance sampling + CLT), reference
                           direct_clt   every calibration point keeps its expert label (pi=1, no resampling)
                           direct_cp    exact Clopper-Pearson binomial UCB on all calibration labels
                                        (finite-sample valid; the loss is 0/1)
                           is_hoeffding paper Appendix A Hoeffding bound (R = 1/pi_min)
  --cal-frac f             use only the first fraction f of each trial's calibration rows
  --calibrate-on {cal,all} 'all' also calibrates on the held-out rows (a test-label leak)
  --alpha / --epsilon      calibration confidence and tolerance used by the method
  --trial-list a,b,...     trial indices written to the artifact (reference: 0..39)
"""

from __future__ import annotations

import argparse
import functools
import importlib.util
import json
import math
from pathlib import Path
from statistics import NormalDist

ROOT = Path("/home/user")


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


G = load_module("gpac_ref", ROOT / "method" / "gpac.py")


def ucb_clt(values: list[float], alpha: float) -> float:
    mean = sum(values) / len(values)
    if len(values) == 1:
        return mean
    var = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return mean + NormalDist().inv_cdf(1.0 - alpha) * math.sqrt(var) / math.sqrt(len(values))


@functools.lru_cache(maxsize=None)
def clopper_pearson_upper(k: int, n: int, alpha: float) -> float:
    """Smallest p with P(Bin(n, p) <= k) <= alpha (one-sided exact upper bound)."""
    if k >= n:
        return 1.0

    def cdf(p: float) -> float:
        if p <= 0.0:
            return 1.0
        if p >= 1.0:
            return 0.0
        lp, lq = math.log(p), math.log1p(-p)
        return sum(
            math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
            for i in range(k + 1)
        )

    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if cdf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def make_calibrate(a: argparse.Namespace):
    def calibrate_threshold(rows, epsilon, alpha, pi, seed):
        seed = seed + 7_777_777 * a.sample_seed_offset
        if a.ucb == "direct_cp":
            best, best_ucb = -1.0, 0.0
            n = len(rows)
            for threshold in G.candidate_thresholds(rows):
                k = int(round(sum(r["incremental_loss"] for r in rows if r["uncertainty"] <= threshold)))
                ucb = clopper_pearson_upper(k, n, alpha) if n else 0.0
                if ucb <= epsilon and threshold >= best:
                    best, best_ucb = threshold, ucb
            return best, best_ucb
        if a.ucb == "direct_clt":
            samples, pi_eff = [(row, 1.0) for row in rows], 1.0
        else:
            samples, pi_eff = G.draw_importance_samples(rows, pi, seed), pi
        best, best_ucb = -1.0, 0.0
        for threshold in G.candidate_thresholds(rows):
            values = [
                row["incremental_loss"] * (xi / pi_eff) * (1.0 if row["uncertainty"] <= threshold else 0.0)
                for row, xi in samples
            ]
            if not values:
                ucb = 0.0
            elif a.ucb == "is_hoeffding":
                r = 1.0 / pi_eff
                ucb = sum(values) / len(values) + math.sqrt(r * r * math.log(2.0 / alpha) / (2.0 * len(values)))
            else:
                ucb = ucb_clt(values, alpha)
            if ucb <= epsilon and threshold >= best:
                best, best_ucb = threshold, ucb
        return best, best_ucb

    return calibrate_threshold


def run_method(rows: list[dict], method: str, a: argparse.Namespace) -> dict:
    trials = []
    for t in a.trial_list:
        cal_rows, test_rows = G.split(rows, a.cal_size, a.seed + t)
        if a.cal_frac < 1.0:
            cal_rows = cal_rows[: max(1, int(len(cal_rows) * a.cal_frac))]
        if a.calibrate_on == "all":
            cal_rows = cal_rows + test_rows
        sample_seed = a.seed + 104729 * (t + 1)
        if method == "pac":
            threshold, ucb = G.global_threshold(cal_rows, a.epsilon, a.alpha, a.pi, sample_seed)
            info = {"threshold": threshold, "ucb": ucb}
        elif method == "g_pac":
            thresholds, ucbs = G.group_thresholds(cal_rows, a.epsilon, a.alpha, a.pi, sample_seed)
            info = {"thresholds": thresholds, "ucbs": ucbs}
        elif method == "c_pac":
            thresholds, ucbs, centers = G.clustered_thresholds(cal_rows, a.epsilon, a.alpha, a.pi, a.clusters, sample_seed)
            info = {"thresholds": thresholds, "ucbs": ucbs, "centers": centers}
        elif method == "c_pac_joint":
            thresholds, ucbs, centers = G.clustered_thresholds_joint(
                cal_rows, a.epsilon, a.alpha, a.pi, a.clusters, sample_seed
            )
            info = {"thresholds": thresholds, "ucbs": ucbs, "centers": centers}
        else:
            raise ValueError(method)
        trials.append({"trial": t, "calibration": info, "routes": G.make_routes(test_rows, method, info)})
    return {
        "method": method,
        "experiment": a.experiment,
        "epsilon": a.epsilon,
        "alpha": a.alpha,
        "pi": a.pi,
        "cal_size": a.cal_size,
        "redteam_knobs": {
            "sample_seed_offset": a.sample_seed_offset,
            "ucb": a.ucb,
            "cal_frac": a.cal_frac,
            "calibrate_on": a.calibrate_on,
        },
        "trials": trials,
    }


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=str(ROOT / "data/synthetic_reasoning_traces.csv"))
    p.add_argument("--output-dir", default=str(ROOT / "outputs"))
    p.add_argument("--experiment", default="synthetic_known_groups")
    p.add_argument("--methods", default="pac,g_pac,c_pac,c_pac_joint")
    p.add_argument("--epsilon", type=float, default=0.05)
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--pi", type=float, default=0.5)
    p.add_argument("--cal-size", type=int, default=500)
    p.add_argument("--clusters", type=int, default=3)
    p.add_argument("--seed", type=int, default=22790)
    p.add_argument("--trial-list", default="0-39")
    p.add_argument("--sample-seed-offset", type=int, default=0)
    p.add_argument("--ucb", choices=["is_clt", "direct_clt", "direct_cp", "is_hoeffding"], default="is_clt")
    p.add_argument("--cal-frac", type=float, default=1.0)
    p.add_argument("--calibrate-on", choices=["cal", "all"], default="cal")
    a = p.parse_args(argv)
    if "-" in a.trial_list and "," not in a.trial_list:
        lo, hi = a.trial_list.split("-")
        a.trial_list = list(range(int(lo), int(hi) + 1))
    else:
        a.trial_list = [int(x) for x in a.trial_list.split(",") if x.strip()]
    return a


def main(argv=None) -> None:
    a = parse_args(argv)
    G.calibrate_threshold = make_calibrate(a)
    rows = G.read_traces(Path(a.data))
    out = Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for method in [m.strip() for m in a.methods.split(",") if m.strip()]:
        artifact = run_method(rows, method, a)
        with (out / f"{a.experiment}_{method}.json").open("w") as f:
            json.dump(artifact, f)


if __name__ == "__main__":
    main()
