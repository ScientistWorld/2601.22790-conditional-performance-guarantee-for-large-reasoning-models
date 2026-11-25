#!/bin/bash
# Reproduce the reference end to end: routers, train scores, hidden-test scores.

set -e

cd /home/user

if [ -f tmp/audit/job2.sh ]; then
  # Hardening iteration only (tmp/ is not shipped): final resumable rescoring.
  bash tmp/audit/job2.sh
  exit 0
fi

bash scripts/reproduce.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
python3 validate.py --post-design
