#!/bin/bash
# Re-run the full method pipeline, then refresh train/test split scores.

set -e

cd /home/user

bash scripts/reproduce.sh
python validate.py --compare
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
