# Memory Well fidelity follow-up — 2026-12-08

**Status: blocked before live reproduction. No fidelity fix or acceptance pass is claimed.** The authorized VM SSH route stopped forwarding before this session could read the ledger, source rows, or verifier output.

## Baseline and branch state

- Worktree branch: `stream/2026-12-08-s1-memory-well`. Initial local HEAD was `2e717a2febc3bdddf06443082c7281b8e28a501c`.
- GitHub MCP branch lookup found `stream/2026-12-08-s1-memory-well`; branch-ref read returned remote head `6b614d7af48f3f788052d3d879615c7beb824760`.
- Fetched branch blobs by branch name and compared Git blob SHA-1 after LF-normalizing local text. All seven S27 files matched: acceptance map `b1c95bf4139b82c379cc2d4fb5fb0f4540ab3f9d`; coverage wrapper `fe9e8a2eee7fb564399ccddc08c5ff6fe38c368a`; `cli.py` `681e66b87e1377373ddb44174b02c88f28b128f9`; `ingest.py` `c4091824d73e077fbb7f17825a16e6c353ccadfb`; `ledger.py` `0dc6cf0aa15b9d65ae3112444d39bd9e5d219c93`; `verify.py` `9fd770e556f0f2681c379fe98259f1a6dc851742`; S27 receipt `b26fe2875a7150f77e8f3fb9249d2ffdfd8f38ab`.
- No S27 blob mismatch found. The inherited dirty tree was committed locally as `cdd7d52a72531cc9b7dca8f621f2dde47d57b8ab` (`docs(memory-well): record published S27 state`).

## Live access and required baseline reproduction

- `ssh juno-admin 'id; hostname'` failed: `channel 0: open failed: connect failed: Connection refused` / `stdio forwarding failed` / `Connection closed by UNKNOWN port 65535`.
- `ssh juno 'id; hostname; command -v well-verify; command -v well'` failed with the same three lines.
- `ssh -o BatchMode=yes -o ConnectTimeout=8 hub-vps 'id; hostname; ss -ltnp | grep :2223 || true'` succeeded as `uid=1002(hub)` on `monetarium-node`; no `:2223` listener was printed. Local SSH config routes both Juno aliases through `hub-vps` to `127.0.0.1:2223`.
- Therefore the production verifier was not run in this session. Full verifier output, defect sequence list, and raw-source/ledger side-by-side evidence are **unavailable**, not empty. No per-class defect counts can be claimed.
- Local code inspection only: `ingest.py::_speaker` converts a role to string and returns that string as `speaker_raw`; `_record` passes the role to `_speaker`. This does not establish which raw input or source shape caused the live failures. `verify.py` was not changed.

## Work not performed

- No ingest change or ledger repair: no raw failing records were available to identify the source class and correct re-ingest path. No ledger file was edited.
- No fidelity sample re-run. Its status and defect list remain unmeasured in this session.
- Stream 22 probe labels were not re-baselined; the 44-probe battery and fresh-session behavior test did not run.
- Keepalive execution and its exit/log evidence were not available. Recovery inventory was not changed; recovery-guard was not run. No guard verdict or signature count is claimed.
- No verbatim conversation text was copied to a new destination.

## Remaining blocker

Restore the approved VM route by making the Juno SSH endpoint reachable at the configured `hub-vps` forwarding target, then rerun the exact production verifier and capture its complete JSON output. Continue only from the observed failing sequences and their raw rows. The earlier S27 counts remain historical receipt evidence, not a fresh measurement.

## Publication

This receipt contains only operational metadata and source-code inspection notes. It contains no conversation text. Publication is through authenticated GitHub MCP; shell `git push` was not used.

