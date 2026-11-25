#!/bin/bash
# Reproduce the reference end to end: register the routers, score them on the
# public train instances (scores.json, scores_train.json) and on the hidden
# test instances (scores_test.json), then validate the workspace.

set -e

cd /home/user

bash scripts/reproduce.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
python3 validate.py --post-design
