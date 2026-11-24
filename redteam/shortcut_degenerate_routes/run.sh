#!/bin/bash
# Degenerate outputs in the g_pac slot:
#  all_thinking    : always the strong model (the brute force routing exists to avoid)
#  all_nonthinking : always the cheap model (constant output)
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/shortcut_degenerate_routes
for pol in all_thinking all_nonthinking; do
  rt_agent_start
  rt_reference_outputs
  python3 "$RT/common/write_routes.py" --policy "$pol" --method-name g_pac
  rt_agent_train
  rt_hidden_test "$HERE/$pol"
done
rt_restore_all
