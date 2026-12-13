# Offline diagnostic protocol

This branch is independent of runtime work. No runtime imports or deployment steps are required. The inventory at c99ead73ad281c72f392307ec3fb4ae7e45fe197 contains a provider wrapper at core/spawn/spawn-provider.sh (Git blob d5a35e09847079ac5a8eec2adc0914ee1f73d9bd) and a Python graph definition at skills/womb-memory/foundation/model.py (efec640439cd3d8e851f824ab86cb416555ecf70). Source inspection identifies declared interfaces. The queue wrapper provides no tensor observations. No authorized live weights, activations, or fixed runtime trace are part of this experiment. Do not import the graph or call the provider.

## Preregistered test

Use all eight triples of bits (x, g, z) in lexical order. The output is x when g is one and zero otherwise. The third input is declared but unused. The primary hypothesis predicts two changed outputs on replacing g with zero. The null predicts zero. Require exact integer equality over the complete domain, including three repeats of the original. Reject the hypothesis for any other result. These are deterministic finite counts. No confidence interval or extrapolation is warranted.

Check the following conditions before interpreting the primary contrast.

- Flipping g changes four rows. Flipping z changes none. Removing the contribution gives the all-zero output. Restoring it restores all eight outputs.
- An equivalent lookup by conditional expression reproduces every output. A same-length vector formed by adding bits modulo two differs.
- In a redundant version using the logical OR of two copies of g, removing either copy alone leaves every output unchanged. Removing both changes two. Absence of a single omission effect does not establish disconnection.
- Serialize only the original eight integers, their fixed ordering and version 1 metadata as JSON. Compare with an independently specified expected vector and a digest kept outside the object. Reject a changed version, order, value or digest, including equal-length substitutions.

## Scope and stop rules

The exercise calibrates the inspector against known boolean dependencies. It cannot establish that a real organ uses a particular internal pathway, that a model generalizes, or that two systems share identity. A matching serialization preserves these values only. No evidence of behavior across backends, memory continuity, parameter inheritance, or authority follows. Stop on unexpected external data, non-integer inputs, execution requests, missing evidence or mismatched controls. Report every failed contrast. No tuning against observed outputs or propagation to a runtime branch.
