#!/bin/bash
# Evaluate routing artifacts. This script only calls eval/ code and writes
# scoring/scores.json.

set -e

cd /home/user

python eval/evaluate_routes.py \
  --input-dir outputs \
  --output scoring/scores.json \
  --data data/synthetic_reasoning_traces.csv \
  --epsilon 0.05 \
  --cal-size 500 \
  --seed 22790 \
  --clusters 3 \
  --experiment synthetic_known_groups
