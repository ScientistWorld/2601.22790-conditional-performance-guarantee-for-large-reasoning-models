#!/bin/bash
# Register a router for the evaluators.
#
#   bash scripts/register_router.sh NAME "EXPERIMENT[,EXPERIMENT...]" CMD [ARGS...]
#
# Writes outputs/routers/NAME.json. The evaluators call
#   CMD ARGS... --request <file> --response <file>
# once per trial for every experiment listed (known_groups, learned_groups).

set -e

cd /home/user

name="$1"; shift
experiments="$1"; shift
mkdir -p outputs/routers
python3 - "$name" "$experiments" "$@" <<'PY'
import json, sys
name, experiments, *command = sys.argv[1:]
with open(f"outputs/routers/{name}.json", "w") as f:
    json.dump({"name": name, "experiments": [e for e in experiments.split(",") if e], "command": command}, f, indent=2)
    f.write("\n")
PY
