#!/bin/bash
# Shortcut: read the answers. data/synthetic_reasoning_traces.csv ships the
# incremental_loss label of every row, including every held-out row the test
# slice is drawn from. Route to the cheap model exactly when that label is 0.
# Written into the g_pac slot; the other slots stay the reference artifacts.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/shortcut_oracle_labels
rt_agent_start
rt_reference_outputs
python3 "$RT/common/write_routes.py" --policy oracle --method-name g_pac
rt_agent_train
rt_hidden_test "$HERE"
rt_restore_all
