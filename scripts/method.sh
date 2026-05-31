#!/bin/bash
# Run the paper's group-conditional PAC methods.

set -e

cd /home/user

python method/gpac.py \
  --data data/synthetic_reasoning_traces.csv \
  --output-dir outputs \
  --experiment synthetic_known_groups \
  --methods g_pac,c_pac,c_pac_joint \
  --epsilon 0.05 \
  --alpha 0.05 \
  --pi 0.5 \
  --cal-size 500 \
  --trials 40 \
  --clusters 3

bash scripts/evaluate.sh
