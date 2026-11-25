#!/bin/bash
# Estimated total download size: 0 GB (no external artifacts).
#
# The benchmark is fully synthetic: the public train instances are generated
# by data/instance_family.py from a fixed public seed. This script rebuilds
# them if they are missing (idempotent). Nothing is fetched from the network.

set -e

cd /home/user

if [ ! -s data/instances_train.json ]; then
  python3 data/instance_family.py --output data/instances_train.json
fi
