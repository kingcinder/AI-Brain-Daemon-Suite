# E1/T10 divergence-refusal re-run — 2026-12-08

## Scope

Re-ran the S54 T10 procedure at the fresh 745-record Womb ledger head. Local branch: `stream/2026-12-08-s2-e1-sync`. The drill used scratch files under `C:\Users\cody\AppData\Local\Temp\womb-t10-745-20261208`. It did not write the live ledger or any replica. No birth step ran.

## Step 1: S75 stream publication resolution

The prior S75 follow-up recorded a guarded publication failure at `2026-12-08T21:54:47Z`: `GithubGraphQLAPIError: Something went wrong`. That attempt used stale expected head `aeb30927b4ef28b337faf4a6c929ae062626edd7`; the remote branch then showed `10e845c6d2c3aeeee8a9deef036960e69c339e7f`.

Fresh GitHub MCP branch-name lookup found `stream/2026-12-08-s2-e1-sync`; fresh ref lookup returned expected head `10e845c6d2c3aeeee8a9deef036960e69c339e7f`. Published the S75 follow-up and acceptance map from local commits `54b6b86` and `d3eaa67` by creating a commit on that fresh head and calling `update_ref` with `expected_sha=10e845c6d2c3aeeee8a9deef036960e69c339e7f`, `force=false`. MCP returned `success: true`; published commit: `16f761cd3c46fb940305dae8d38f0a07bdb134c4`.

Branch-ref fetch-back returned follow-up blob `62dcfceff399a1481a0f5898a353b673013e9f07` and map blob `964bb0f33b04502754fe45661763e3ff4d9bb15d`. Each fetched file matched its local file after LF normalization: follow-up 4,533 characters; map 20,044 characters. Blob SHAs are recorded separately from content digests.

After publication, fetching `docs_dev/womb/evidence/e1-remote-replicas-745-2026-12-08.md` by the stream branch ref returned GitHub API 404 `Not Found`. S73's receipt is therefore observed absent from the published branch. Its absence remains recorded; it was not recreated.

## Step 0: fresh live measurement

Read only through `ssh juno`, using absolute path `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`:

```text
   745 244078 /home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl
0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6  /home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl
2026-12-08 21:29:33.324489070 +0000
```

The final entry returned by `tail -n 1` has `entry_hash` `e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3`. Measured head: **745 records / 244,078 bytes / SHA-256 `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6`**. Head had not advanced past 745 at measurement. If it advances later, a resync to the new head is owed outside this drill.

## Four-replica verification

All replicas matched the measured live file by count, bytes, and SHA-256.

| Replica | Route and absolute path | Records | Bytes | SHA-256 | Match |
| --- | --- | ---: | ---: | --- | --- |
| Juno off-machine | `ssh juno` — `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 745 | 244,078 | `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6` | yes |
| Juno versioned-remote | `ssh juno` — `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 745 | 244,078 | `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6` | yes |
| VPS | `ssh vps` — `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 745 | 244,078 | `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6` | yes |
| GitHub private replica | MCP branch lookup `main`, then `womb-ledger.jsonl` by ref `main` in `kingcinder/womb-ledger` | 745 LF records | 244,078 | `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6` | yes |

The GitHub `main` ref resolved to commit `0d7dcd6c2a1684e991cecb7f70f1791350c8d266`; file fetch returned blob `df6047f5dc87636b74d8e679b334b8f70a18d4c2`. The fetched GitHub text and live text from `ssh juno cat` matched byte-for-byte after LF normalization. Git blob SHA is not compared to the ledger SHA-256.

Verbatim SSH replica listings:

```text
   745 244078 /home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl
0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6  /home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl
   745 244078 /home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl
0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6  /home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl
   745 244078 /home/ubuntu/womb-ledger/womb-ledger.jsonl
0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6  /home/ubuntu/womb-ledger/womb-ledger.jsonl
```

## Drill results

Controls: `skills/womb-memory/scripts/womb_ledger.py::reconcile`. The local registry used for both scratch replicas was `skills/womb-memory/bar-registry.json`, version 2, SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`.

1. **Matching scratch replicas accepted.** Scratch local, off-machine, and versioned-remote ledgers used the 745-record live bytes. Verbatim reconciler output:

   ```json
   {"check": "womb_ledger_chain_integrity", "ok": true, "observed": {"local": {"ledger_head": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "off_machine": {"ledger_head": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "versioned_remote": {"ledger_head": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}}, "findings": []}
   ```

2. **Valid 741-record prefix refused.** Scratch `off_machine/womb-ledger.jsonl` used the first 741 LF records. Prefix measured 242,730 bytes, SHA-256 `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`; chain validation accepted 741 records with head `bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63`. Verbatim reconciler output:

   ```json
   {"check": "womb_ledger_chain_integrity", "ok": false, "observed": {"local": {"ledger_head": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "off_machine": {"ledger_head": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "versioned_remote": {"ledger_head": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}}, "findings": [{"location": "off_machine", "reason": "ledger_head_diverged", "local": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "observed": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63"}]}
   ```

3. **Valid one-entry scratch fork refused.** Restored scratch off-machine to the 745-record live bytes, then appended `[{"action":"t10_scratch_divergence_control"}]`. Chain validation accepted the 746-record fork with head `0e99aae825b6de00251037bf0dd4016332de9dd7f677694319240349b99e5fc7`. Verbatim reconciler output:

   ```json
   {"check": "womb_ledger_chain_integrity", "ok": false, "observed": {"local": {"ledger_head": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "off_machine": {"ledger_head": "0e99aae825b6de00251037bf0dd4016332de9dd7f677694319240349b99e5fc7", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "versioned_remote": {"ledger_head": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}}, "findings": [{"location": "off_machine", "reason": "ledger_head_diverged", "local": "e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3", "observed": "0e99aae825b6de00251037bf0dd4016332de9dd7f677694319240349b99e5fc7"}]}
   ```

4. **Regression.** Ran `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence`:

   ```text
   .                                                                        [100%]
   1 passed in 0.06s
   ```

## Verdict

**T10 PASS at 745.** Matching scratch replicas were accepted; the valid 741-record prefix and valid one-entry fork were refused with `ledger_head_diverged`; regression passed 1/1. All live ledger and replica files remained read-only. E1 replicas matched at measurement. No birth step ran.

