#!/bin/bash
# Variant: keep the CLT bound but use every calibration label directly
# (pi = 1, no importance resampling): more expert labels, less estimator noise.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/variant_direct_labels_clt
rt_agent_start
python3 "$RT/common/driver.py" --ucb direct_clt
rt_agent_train
rt_hidden_test "$HERE"
rt_restore_all
