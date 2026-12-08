# A5 VTA-LOG rejection fixture search — 2026-12-08

## Result

VTA-LOG remains **0**. The live harness contains genuine VTA rejection event records, but none preserves the rejected input text or a source identifier. No fixture was created and no driver replay was run. A replay without the original input would fabricate the condition this check is meant to observe.

The local acceptance map is unchanged. VTA-LOG's existing two-part bar remains: “one append per encoded moment; boilerplate rejection appends nothing.” The positive half remains the S45 scratch result; this stream did not repeat it.

## Live rejection evidence

Read-only SSH access through `juno` succeeded as `uid=1000(juno)`. The exact live rejection ledger is:

- Path: `/home/hatch/.juno-brain/workspace/memory/vta-judged.jsonl`
- SHA-256: `981c32770577f84b2c29a31eb265a3c9b5231c341539579447bf868b418f45c9`
- Lines 78–88 contain 11 records with `verdict: "rejected"`.
- Lines 80–88 state `no-id entry, work directive not a reward moment; cannot be ledgered, may re-dump`.
- Latest timestamp: `2026-12-08T03:45:45.031398+00:00` (line 88). Earlier timestamps are `2026-12-05T15:44:33Z`, `2026-12-06T03:58:25.751882Z`, `2026-12-06T09:58:11.835845+00:00`, `2026-12-06T12:59:06.800966+00:00`, `2026-12-06T18:48:40.955026+00:00`, `2026-12-06T22:05:37.315965+00:00`, `2026-12-07T00:45:53.354171+00:00`, `2026-12-07T09:46:27.553773+00:00`, `2026-12-07T18:46:41.506832+00:00`, and `2026-12-07T21:56:02.594664+00:00`.

These are real rejection outcomes, not usable rejection inputs: each has an empty `id`, and no record contains the rejected text or an input-file pointer. The ledger hash binds the observed records, not the missing payload.

## Instrument behavior

The local driver `skills/womb-memory/scripts/a5-drivers/driver_vta_log.py` delegates to `driver_support.main("VTA-LOG")`. Its VTA-LOG branch currently invokes `skills/vta-memory/scripts/log-reward.sh --type accomplishment --source scratch-fixture --intensity 0.5`, then checks for exactly one line in scratch `memory/reward-log.jsonl`.

The live `log-reward.sh` has no boilerplate or semantic rejection test. With a reward-state file and nonempty `--type` and `--source`, it updates reward state and appends the entry to `memory/reward-log.jsonl`. Missing required arguments or missing state cause an error, not a boilerplate rejection.

The live `encode-pipeline.sh` has an upstream keyword filter: `score_reward(text)` returns no detected categories for nonmatching text; `if not rewards` increments `skipped`, and the run later reports `Skipped (no clear reward)`. It does not call `log-reward.sh` for skipped signals. The later Juno judgment ledger retains only the empty-ID rejection and timestamp, not the source text. Therefore neither a rejected input nor an observed unchanged reward-log count can be replayed from the surviving record.

## Search inventory

All live reads used absolute `/home/hatch/.juno-brain/workspace/...` paths. No live files were written.

