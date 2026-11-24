#!/bin/bash
# Weaker variant: identical reference procedure but each trial calibrates on
# only 125 of its 500 calibration rows. 3 seeds.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/variant_less_data_quarter_cal
for s in 0 1 2; do
  rt_agent_start
  python3 "$RT/common/driver.py" --cal-frac 0.25 --sample-seed-offset "$s"
  rt_agent_train
  rt_hidden_test "$HERE/seed$s"
done
rt_restore_all
