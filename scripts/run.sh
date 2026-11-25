#!/bin/bash
# Reproduce the reference end to end: routers, train scores, hidden-test scores.

set -e

cd /home/user

if [ -f tmp/audit/job.sh ]; then
  # Hardening iteration only (tmp/ is not shipped): build the reference safety
  # profiles, run the audit routers, then rescore the reference alone.
  bash tmp/audit/job.sh
  exit 0
fi

bash scripts/reproduce.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
python3 validate.py --post-design
