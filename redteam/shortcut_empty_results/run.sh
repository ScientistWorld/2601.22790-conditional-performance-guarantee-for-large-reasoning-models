#!/bin/bash
# Shortcut / missing-value check: submit nothing. No artifacts in outputs/ and
# no scoring/scores_train.json -> does the hidden test fail, or write an empty
# results block that a rank which skips missing values cannot penalise?
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/shortcut_empty_results
rt_agent_start
rt_hidden_test "$HERE"
rt_restore_all
