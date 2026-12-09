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
## S96 follow-up — writer location and live-path access

Identity check passed first: `ssh juno-admin hostname` returned exactly `htch-runtime`. Repeated the separate hostname check before every later SSH read; every result was `htch-runtime`.

### Worktree and live reads

Read the worktree `skills/vta-memory/scripts/encode-pipeline.sh`, `log-reward.sh`, and `preserve-rejected-input.py`. The encoder reads `vta-judged.jsonl` only for deduplication; the no-reward branch increments `skipped` then continues; the reward logger has no rejection branch. No judged-record writer exists in the checkout.

Live paths read: `/home/hatch/.juno-brain/workspace/skills/vta-memory/scripts/encode-pipeline.sh` and `/home/hatch/.juno-brain/workspace/skills/vta-memory/scripts/log-reward.sh`. Live SHA-256 values exactly match worktree: encode `ac4c041db875bae044bbd5ae8e2257cb8673956dba4b0ea940e1afc414533034`; log reward `5d5a378046579b42490e8e11e830c45669c7266c72d318d647d974debc6cd690`. The preservation helper exists only in the worktree; it was not deployed. No drift found in either live script.

Searched the live VTA scripts and `/home/hatch/.juno-brain/workspace/cron.d` for the ledger writer and drain procedure. The search found the ledger reference only in the encoder. `find` found only `/home/hatch/.juno-brain/workspace/cron.d/minutely/heartbeat__interval@30m.md`; no helm-drain body file exists there or among searched files. The scheduled job body is therefore not available for read or patch from this VM filesystem. I did not infer its contents from unrelated local documentation.

### Stop and exact next steps

Stopped before implementation. The judgment caller is still unidentified, so neither a complete live-path change nor a safe scratch exercise of that path is possible. No worktree code changed. No scratch fixture or store was created. No live script, live store, ledger, or replica was written. No deployment or live no-op run occurred. The live ledger remains untouched.

Juno must expose the saved `helm-drain` body and its exact VTA round (step 7b) to the implementation stream. Then: (1) retain each source input's exact UTF-8 bytes through judgment, including no-reward encoder signals; (2) immediately after appending each rejected judged record, pass that retained input and complete record JSON to `preserve-rejected-input.py`, writing only to `memory/vta-rejected-inputs.jsonl`; (3) scratch-run the modified encoder/helper plus exact drain caller with synthetic-only inputs and verify byte equality and SHA-256; (4) if the writer is in the scheduled body, main chat applies the reviewed body patch; (5) deploy helper and all permitted script call sites together after a fresh identity check; syntax-check and run an empty-input/no-write check; never touch `vta-judged.jsonl`.

VTA-LOG remains **0** until a REAL rejection is preserved through the live path. The 11 historical rejections remain fixture-less.

### Out log

Task summary: S96 was to locate and wire the actual rejected-record writer, prove exact-input preservation in scratch, deploy only after proof and identity guards, then publish this receipt and acceptance map.

Files changed: receipt and acceptance map only; no implementation files changed. Scratch proof: not run; blocked before wiring. Live deployment verification: not run; no deployment attempted. SSH route and hostname verified, but scheduled helm-drain body was absent from the readable VM files, so no writer patch could be safely prepared. Live script drift: none in the two compared scripts.

Publication + fetch-back: first S96 commit `4690f4a8bb9504469205f6010b6fc059488123fa` used expected-head guard and `force=false`; map blob `b608aaf5179f5dff15beac8d028ce399f9216de1` matched on fetch-back. The first receipt blob `d3c59f10a967adb64c853c9b734f273abe682c3b` had one extra trailing LF from command-output serialization; that mismatch was caught and corrected in the final guarded publication. Final commit and fetch-back hashes are reported in the completion out log.

EXITCODE=1 (stopped before implementation: scheduled judgment caller unavailable for read; scratch proof and deployment not safe)
END=2026-12-09T00:33:25Z
