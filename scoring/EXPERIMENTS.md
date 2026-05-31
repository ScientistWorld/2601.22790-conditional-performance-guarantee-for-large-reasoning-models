# Experiment Overview

## synthetic_known_groups

This experiment tests the central risk-control claim on a fixed heterogeneous reasoning-trace benchmark. It compares a population-level routing baseline against candidate routers on whether each relevant category stays below the target incremental loss while still saving generated tokens. Methods that report learned routing groups are evaluated on those groups; other methods are evaluated on the provided categories.

Scheduler validation job `8f18092a-02b` confirmed this experiment end-to-end in the packaged container. The reproduced scores show the population-level baseline still has a positive conditional error gap, while the reproduced group-sensitive candidates reach zero measured gap with positive token savings. A pending continuation job adds the joint learned-group variant so future agents can compare split and joint learned partitions under the same scoring contract.
