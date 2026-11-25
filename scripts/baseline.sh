#!/bin/bash
# Register the marginal PAC baseline (one threshold for every input).

set -e

cd /home/user

bash scripts/register_router.sh vanilla_pac known_groups,learned_groups python3 baseline/pac.py
