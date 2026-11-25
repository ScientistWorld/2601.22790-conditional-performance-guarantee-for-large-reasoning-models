#!/bin/bash
# Register the paper's routers:
#   g_pac        -- known groups (Algorithm 2 with the CLT UCB of Algorithm 1)
#   c_pac        -- learned groups, split clustering/calibration (Section 3.2)
# The joint-clustering C-PAC variant is implemented (method/gpac.py --router
# c_pac_joint) but not registered: without the paper's unspecified extra gap
# term delta(n, k) it exceeds epsilon on average in some hidden level, so it is
# not a reference entry (see HARDENING.md).
# Calibration itself runs inside the evaluators, once per trial, on the
# calibration sets they supply.

set -e

cd /home/user

bash scripts/register_router.sh g_pac known_groups python3 method/gpac.py --router g_pac
bash scripts/register_router.sh c_pac learned_groups python3 method/gpac.py --router c_pac
