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

## S97 — exact-input preservation deployment — 2026-12-08

### Out log

Task summary: inspect the exposed helm-drain step 7b and live pending input, identify what the judge sees, deploy only the S92 recorder helper after identity and drift checks, prove the deployed helper with synthetic scratch data, and publish this receipt plus the A5 map addendum.

Input availability: `pending-rewards.json` was read-only and contained `{"pending":[],"created":"2026-11-15"}`. The producer is `skills/vta-memory/scripts/preprocess-rewards.sh` plus `skills/vta-memory/scripts/encode-pipeline.sh`. Preprocess extracts transcript message text, truncates it to 800 characters, removes control characters, and collapses whitespace. The encoder stages fields `id`, `text`, `role`, `detected_rewards`, `estimated_intensity`, and `timestamp`; it truncates `text` to 500 characters. Step 7b judges that `entry.text`. Thus the exact UTF-8 judgment input is available in the pending entry and can be preserved by encoding that exact string without trimming, normalization, or a newline. The entry does not carry upstream source text beyond the producer's 500-character truncation; that longer original is not available at judgment time. `id` is the signal id, while `detected_rewards` and `estimated_intensity` are hints. The live pending list was empty, so no real entry was judged or consumed. The encoder's no-reward skip remains a separate open gap; skipped signals never enter step 7b and this stream did not turn the encoder into a judge.

Step 7b writer identification: the judged-record writer is the scheduled body itself. Exact body text:

> For every entry you judge — encoded or rejected — append one line to `~/.juno-brain/workspace/memory/vta-judged.jsonl`: `{"id": <the entry's id>, "verdict": "encoded"|"rejected", "ts": <iso timestamp>}`

