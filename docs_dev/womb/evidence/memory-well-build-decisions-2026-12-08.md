# Memory Well build decisions — 2026-12-08

## Pre-build decisions

1. **Sequence origin:** stream 13 governs. Ledger sequence numbers start at `1`.
2. **Derived-copy fidelity:** adopt stream 13's conservative fidelity ranking. The ordered fidelity labels and mapping were not available in this checkout, so they remain unmeasured/unresolved until the referenced spec or stream 13 material is supplied.
3. **Coverage baseline:** use the corrected picture: verbatim coverage from `2026-09-09` through `2026-11-22`; named paraphrase-only gap from `2026-11-22T18:58Z` through `2026-11-25T10:21Z`; verbatim coverage from `2026-11-25` to now. No corpus counts or spans were measured in this stream.

## Blocker

The required specification could not be read, so implementation details that depend on its canonicalization contract are blocked.

- Command: `Get-Content -Raw 'docs_dev/womb/memory-well-codex-prompt-v2.md'`
- Error: `Get-Content: Cannot find path 'C:\Users\cody\AppData\Local\Temp\biometronic-streams\s1-memory-well\docs_dev\womb\memory-well-codex-prompt-v2.md' because it does not exist.`
- Follow-up: searched `C:/Users/cody/AppData/Local/Temp/biometronic-streams` for `memory-well-codex-prompt-v2`, `stream 13`, `stream 16`, and `memory-well-build-decisions`; no matching files were found. Checked all local branches and git history for the spec path; no match. No conversation content was read or copied.

The required branch push is also blocked by missing GitHub credentials in this environment.

- Command: `git push -u origin stream/2026-12-08-s1-memory-well`
- Error: `fatal: could not read Username for 'https://github.com': No such device or address`
- Credential check: `gh auth status` returned `You are not logged into any GitHub hosts. To log in, run: gh auth login`.

## Work not started

The exact `sha256-v1` canonicalization and dependent ledger implementation cannot be safely inferred without the required full specification and stream 16 definition. No code or tests were written. Census counts and spans remain unmeasured. The decision-record commit exists locally but could not be pushed.
