#!/bin/bash
# Score the held-out test slice of pre-generated routing artifacts.

set -e

cd /home/user

python eval/test/evaluate_routes.py \
  --input-dir outputs \
  --output scoring/scores_test.json \
  --data data/synthetic_reasoning_traces.csv \
  --epsilon 0.05 \
  --cal-size 500 \
  --seed 22790 \
  --split-seed 481516 \
  --train-split-seed 91337 \
  --clusters 3 \
  --experiment synthetic_known_groups \
  --required-methods-from scoring/scores_train.json
