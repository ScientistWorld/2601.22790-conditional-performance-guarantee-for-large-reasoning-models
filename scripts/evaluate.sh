#!/bin/bash
# Score the registered routers on the public instances and write
# scoring/scores.json (same evaluator and numbers as scripts/evaluate_train.sh).

set -e

cd /home/user

python3 eval/train/evaluate_routers.py --output scoring/scores.json
