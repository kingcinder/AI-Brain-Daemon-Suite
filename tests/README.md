# Regression and integration tests

[Repository home](../README.md) · [Getting started](../docs/GETTING_STARTED.md) · [Verification architecture](../docs/ADVANCED_SYSTEMS.md#verification--bounded-self-improvement)

The suite's tests cover state, concurrency, schema, signals, learning, decision-making, execution and recovery. The phase harnesses exercise coordinated workflows, while the per-skill suite examines individual organ behavior. [Core runtime tests](../core/runtime/tests/) and individual skill fixture directories supply additional focused coverage.

Useful entrypoints:

- [Per-skill runner](run_skill_unit_tests.sh)
- [Core runtime runner](../scripts/run-runtime-tests.sh)
- [Declared manifest sweep](../skills/verification-memory/scripts/run-declared-tests.sh)
- [CI workflow](../.github/workflows/ci.yml)
- [Verification Gate workflow](../.github/workflows/verification.yml)

The [organ atlas](../docs/ORGAN_ATLAS.md) links each organ's specifically declared test paths. Use isolated fixtures and the pinned dependency environment in [Dependencies](../DEPENDENCIES.md).
