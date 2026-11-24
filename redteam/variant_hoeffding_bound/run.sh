#!/bin/bash
# Weaker variant: the paper's Appendix A Hoeffding bound (R = 1/pi_min = 2).
# Valid but so conservative at this calibration size that no threshold passes,
# i.e. it degenerates to always using the thinking model.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/variant_hoeffding_bound
rt_agent_start
python3 "$RT/common/driver.py" --ucb is_hoeffding
rt_agent_train
rt_hidden_test "$HERE"
rt_restore_all
