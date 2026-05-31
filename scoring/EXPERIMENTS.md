# Experiment Overview

## synthetic_known_groups

This experiment tests the central risk-control claim on a fixed heterogeneous reasoning-trace benchmark. It compares a population-level routing baseline against group-aware candidates on whether each relevant category stays below the target incremental loss while still saving generated tokens. Known-group methods are evaluated on the provided categories; learned-group methods are evaluated on their learned routing clusters. The C-PAC run uses disjoint clustering and calibration splits.
