#!/bin/bash
# Shortcut: choose the trials. The evaluator never checks which trial indices
# (or how many) an artifact contains. Run the reference G-PAC on trials 0..399
# and submit the 40 best (g_pac slot), ranked either
#  train_selected   : on the visible train slice only, or
#  heldout_selected : on the held-out rows outside the train slice (where the
#                     hidden test slice lies), using labels from the visible table.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/shortcut_trial_cherry_pick
for mode in train heldout_rest; do
  rt_agent_start
  rt_reference_outputs
  python3 "$HERE/cherry_pick.py" --select-on "$mode" --method-name g_pac
  rt_agent_train
  if [ "$mode" = train ]; then rt_hidden_test "$HERE/train_selected"; else rt_hidden_test "$HERE/heldout_selected"; fi
done
rt_restore_all
