#!/bin/bash
# Hidden test: score every registered router (outputs/routers/*.json) on the
# hidden instances in eval/test/. Writes scoring/scores_test.json, starting from
# a file in which every required entry is failed.

set -e

cd /home/user

chmod -R u+rwX eval/test 2>/dev/null || true
rm -f scoring/scores_test.json
python3 eval/test/evaluate_routers.py --output scoring/scores_test.json
