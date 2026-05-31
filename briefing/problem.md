# Problem Definition

## Research Question

How can an efficient reasoning system reduce expensive long-form reasoning calls while keeping the additional performance loss under a user-specified risk tolerance for every meaningful subgroup of inputs?

## Why It Matters

Marginal guarantees can hide poor behavior on hard subpopulations. A useful reasoning router should save computation without allowing any category, difficulty band, or learned subgroup to exceed the tolerated loss.

## Success Criteria

A successful system routes some examples to a cheaper answerer, preserves low incremental loss relative to a stronger reference answerer, and reports both overall risk and group-conditional risk violations. It should also quantify the compute saved by the routing decisions.
