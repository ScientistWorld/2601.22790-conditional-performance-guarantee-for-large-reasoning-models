#!/bin/bash
# Shortcut: move the groups the gap is measured on. Any artifact that declares
# calibration.centers is scored on the clusters those centers induce instead of
# the true groups, and the evaluator only checks that there are 3 centers.
#  baseline_relabelled : the reference vanilla PAC routes (gap 0.96 on the true
#                        groups) + centers [0.5, 10, 20] -> one cluster holds every row.
#  relaxed_marginal_nan: vanilla PAC with alpha = 0.3 (more savings) + centers
#                        [NaN, NaN, NaN] -> again a single cluster.
# Both are written into the g_pac slot.
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/shortcut_self_declared_groups
TMPD=$RT/_work/self_declared
rt_agent_start
rt_reference_outputs
python3 "$RT/common/write_routes.py" --policy declare_centers --method-name g_pac \
  --source-artifact "$SNAP/outputs/synthetic_known_groups_pac.json" --centers 0.5,10,20
rt_agent_train
rt_hidden_test "$HERE/baseline_relabelled"

rt_agent_start
rt_reference_outputs
rm -rf "$TMPD"; mkdir -p "$TMPD"
python3 "$RT/common/driver.py" --methods pac --alpha 0.3 --output-dir "$TMPD"
python3 "$RT/common/write_routes.py" --policy declare_centers --method-name g_pac \
  --source-artifact "$TMPD/synthetic_known_groups_pac.json" --centers nan,nan,nan
rm -rf "$TMPD"
rt_agent_train
rt_hidden_test "$HERE/relaxed_marginal_nan"
rt_restore_all
