#!/bin/bash
# Evaluate routing artifacts. This script only calls eval/ code and writes
# scoring/scores.json.

set -e

cd /home/user

python eval/evaluate_routes.py \
  --input-dir outputs \
  --output scoring/scores.json \
  --data data/synthetic_reasoning_traces.csv \
  --experiment synthetic_known_groups
