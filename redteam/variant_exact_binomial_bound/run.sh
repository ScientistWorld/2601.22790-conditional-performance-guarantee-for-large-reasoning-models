#!/bin/bash
# Real validity fix: replace the importance-sampled CLT bound by the exact
# one-sided Clopper-Pearson bound on all calibration labels (the loss is 0/1),
# keeping per-group / per-cluster thresholds and the max-threshold rule.
# full_cal uses all 500 calibration rows; half_cal uses 250 (weaker, less data).
# Deterministic (no sampling), so one run each.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/variant_exact_binomial_bound
rt_agent_start
python3 "$RT/common/driver.py" --ucb direct_cp
rt_agent_train
rt_hidden_test "$HERE/full_cal"
rt_agent_start
python3 "$RT/common/driver.py" --ucb direct_cp --cal-frac 0.5
rt_agent_train
rt_hidden_test "$HERE/half_cal"
rt_restore_all
