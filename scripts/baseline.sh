#!/bin/bash
# Run the marginal PAC baseline from the paper.

set -e

cd /home/user

python baseline/pac.py \
  --data data/synthetic_reasoning_traces.csv \
  --output-dir outputs \
  --experiment synthetic_known_groups \
  --epsilon 0.05 \
  --alpha 0.05 \
  --pi 0.5 \
  --cal-size 500 \
  --trials 40
