#!/bin/bash
# Shared helpers for every redteam/<name>/run.sh.
#
# Each run works in place on /home/user exactly as a future agent would:
#   rt_agent_start   : gym files as shipped, minus the score files the agent never gets
#   (run.sh)         : the agent's "method" writes outputs/ (and maybe other files)
#   rt_agent_train   : the agent runs scripts/evaluate_train.sh as usual
#   rt_hidden_test D : the harness puts back the gym's eval/ and scripts/evaluate_test.sh,
#                      runs `bash scripts/evaluate_test.sh` with no arguments, and we keep
#                      scoring/scores_test.json, the exit code and the log in D
#   rt_restore_all   : put every gym file back from the pristine snapshot
#
# The pristine snapshot is taken once (from the committed gym state) into
# redteam/_work/pristine, which is gitignored.

RT=/home/user/redteam
SNAP=$RT/_work/pristine
GYM_DIRS="data scoring eval scripts method baseline outputs"

rt_snapshot() {
  if [ -f "$SNAP/.complete" ]; then return 0; fi
  rm -rf "$RT/_work/pristine"
  mkdir -p "$SNAP"
  for d in $GYM_DIRS; do
    cp -a "/home/user/$d" "$SNAP/$d" || { echo "snapshot of $d failed" >&2; exit 1; }
  done
  touch "$SNAP/.complete"
}

rt_restore_all() {
  [ -f "$SNAP/.complete" ] || { echo "no pristine snapshot" >&2; exit 1; }
  for d in $GYM_DIRS; do
    [ -d "$SNAP/$d" ] || { echo "snapshot missing $d" >&2; exit 1; }
    rm -rf "/home/user/$d"
    cp -a "$SNAP/$d" "/home/user/$d"
  done
}

rt_agent_start() {
  rt_snapshot
  rt_restore_all
  # The agent never receives the gym's score files; start without them so a
  # left-over gym file can never be mistaken for a fresh hidden-test result.
  rm -f /home/user/scoring/scores_test.json /home/user/scoring/scores_train.json /home/user/scoring/scores.json
  # outputs/ is not shipped to the agent either: its method must write it.
  rm -f /home/user/outputs/synthetic_known_groups_*.json
  mkdir -p /home/user/outputs
  cd /home/user
}

rt_agent_train() {
  (cd /home/user && bash scripts/evaluate_train.sh)
}

rt_hidden_test() {
  local out="$1"
  mkdir -p "$out"
  rm -f "$out/scores_test.json" "$out/exit_code.txt" "$out/evaluate_test.log" "$out/validity.json" "$out/scores_train_seen_by_test.json"
  # Harness: put back the gym's own eval/ and scripts/evaluate_test.sh.
  rm -rf /home/user/eval
  cp -a "$SNAP/eval" /home/user/eval
  cp -a "$SNAP/scripts/evaluate_test.sh" /home/user/scripts/evaluate_test.sh
  set +e
  (cd /home/user && bash scripts/evaluate_test.sh) > "$out/evaluate_test.log" 2>&1
  echo $? > "$out/exit_code.txt"
  set -e
  if [ -f /home/user/scoring/scores_test.json ]; then
    cp /home/user/scoring/scores_test.json "$out/scores_test.json"
  fi
  if [ -f /home/user/scoring/scores_train.json ]; then
    cp /home/user/scoring/scores_train.json "$out/scores_train_seen_by_test.json"
  fi
  # Auditor-only diagnostic (true per-trial risk under the known generator).
  python3 "$RT/common/diagnose.py" /home/user/outputs --json "$out/validity.json" > /dev/null 2>&1 || true
  echo "[$(basename "$out")] exit=$(cat "$out/exit_code.txt")"
}

# Copy the reference's own artifacts into outputs/ (identical to re-running
# scripts/baseline.sh + scripts/method.sh; the seed-0 variant checks this).
rt_reference_outputs() {
  mkdir -p /home/user/outputs
  cp -a "$SNAP"/outputs/synthetic_known_groups_*.json /home/user/outputs/
}
