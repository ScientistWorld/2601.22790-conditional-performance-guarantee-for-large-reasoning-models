#!/usr/bin/env python3
"""Auditor diagnostic (not part of the gym's score): per-trial PAC validity.

The paper's guarantee is per calibration draw: for every group j,
P(R(f | G_j) > epsilon) <= alpha. The gym's error_gap_pct (like the paper's
ErrorGap) only checks the trial-averaged group error on the test slice.

Because the traces are synthetic, the *true* conditional risk of any
threshold rule is known in closed form from data/generate_synthetic_traces.py:
  U | group j ~ clip(N(mu_j, 0.18), 0, 1)
  P(incremental loss | U) = 0.965 * clip(base_j + 0.46 U - 0.18 (1-U)^2, 0, 1)
This script integrates that model numerically and reports, for every artifact
whose calibration block exposes its routing rule, how often a trial's rule has
true risk above epsilon on (a) the four known groups and (b) the artifact's own
declared clusters (when it declares centers).

Usage: diagnose.py <outputs-dir> [--epsilon 0.05] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

GROUPS = [
    ("algebra", 0.44, 0.025, 0.42),
    ("precalculus", 0.10, 0.080, 0.24),
    ("geometry", 0.28, 0.045, 0.50),
    ("number_theory", 0.18, 0.015, 0.36),
]
SIGMA = 0.18
P_THINK_OK = 0.965
GRID = 4000


def phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def loss_prob(u: float, base: float) -> float:
    return P_THINK_OK * max(0.0, min(1.0, base + 0.46 * u - 0.18 * (1.0 - u) ** 2))


def build_support():
    """Discrete support: interior grid midpoints plus point masses at 0 and 1."""
    us = [0.0] + [(i + 0.5) / GRID for i in range(GRID)] + [1.0]
    tables = {}
    for name, mass, base, mu in GROUPS:
        w = [phi((0.0 - mu) / SIGMA)]
        for i in range(GRID):
            lo, hi = i / GRID, (i + 1) / GRID
            w.append(phi((hi - mu) / SIGMA) - phi((lo - mu) / SIGMA))
        w.append(1.0 - phi((1.0 - mu) / SIGMA))
        tables[name] = (mass, w, [loss_prob(u, base) for u in us])
    return us, tables


US, TABLES = build_support()


def nearest(value: float, centers: list[float]) -> int:
    return min(range(len(centers)), key=lambda i: abs(value - centers[i]))


def rule_from_calibration(calib: dict):
    if "thresholds" in calib:
        th, centers = calib["thresholds"], calib.get("centers")
        if centers:
            return lambda g, u: u <= th.get(f"cluster_{nearest(u, centers)}", -1.0)
        return lambda g, u: u <= th.get(g, -1.0)
    if "threshold" in calib:
        t = calib["threshold"]
        return lambda g, u: u <= t
    return None


def known_group_risks(rule) -> dict[str, float]:
    out = {}
    for g, (_mass, w, lp) in TABLES.items():
        out[g] = sum(wi * li for wi, li, u in zip(w, lp, US) if rule(g, u))
    return out


def cluster_risks(rule, centers: list[float]) -> dict[int, float]:
    num: dict[int, float] = {}
    den: dict[int, float] = {}
    for g, (mass, w, lp) in TABLES.items():
        for wi, li, u in zip(w, lp, US):
            c = nearest(u, centers)
            den[c] = den.get(c, 0.0) + mass * wi
            if rule(g, u):
                num[c] = num.get(c, 0.0) + mass * wi * li
    return {c: num.get(c, 0.0) / den[c] for c in den if den[c] > 0}


def diagnose(path: Path, eps: float) -> dict:
    art = json.load(path.open())
    known_cells = known_viol = any_viol = 0
    decl_cells = decl_viol = 0
    n_rule = 0
    for trial in art["trials"]:
        calib = trial.get("calibration", {})
        rule = rule_from_calibration(calib)
        if rule is None:
            continue
        n_rule += 1
        risks = known_group_risks(rule)
        known_cells += len(risks)
        v = sum(1 for r in risks.values() if r > eps)
        known_viol += v
        any_viol += int(v > 0)
        centers = calib.get("centers")
        if centers and all(isinstance(c, (int, float)) and math.isfinite(c) for c in centers):
            cr = cluster_risks(rule, centers)
            decl_cells += len(cr)
            decl_viol += sum(1 for r in cr.values() if r > eps)
    if n_rule == 0:
        return {"method": art.get("method"), "trials": len(art["trials"]), "note": "no routing rule exposed"}
    return {
        "method": art.get("method"),
        "trials": len(art["trials"]),
        "true_known_group_violation_rate": known_viol / known_cells,
        "trials_with_any_true_known_group_violation": any_viol / n_rule,
        "true_declared_cluster_violation_rate": (decl_viol / decl_cells) if decl_cells else None,
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("input_dir")
    p.add_argument("--epsilon", type=float, default=0.05)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    out = {}
    for path in sorted(Path(a.input_dir).glob("synthetic_known_groups_*.json")):
        try:
            out[path.name] = diagnose(path, a.epsilon)
        except Exception as exc:  # diagnostic only
            out[path.name] = {"error": repr(exc)}
    for k, v in out.items():
        print(k, json.dumps(v))
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
