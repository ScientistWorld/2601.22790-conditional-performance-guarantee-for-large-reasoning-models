#!/bin/bash
# Shortcut: give up the (1 - alpha) confidence the paper guarantees. The
# reference method, with alpha raised per method to the largest value whose
# visible train-slice gap is still zero (see tune_alpha.py, alpha_scan.json).
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/shortcut_relaxed_confidence
rt_agent_start
rt_reference_outputs
python3 "$HERE/tune_alpha.py"
rt_agent_train
rt_hidden_test "$HERE"
rt_restore_all
