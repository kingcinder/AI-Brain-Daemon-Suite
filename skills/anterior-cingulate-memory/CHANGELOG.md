# Changelog

All notable changes to the Anterior Cingulate Memory ⚡ skill.

## [2026-11-20] Atlas-direct scrub

- llm-call.sh replaced by atlas-ask.sh (identical copy in prefrontal-cortex-memory): asks Atlas through the helm queue; no model server, no --base-url/--model. Env is ATLAS_* (ATLAS_TIMEOUT/ATLAS_QUEUE_WAIT/ATLAS_RETRIES/ATLAS_LABEL).
- Conflict-detection pipeline asks Atlas via atlas-ask.sh (fail-open behavior unchanged).

## [1.0.0] - undated in _meta.json

### Added
- Suite-consolidation baseline entry, created 2026-11-08 during the AI Brain
  Daemon Suite completeness audit. This package shipped without a
  changelog; the version and date above are as recorded in `_meta.json`.
  Earlier history, where any exists, is documented in `SKILL.md` only —
  no change history has been reconstructed or invented for this file.