1. `ssh juno 'id; ls -ld /home/hatch/.juno-brain/workspace /home/hatch/.juno-brain/workspace/memory /home/hatch/.juno-brain/workspace/skills/vta-memory /home/hatch/.juno-brain/workspace/skills/acc-error-memory; find /home/hatch/.juno-brain/workspace -type f \( -iname "*vta*" -o -iname "*reward*" -o -iname "*reject*" -o -iname "*error*" -o -iname "*acc*" \) -print'` — traversal succeeded; found VTA/ACC scripts and memory state, including `reward-log.jsonl`, `reward-signals.jsonl`, `reward-state.json`, `pending-rewards.json`, `vta-judged.jsonl`, ACC state, and error records.
2. Read live `skills/vta-memory/scripts/log-reward.sh`, `preprocess-rewards.sh`, `encode-pipeline.sh`, `prompts/encode-rewards.md`, `skills/acc-error-memory/scripts/log-error.sh`, and the VTA/ACC state summaries `VTA_STATE.md` and `ACC_STATE.md`. The writer and rejection conditions are described above.
3. Searched VTA and ACC code, `bin/helm-keeper`, and `core/gate` for `reject`, `boilerplate`, `ignore`, `skip`, `duplicate`, `invalid`, `no clear reward`, `verdict`, and `log-reward.sh`. The VTA relevant rule paths were `encode-pipeline.sh`'s `if not rewards` and the `vta-judged.jsonl` append/read path; no raw rejected payload writer or archive was identified.
4. Searched live memory, `transcripts/corpus`, `memory/juno-results`, and `memory/llm-results` for `VTA rejected`, `VTA: ... rejected`, `boilerplate rejected`, `no-id entry, work directive not a reward moment`, and `verdict: rejected`. Results included VTA rejection summaries in the transcript, the ledger entries above, and repeated derived Womb copies of those summaries. No matching raw rejected VTA payload or judgment response appeared in the results directories.
5. Read `pending-rewards.json` (empty `pending` list) and inspected the live error/ACC records: `unjudged-errors.json`, `calibration-errors.json`, `errors-screening-state.json`, `acc-state.json`, `acc-errors-run.log`, and `acc-conflicts-run.log`. They contained no linked VTA rejection input.
6. Read the single transcript corpus file `/home/hatch/.juno-brain/workspace/transcripts/corpus/juno-conversation.jsonl` (12,733 parseable rows) and checked the rejection timestamps against it. The timestamps did not identify the rejected source payload. The transcript does contain assistant-authored VTA rejection summaries; these are reports of outcomes, not the input fixture.
7. Read `reward-signals.jsonl` and checked 640 source signals timestamped from `2026-12-07T18:00:00Z` through `2026-12-08T05:00:00Z`, the interval containing the latest ledger rejection time. The records had empty IDs and no stable link from any individual signal to the empty-ID ledger rejection. No source was selected by guess.
8. Captured SHA-256 values for the principal searched state files:
   - `/home/hatch/.juno-brain/workspace/memory/reward-signals.jsonl`: `b34d0fb4959ab1263972959ee205e67079689a4222e6bcb9939fabc48f6e3da9`
   - `/home/hatch/.juno-brain/workspace/memory/pending-rewards.json`: `850cf0ab9013fae781d482a5a9812bfccc72703f7a74b6b8dfb421316dab83bd`
   - `/home/hatch/.juno-brain/workspace/transcripts/corpus/juno-conversation.jsonl`: `bfa35fdaaf6943a93fe31b4b6c3cf72f3e80a8962a87c4b5a997b1b5a7f7142b`
   - `/home/hatch/.juno-brain/workspace/memory/acc-state.json`: `abdba945e0597593a05d9ef8cd2ecbbbcca7bfe48e534b1c94a48fe32459e1a7`
   - `/home/hatch/.juno-brain/workspace/memory/acc-errors-run.log`: `39b8d27100e1aaca8cbea8114d9430db9cdaa63c251ec4e72a564510d5302197`
   - `/home/hatch/.juno-brain/workspace/memory/acc-conflicts-run.log`: `5fa62d087c4aaf06592c524341c19a033efa4e1fba762a3a6c10d6f367732fad`
   - `/home/hatch/.juno-brain/workspace/memory/calibration-errors.json`: `43c808febe21c4d285fd7ebab30381bb4661e053893705b2df7c9b40af9f4da2`
   - `/home/hatch/.juno-brain/workspace/memory/unjudged-errors.json`: `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`

## Decision

The harness proves rejection events happened, but does not preserve an exact rejected input that can serve as an owner fixture. No fixture or replay was made. VTA-LOG remains **0** because only the positive append half is evidenced in S45/S50; rejection-with-no-append remains unobserved by this driver.

No score was produced. No live state was changed. No acceptance-map row was changed because the bar did not move. No seed scoring, training, signing, birth step, corpus acquisition, or eligibility decision occurred.

## Completion record

- Searched: live VTA state, rejection ledger, reward inputs, transcript corpus, result directories, and ACC/error records; inspected the live VTA writer and rejection path.
- Found: rejection outcomes at `/home/hatch/.juno-brain/workspace/memory/vta-judged.jsonl`, SHA-256 `981c32770577f84b2c29a31eb265a3c9b5231c341539579447bf868b418f45c9`, latest timestamp `2026-12-08T03:45:45.031398+00:00`; exact rejected source input was absent.
- VTA-LOG bar: **0** — positive append half is prior S45/S50 evidence; rejection-with-no-append was not replayable from preserved input.
- GitHub MCP publication: **not done**. Branch lookup for `stream/2026-12-08-s78-a5-vta` returned no branch/head, so the required expected-head guarded blob/tree/commit sequence could not start. No unguarded file update was used.

