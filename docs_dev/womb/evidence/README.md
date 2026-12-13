# womb/evidence — how to read this pack (added 2026-12-13, fix crew F9)

Dated evidence snapshots (2026-12-01…09), preserved as captured. **Nothing
here is current status.** Paths inside (`~/.atlas-brain/workspace/…`,
`/home/hatch/.atlas-brain/…`, `C:\Users\cody\…`) are capture-time provenance
from the retired Atlas/codypc deployments — that tree now holds only
`logs/` and `workspace/memory/` on this host. Do not chase them as live
pointers, and do not rewrite the evidence files to "fix" them.

Reading guidance (inspector P9/P10):

- Repeated series (e.g. `c8-live-daemon-check` ×6, `e1-live-audit` ×6,
  `e1-remote-replicas-{788,793,797,814,834}`) are progressions: the
  latest-dated file in a series supersedes earlier ones. The
  `e1-remote-replicas-834` report correctly leaves E1 open.
- `*-latest.json` is provenance by name only — at inspection it was
  byte-identical to none of the dated files. Prefer a named dated file.
- `probes/rocm-determinism-1.json` ≡ `-2.json` and
  `probes/rocm-smoke-run1.json` ≡ `-run2.json` are intentional repeat-run
  evidence (identical output is the point), but carry no run timestamp.
- Mixed pass/fail verdicts inside are as recorded; a GREEN headline in one
  file does not override a FAIL recorded in another.
- Current-facing summaries that supersede parts of this pack:
  `../finish-out-checkpoint-2026-12-06.md`, `../gpu-envelope-rocm.md`
  (stack of record, S0–S4 pass 2026-12-07).
