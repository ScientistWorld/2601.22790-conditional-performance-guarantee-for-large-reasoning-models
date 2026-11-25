#!/usr/bin/env python3
"""Build the hidden test instances (run once by the gym designer).

The test instances are drawn from the same public families as the train
instances (``data/instance_family.py``) but with a seed that exists only in
this directory, so their parameters -- the test answers -- are not visible
to a method under development. The output ``instances_test.json`` is
committed next to this file.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "data"))

from instance_family import make_instances  # noqa: E402

HIDDEN_INSTANCE_SEED = "gpac-test-86257cc72d9e7daf50e25a7fa58312bf"


def main() -> None:
    instances = make_instances(HIDDEN_INSTANCE_SEED, n_known=8, n_learned=6, prefix="test")
    with (HERE / "instances_test.json").open("w") as f:
        json.dump(instances, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
