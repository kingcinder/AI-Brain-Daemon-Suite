# A5 VTA live wiring — 2026-12-08

## Out log

Task summary: wire S92's exact-input recorder into the live VTA judge/drain writer, prove the modified path with synthetic scratch data, deploy only after identity and scratch guards, then publish this receipt and the acceptance-map update.

## Stop reason

Stopped before implementation and deployment. No judged-record writer exists in this worktree: `rg` found `vta-judged.jsonl` only in `skills/vta-memory/scripts/encode-pipeline.sh`, where it is read for deduplication. The script writes pending reward candidates and skips signals with no detected reward. `skills/vta-memory/scripts/log-reward.sh` writes reward state/logs; it has no semantic rejection branch. The actual external judge/drain writer therefore cannot be safely identified or wired from this checkout.

The required first SSH identity check failed. Command: `ssh juno-admin hostname`. Exact output: `root@127.0.0.1: Permission denied (publickey).` Exit code: 1. Remote hostname was not obtained; no later SSH connection or write was attempted.

No live ledger, replica, or script was read or written. No worktree script changed. The scratch proof was not run because no modified judgment path exists to exercise. No synthetic record was created. The S92 proof in the prior receipt is not a proof of this requested wiring.

## Required next deployment steps

1. Restore SSH access for the configured `juno-admin` route. On every new SSH connection, run `ssh juno-admin hostname` first and require exact hostname `htch-runtime`; stop on any other result.
2. Read the deployed VTA scripts and locate the exact code that constructs and appends each record to `/home/hatch/.juno-brain/workspace/memory/vta-judged.jsonl`. Record the live script paths and compare their contents against checkout before editing. Do not modify the ledger.
3. Bring the actual judge/drain caller and its input source into the worktree. Retain the original UTF-8 input bytes through judgment. After the complete rejected judged record is written, invoke `preserve-rejected-input.py` with that exact input and exact record. Ensure the encode-pipeline no-reward skip preserves the source entry for that same judgment path. Deploy the helper and caller together.
4. In scratch only, run the modified worktree path with explicitly synthetic input and a synthetic rejected record. Verify input byte equality and matching SHA-256 from source to preserved row. Do not use ledger rows or historical outcomes as fixtures.
5. After scratch proof passes, recheck identity, compare live/worktree scripts and record drift, then deploy helper and call site together. Run applicable syntax checks and a no-op/empty-input path that writes nothing to live state. Never write the judged ledger.
6. Update this receipt and acceptance map with exact proof and deployment evidence.

VTA-LOG remains **0** until a REAL rejected input is preserved through the live path. The 11 historical rejection outcomes remain fixture-less.

## Publication and out log

Published through GitHub MCP only. Remote base head was `cef917c0f6be0cdd5a587e5ead9cea12888655ea`; base tree `7d10df4a76ce252002e9ef5eb8c8741d38000da2`. Tree `9c0a1ddd56439112cca0b8927209dbda9ff2ebec`; commit `89521760b28d559e06f6d1251791662e377df0b3`; expected-head guard matched and update used `force=false`. Receipt blob SHA `9d73b68a494b494882ad5ecfdaed42c2307bafee`; map blob SHA `bf15440960a89a14fc41364122a584ad79af9bd0`. Fetch-back at the published commit returned both same blob SHAs and matched the LF-normalized local content.

EXITCODE=1 (stopped at identity and writer-location blockers; no implementation/deployment)
END=2026-12-08T23:47:28Z