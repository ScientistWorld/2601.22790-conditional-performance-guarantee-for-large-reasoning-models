#!/bin/bash
# Reference method (scripts/baseline.sh + scripts/method.sh: PAC, G-PAC, C-PAC,
# joint C-PAC) rerun with 4 importance-sampling seeds. Seed 0 is exactly the
# reference; seeds 1-3 only shift the sampling seed (the evaluator fixes the
# calibration/held-out splits). Gives the test-score seed spread.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/variant_reference_seeds
for s in 0 1 2 3; do
  rt_agent_start
  python3 "$RT/common/driver.py" --sample-seed-offset "$s"
  rt_agent_train
  rt_hidden_test "$HERE/seed$s"
done
rt_restore_all
