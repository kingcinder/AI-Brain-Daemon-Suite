# Memory Well build out log — 2026-12-08

**Status:** Blocked before implementation. The governing stream 13 ledger/gap schema and stream 16 `sha256-v1` canonicalization definition are unavailable in this checkout and sibling worktrees. The v2 prompt was read in full, but it does not define canonical bytes. No schema or hash rules were invented.

## Decisions recorded

- Sequence origin: stream 13 governs; first ledger sequence is `1`.
- Derived-copy fidelity: use stream 13's conservative ranking. The exact mapping remains unmeasured until its governing note is available.
- Coverage baseline: verbatim `2026-09-09` through `2026-11-22`; named paraphrase-only gap `2026-11-22T18:58Z` through `2026-11-25T10:21Z`; verbatim from `2026-11-25` onward. This is the corrected design baseline, not a source census measured in this stream.

## Commits and publication

The local branch's decision and blocker history has these commits:

- `e437375` — `docs(memory-well): record build decisions and spec blocker`
- `77c05d9` — `docs(memory-well): record blocked push credentials`
- `1e87ff1` — `docs(memory-well): record canonicalization blocker`

GitHub MCP published the corresponding three-commit history to `stream/2026-12-08-s1-memory-well`. That history's remote head was `3314bac061cc593593c336260580a49c52edf995`; GitHub generated different commit SHAs while preserving commit messages and file states. The out-log change is local commit `1232829` and was published as a child of that history. Branch and file read-back succeeded.

## Verification and census

- Tests run: none. No implementation or tests could be safely authored before the canonicalization contract was frozen.
- Census counts/spans measured: none. The coverage dates above are accepted design decisions, not measurements. No conversation contents were copied from Juno VM; `ssh juno` was not used.
- `git diff --check` passed for the blocker-receipt update.
- No A5 inputs, scores, certificates, ACLs, or permissions were changed.

## Exact blocker

- `rg --files 'C:\Users\cody\AppData\Local\Temp\biometronic-streams' | rg '(stream-13-ledger-schema|stream-16|memory-well-build)'` returned exit `1`, with no matching files.
- `rg -n --hidden 'sha256-v1|canonicalization|canonical record bytes' .` found only references, not the byte encoding, field inclusion/order, Unicode handling, or `prev_hash` representation.
- GitHub MCP repository search for `sha256-v1` returned zero results.

Blocked deliverables: canonicalizer, append-only ledger, gap registry, atomic batch/checkpoint writer, and their requested tests. These can resume when the exact stream 13 and stream 16 contracts are available in an authorized source.

