#!/bin/bash
# Run the train/test split scoring harness against existing route artifacts.

set -e

cd /home/user

bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
