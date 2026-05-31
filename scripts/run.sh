#!/bin/bash
# CPU smoke/reproduction job for G-PAC on deterministic reasoning traces.

set -e

cd /home/user

bash scripts/reproduce.sh
python validate.py --compare
