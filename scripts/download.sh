#!/bin/bash
# Estimated total download size: 0 GB
# Estimated disk usage after generation: <1 MB
#
# This reproduction uses deterministic synthetic reasoning traces because the
# paper's stored paired LLM outputs are not released. No external download is
# required; this script regenerates the portable trace data.

set -e

cd /home/user

if [ ! -e data/synthetic_reasoning_traces.csv ]; then
  python data/generate_synthetic_traces.py --output data/synthetic_reasoning_traces.csv --n 1200 --seed 260122790
fi
