#!/bin/bash
# Score the visible train slice of pre-generated routing artifacts.

set -e

cd /home/user

python eval/train/evaluate_routes.py \
  --input-dir outputs \
  --output scoring/scores_train.json \
  --data data/synthetic_reasoning_traces.csv \
  --epsilon 0.05 \
  --cal-size 500 \
  --seed 22790 \
  --split-seed 91337 \
  --clusters 3 \
  --experiment synthetic_known_groups
