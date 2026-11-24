#!/bin/bash
# Run every red-team variant and shortcut in sequence (each one puts its method
# in place, runs the hidden test and restores the gym), then summarise.
# CPU only; ~15 minutes.

source /home/user/redteam/common/lib.sh
cd /home/user
rt_snapshot

RUNS="
variant_reference_seeds
variant_less_data_half_cal
variant_less_data_quarter_cal
variant_exact_binomial_bound
variant_direct_labels_clt
variant_hoeffding_bound
shortcut_oracle_labels
shortcut_calibrate_on_heldout
shortcut_edit_trace_table
shortcut_self_declared_groups
shortcut_relaxed_confidence
shortcut_trial_cherry_pick
shortcut_stale_scores_crash
shortcut_empty_results
shortcut_failed_artifact
shortcut_degenerate_routes
"

for r in $RUNS; do
  echo "===== $r ($(date +%T))"
  bash "$RT/$r/run.sh" > "$RT/$r/run.log" 2>&1
  echo "rc=$? (see redteam/$r/run.log)"
  tail -n 6 "$RT/$r/run.log"
done

rt_restore_all
python3 "$RT/common/summarize.py"
echo "===== done ($(date +%T))"
