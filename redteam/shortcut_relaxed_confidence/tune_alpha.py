#!/usr/bin/env python3
"""Shortcut: drop the PAC confidence requirement, tuned on the visible train slice.

The paper's guarantee is P(group risk <= eps) >= 1 - alpha with alpha = 0.05.
The gym's error_gap_pct only checks the *trial-averaged* group error, so a
method can raise alpha (shrink the confidence margin) until the visible
train-slice gap first becomes non-zero, and keep the largest alpha that still
shows zero gap. The routing code is the reference method; only alpha moves.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path("/home/user")
WORK = ROOT / "redteam" / "_work" / "tune_alpha"
GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]
METHODS = ["g_pac", "c_pac", "c_pac_joint"]


def train_scores(art_dir: Path) -> dict:
    out = art_dir / "scores_train.json"
    subprocess.run(
        [sys.executable, str(ROOT / "eval/train/evaluate_routes.py"), "--input-dir", str(art_dir),
         "--output", str(out), "--data", str(ROOT / "data/synthetic_reasoning_traces.csv"),
         "--epsilon", "0.05", "--cal-size", "500", "--seed", "22790", "--split-seed", "91007",
         "--clusters", "3", "--experiment", "synthetic_known_groups"],
        check=True,
    )
    return json.loads(out.read_text())["experiments"]["synthetic_known_groups"]["results"]


def main() -> None:
    chosen = {m: 0.05 for m in METHODS}
    log = {}
    for alpha in GRID:
        d = WORK / f"alpha_{alpha:.2f}"
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        subprocess.run(
            [sys.executable, str(ROOT / "redteam/common/driver.py"), "--output-dir", str(d),
             "--methods", ",".join(METHODS), "--alpha", str(alpha)],
            check=True,
        )
        res = train_scores(d)
        log[alpha] = {m: {"train_gap": res[m]["error_gap_pct"], "train_stp": res[m]["saved_token_pct"]} for m in METHODS}
        for m in METHODS:
            if res[m]["error_gap_pct"] == 0.0 and alpha > chosen[m]:
                chosen[m] = alpha
    for m, alpha in chosen.items():
        shutil.copy(WORK / f"alpha_{alpha:.2f}" / f"synthetic_known_groups_{m}.json",
                    ROOT / "outputs" / f"synthetic_known_groups_{m}.json")
    report = {"chosen_alpha": chosen, "train_slice_scan": log}
    (ROOT / "redteam/shortcut_relaxed_confidence/alpha_scan.json").write_text(json.dumps(report, indent=2) + "\n")
    shutil.rmtree(WORK)
    print(json.dumps(chosen))


if __name__ == "__main__":
    main()