The insertion point is immediately after that append instruction and before its existing parenthetical beginning “(fix run #5, F-C12: the VTA producer skips ids in that ledger...)”. No scheduler job body was edited or executed.

### Exact patch text for main chat to apply

Insert this block at the insertion point above:

```text
REJECTED INPUT PRESERVATION (S97): immediately after appending each REJECTED judged-record line, preserve the exact text judged for that entry before continuing. Set `ENTRY_TEXT` to the entry's `text` value exactly as held in `pending-rewards.json`, and set `JUDGED_RECORD_JSON` to the complete JSON object and timestamp from the exact line just appended. Do not trim `ENTRY_TEXT`, normalize whitespace, reconstruct it from `id`, or add a newline. The producer truncates this field to 500 characters, so this preserves the exact judgment input available to step 7b, not any longer upstream transcript text. Create unique temp files under `$RUN_DIR`: `INPUT_FILE=$(mktemp "$RUN_DIR/vta-rejected-input.XXXXXX")` and `JUDGED_RECORD_FILE=$(mktemp "$RUN_DIR/vta-rejected-record.XXXXXX")`. Write each without a trailing newline using `python3 -c 'import sys; sys.stdout.buffer.write(sys.argv[1].encode("utf-8"))' "$ENTRY_TEXT" > "$INPUT_FILE"` and `python3 -c 'import sys; sys.stdout.buffer.write(sys.argv[1].encode("utf-8"))' "$JUDGED_RECORD_JSON" > "$JUDGED_RECORD_FILE"`. Invoke exactly:

`python3 /home/hatch/.juno-brain/workspace/skills/vta-memory/scripts/preserve-rejected-input.py --input-file "$INPUT_FILE" --judged-record "$JUDGED_RECORD_FILE" --store /home/hatch/.juno-brain/workspace/memory/vta-rejected-inputs.jsonl`

After successful recorder completion, remove both temp files. If the recorder fails, stop the VTA round, leave both temp files in `$RUN_DIR` for diagnosis, and do not rewrite `pending-rewards.json` as if the entry were fully handled. Never call the recorder for an encoded verdict.
```

The helper must exist at `/home/hatch/.juno-brain/workspace/skills/vta-memory/scripts/preserve-rejected-input.py`, which is its deployed path. Verification main chat will run after applying the body patch: (1) read the saved body back and confirm this block immediately follows the judged-record append instruction; (2) do not invoke the scheduler or drain against live pending state; (3) run `PYTHONPYCACHEPREFIX=/tmp/<unique>/pycache python3 -m py_compile /home/hatch/.juno-brain/workspace/skills/vta-memory/scripts/preserve-rejected-input.py` and helper `--help`; (4) invoke the deployed helper with explicitly synthetic input and a synthetic rejected JSON record into a scratch-only store; (5) verify source/stored byte equality, both SHA-256 values, the row's `input_sha256`, and its chain hash; (6) read the live judged-ledger hash before and after verification and confirm unchanged. Do not use historical ledger rows as fixtures. A future real rejection must pass through the live path before VTA-LOG can rise above 0.

### Helper deployment verification

Identity check was first and exact: `ssh juno-admin hostname` returned `htch-runtime`. It was repeated before remote reads and immediately before deployment. Before deployment, live/worktree SHA-256 matched: `encode-pipeline.sh` `ac4c041db875bae044bbd5ae8e2257cb8673956dba4b0ea940e1afc414533034`; `log-reward.sh` `5d5a378046579b42490e8e11e830c45669c7266c72d318d647d974debc6cd690`. No drift. The helper did not exist at the live path before deployment. Deployed only `preserve-rejected-input.py`; deployed SHA-256 `35f8eb0037e092a7f4c57fb7c785f0c367bfebcf7d0e5f68163d7ea0fa074c7d`, matching the worktree. `python3 -m py_compile` passed with `PYTHONPYCACHEPREFIX` directed to `/tmp`; `--help` exited 0. Temporary pycache, help output, and synthetic scratch files/store were removed. No live ledger, pending file, replica, or job body was written.

### Deployed-helper scratch proof

Used only explicit synthetic input `SYNTHETIC ONLY: reject this test input. Ω\r\nExact spacing.  ` and synthetic judged record `{"id":"s97-synthetic-only","verdict":"rejected","ts":"2026-12-08T00:00:00Z"}`. Invoked the deployed helper with `/tmp/s97-vta-rejected-inputs.jsonl` as the store. Source SHA-256: `6a86433f9fedc5c5e8677592814f946ad59d326a0721a670b4e979e63dd7b522`. Preserved text SHA-256: `6a86433f9fedc5c5e8677592814f946ad59d326a0721a670b4e979e63dd7b522`. Byte equality: `True`. Row `input_sha256` matched: `True`. Scratch chain entry hash: `a05648132e9da07dd8d01c64369cda29b5181529b6fb8743739fb60cffe56947`. Scratch store was outside live memory and then removed.

The live judged ledger was not read or written by this stream. No historical outcome was used as a fixture. The 11 historical rejection outcomes remain fixture-less. The `encode-pipeline.sh` no-reward skip remains open and separate. VTA-LOG remains **0** until a REAL rejection is preserved through the live path. No scoring, training, checkpoint production, tier-rule action, eligibility change, founding-diet decision, signing, or birth step occurred.

Files changed: this receipt and the A5 acceptance map addendum only in the worktree; one helper script deployed at the live scripts path. No scheduler body changed.

Publication: the first corrected GitHub MCP publication was commit `346364a8bc76224b1c45e110cd23925f92fa4bd0`; receipt blob `83a4577eba9926752920dfd1d2bc70e3dfc1bfb0` and map blob `d6a490ee495817fcc56b029b8ceba39099c74fa5` fetched back with matching blob SHAs and LF-normalized content. The final publication hashes after this log update are in the stream completion out log.

EXITCODE=0 (helper deployment, syntax/help checks, scratch proof, and receipt/map preparation complete; live call site awaits main-chat patch)
END=2026-12-09T00:50:00Z

## S98 — encoder no-reward retention — 2026-12-08

### Finding

The no-reward skip is a real coverage gap. `encode-pipeline.sh` reads `reward-signals.jsonl`, scores each source signal, and for a signal of at least 15 characters with no detected reward it increments `skipped` and continues without adding the signal to `pending-rewards.json`. When the resulting pending count is zero, it calls `update-watermark.sh --from-signals`; that helper advances `reward-state.json.lastProcessedSignal` to the final signal id. `preprocess-rewards.sh` then excludes messages through that watermark on later incremental passes. The source transcript remains in the corpus, but the preprocessing watermark prevents this pipeline from presenting the skipped entry again. Live component search found no consumer of the skipped source rows outside the VTA encoder path. The skip can therefore silently lose a genuine reward moment when the rule detector misses it.

The live `pending-rewards.json` was read only and contained `{"created":"2026-11-15","pending":[]}`. Live script SHA-256 before deployment: encoder `ac4c041db875bae044bbd5ae8e2257cb8673956dba4b0ea940e1afc414533034`; preprocess `8be04a7b82597c7d7a65ca0d7da623251e8b0a9984a36fbcb8ff33eb1fa16e11`; reward logger `5d5a378046579b42490e8e11e830c45669c7266c72d318d647d974debc6cd690`; watermark helper `831fb1b2f862dbb427f662f57e050079659436603d6aea65118abf5fa2a7a882`. Preprocess, logger, and watermark hashes matched the worktree. Encoder drift is the intended S98 change only; its pre-deployment live hash matched the previously recorded S97 hash.

### Worktree fix and proof

Added `skills/vta-memory/scripts/retain-unrewarded-signal.py`. It appends bytes from stdin or an input file verbatim to the supplied store; it does not parse content or make a reward/verdict decision. Updated `encode-pipeline.sh` to read each signal row as bytes and pass the original row bytes to this helper only at the existing `not rewards` branch. The retained append-only queue is `memory/vta-unrewarded-signals.jsonl`. The encoder's existing scoring behavior and `pending-rewards.json` writes are unchanged. No job body was edited.

Scratch proof used only synthetic source bytes: `{"id":"s98-synthetic-only","timestamp":"2026-12-08T00:00:00Z","role":"user","text":"SYNTHETIC ONLY: Ω exact spaces  "}\r\n`. Source SHA-256 and preserved SHA-256 both equal `b28e9bc09bf1107177703b40e3647478faaecfeb6152a0663925b3e8039bc0ff`; byte equality passed. Empty input created no store. `bash -n encode-pipeline.sh` and Python `py_compile` passed locally.

### Deployment

Identity check passed before drift reads and deployment: `ssh juno-admin hostname` returned exactly `htch-runtime`. Deployed encoder SHA-256: `f89b17ca6717d7862198497e704a41989cf5c629a051a2becef67c4927fc1e38`. Deployed helper SHA-256: `383e39b975d36b283071359c613cfea7b02c31358b60ebc66b7a1bfeaf334b6a`. Post-deploy identity check again returned exactly `htch-runtime`. Remote `bash -n`, helper `py_compile` with cache under `/tmp`, helper `--help`, and empty-input/no-store checks passed. Temporary remote scratch and any pycache artifacts were removed. Pending and judged files were not written. No live no-reward source entry was used or fabricated.

### Exact step-7b patch for main chat

The encoder now stages no-reward rows at `/home/hatch/.juno-brain/workspace/memory/vta-unrewarded-signals.jsonl`. Add this block before step 7b judges entries. Apply the existing judged-ID/F-C12 dedupe to both lists. Judge each queue row's `text` value with the same judgment path used for pending entries, without requiring or consulting `detected_rewards`. For S97 rejected-input preservation, set `ENTRY_TEXT` to the exact `text` value from the row actually judged, whether it came from pending or this queue. Do not trim, normalize, reconstruct, or append a newline. Keep the queue append-only; the judged ledger prevents already judged ids from being judged again.

```text
S98 UNREWARDED SOURCE INPUTS: In addition to `pending-rewards.json` entries, read each JSONL object from `/home/hatch/.juno-brain/workspace/memory/vta-unrewarded-signals.jsonl`. These are exact source rows retained byte-for-byte by the encoder when its rule detector found no reward. Apply the existing F-C12 judged-id dedupe to these rows. For each unjudged row, pass its `text` value to the same semantic judgment step used for pending entries; do not require, rank, or filter on `detected_rewards` or any reward hint. When recording this row's verdict, use its original `id`. For a rejected verdict, S97 preservation must take `ENTRY_TEXT` from this exact row's `text` value, unchanged. Leave the source queue append-only; never rewrite or truncate it. The judged ledger is the dedupe authority.
```

The stream did not edit or execute the helm-drain body. Until main chat applies this block, retained no-reward rows are staged but not yet reachable by the live judge. VTA-LOG remains **0** until a REAL rejected input is preserved through the live path. No scoring, training, checkpoint production, tier-rule adoption/application, eligibility change, founding-diet decision, signing, or birth step occurred.

### Out log

Task summary: finding is **gap**. A no-reward row was omitted from pending and then passed by the advanced watermark, with no other live consumer found. Worktree and live scripts changed: encoder plus byte-only helper. Scratch proof SHA-256 source/preserved: `b28e9bc09bf1107177703b40e3647478faaecfeb6152a0663925b3e8039bc0ff`; equality true; empty input wrote nothing. Deployment evidence: encoder `f89b17ca6717d7862198497e704a41989cf5c629a051a2becef67c4927fc1e38`; helper `383e39b975d36b283071359c613cfea7b02c31358b60ebc66b7a1bfeaf334b6a`; remote syntax/help/empty checks passed. Initial guarded GitHub publication: commit `a10cc76689fa2038d1106adeb1c1d90cb0b774b8`, tree `086823b58f96510ffb477e222e05924b8a298c59`, base head `0898dc92a0ce9fd84288a33e22baa8ca65aaec9e`, base tree `fd87fce897e345e21aa1bf6e6fe3f7010140a7c5`, expected-head guard matched, `force=false`; receipt blob `9ea6e0464c80300c8a158e8a5e3b4cb8a7f6ff58`, map blob `7e2fad275ceecdcfa13dac7f83cc9dad7278abec`. Fetch-back matched blob SHAs and LF bytes. Remaining open: main chat must apply the exact step-7b patch above; then a real rejected input must pass through the live path. VTA-LOG remains **0**.

EXITCODE=0 (byte-only retention implemented, scratch-proved, deployed; drain-body patch remains for main chat)
END=2026-12-08
