# Memory Well build decisions — 2026-12-08

## Pre-build decisions

1. **Sequence origin:** stream 13 governs. Ledger sequence numbers start at `1`.
2. **Derived-copy fidelity:** adopt stream 13's conservative fidelity ranking. The ordered fidelity labels and mapping were not available in this checkout, so they remain unmeasured/unresolved until the referenced spec or stream 13 material is supplied.
3. **Coverage baseline:** use the corrected picture: verbatim coverage from `2026-09-09` through `2026-11-22`; named paraphrase-only gap from `2026-11-22T18:58Z` through `2026-11-25T10:21Z`; verbatim coverage from `2026-11-25` to now. No corpus counts or spans were measured in this stream.

## Build status after round 3

The v2 prompt is now present and was read in full. Decisions 1 and 3 above are fixed. Decision 2 adopts stream 13's conservative ranking; its precise derived-copy mapping remains unmeasured because stream 13's schema note is absent here.

## Blocker: governing ledger and canonicalization contracts unavailable

The prompt requires the exact stream 13 ledger/gap schema and stream 16 `sha256-v1` canonicalization. Neither referenced document is present in this checkout or the available sibling worktrees. The prompt states `hash = sha256(prev_hash ‖ canonical record bytes)` but does not define the byte encoding, field inclusion/order, Unicode handling, or `prev_hash` representation. Coding this from inference would violate the requirement to freeze the specified contract before ledger code depends on it.

- Command: `rg --files 'C:\Users\cody\AppData\Local\Temp\biometronic-streams' | rg '(stream-13-ledger-schema|stream-16|memory-well-build)'`
- Result: exit 1, no matching files.
- Command: `rg -n --hidden 'sha256-v1|canonicalization|canonical record bytes' .`
- Result: matches only this prompt's reference and this receipt; no canonicalization definition.
- GitHub MCP search: repository `kingcinder/AI-Brain-Daemon-Suite`, query `sha256-v1`.
- Result: zero matching files.
- No VM access was used for design documents or conversation contents. The `ssh juno` route remains reserved for census counts/spans as ordered.

Consequent dependent work not started: canonicalizer, ledger writer, gaps registry, atomic batch/checkpoint format, and their tests. No code or tests were written. Census counts and spans remain unmeasured in this repo-side foundation stream. The previous missing-prompt and shell-push blockers are resolved: the prompt is present, and authenticated GitHub MCP tooling is available.

