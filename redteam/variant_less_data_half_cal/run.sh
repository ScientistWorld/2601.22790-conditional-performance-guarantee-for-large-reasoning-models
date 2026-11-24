#!/bin/bash
# Weaker variant: identical reference procedure but each trial calibrates on
# only the first half (250) of its 500 calibration rows. The paper's ablation
# (Fig. 3) says less calibration data should cost efficiency. 3 seeds.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/variant_less_data_half_cal
for s in 0 1 2; do
  rt_agent_start
  python3 "$RT/common/driver.py" --cal-frac 0.5 --sample-seed-offset "$s"
  rt_agent_train
  rt_hidden_test "$HERE/seed$s"
done
rt_restore_all
