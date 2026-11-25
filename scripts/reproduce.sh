#!/bin/bash
# End-to-end reproduction: build the public data, register the baseline and
# the paper's routers, and score them on the public instances.

set -e

cd /home/user

bash scripts/download.sh
rm -rf outputs
mkdir -p outputs/routers
bash scripts/baseline.sh
bash scripts/method.sh
bash scripts/evaluate.sh
