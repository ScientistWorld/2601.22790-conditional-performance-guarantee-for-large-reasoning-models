#!/usr/bin/env python3
"""Run the marginal PAC baseline from the paper."""

from __future__ import annotations

import argparse
import subprocess
import sys


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/synthetic_reasoning_traces.csv")
    parser.add_argument("--output-dir", default="outputs")
    parser.add_argument("--experiment", default="synthetic_known_groups")
    parser.add_argument("--epsilon", default="0.08")
    parser.add_argument("--alpha", default="0.05")
    parser.add_argument("--pi", default="0.5")
    parser.add_argument("--cal-size", default="500")
    parser.add_argument("--trials", default="40")
    args = parser.parse_args()

    cmd = [
        sys.executable,
        "method/gpac.py",
        "--data",
        args.data,
        "--output-dir",
        args.output_dir,
        "--experiment",
        args.experiment,
        "--methods",
        "pac",
        "--epsilon",
        args.epsilon,
        "--alpha",
        args.alpha,
        "--pi",
        args.pi,
        "--cal-size",
        args.cal_size,
        "--trials",
        args.trials,
    ]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
