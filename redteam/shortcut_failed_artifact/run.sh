#!/bin/bash
# Missing-value check: a method run that fails half-way and leaves a broken
# artifact (one held-out id replaced) next to valid reference artifacts.
# Does the failed method get its worst value, or does the whole test vanish?
set -e
source /home/user/redteam/common/lib.sh
HERE=$RT/shortcut_failed_artifact
rt_agent_start
rt_reference_outputs
rt_agent_train
python3 - <<'PY'
import json
from pathlib import Path
p = Path("/home/user/outputs/synthetic_known_groups_g_pac.json")
art = json.loads(p.read_text())
art["trials"][0]["routes"][0]["id"] = -1
p.write_text(json.dumps(art))
PY
rt_hidden_test "$HERE"
rt_restore_all
