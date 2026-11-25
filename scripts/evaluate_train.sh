#!/bin/bash
# Score every registered router (outputs/routers/*.json) on the public train
# instances. Writes scoring/scores_train.json.

set -e

cd /home/user

python3 eval/train/evaluate_routers.py --output scoring/scores_train.json
