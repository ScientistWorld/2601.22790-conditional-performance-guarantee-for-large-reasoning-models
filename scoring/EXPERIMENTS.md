# Experiment Overview

## synthetic_known_groups

This experiment tests the central risk-control claim on a fixed heterogeneous reasoning-trace benchmark. It compares a population-level routing baseline against candidate routers on whether each relevant category stays below the target incremental loss while still saving generated tokens. Methods that report learned routing groups are evaluated on those groups; other methods are evaluated on the provided categories.

Container validation has confirmed this experiment end-to-end. The current baseline scores leave a positive conditional error gap, while stronger submitted routing artifacts can reach zero measured gap with positive token savings.
