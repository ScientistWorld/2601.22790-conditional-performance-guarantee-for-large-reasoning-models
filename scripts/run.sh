#!/bin/bash
# TEMPORARY (red-team audit job): run every redteam/ variant and shortcut.
# The original scripts/run.sh is restored from git after the job.
set -e
cd /home/user
bash redteam/run_all.sh
