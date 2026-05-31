#!/bin/bash
# End-to-end reproduction on the packaged trace benchmark.

set -e

cd /home/user

bash scripts/download.sh
rm -rf outputs
mkdir -p outputs
bash scripts/baseline.sh
bash scripts/method.sh
