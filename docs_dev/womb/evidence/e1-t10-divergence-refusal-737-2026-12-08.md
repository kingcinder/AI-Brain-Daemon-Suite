# E1/T10 divergence-refusal re-run — 2026-12-08

## Scope and base

Re-ran the S28 T10 procedure against the current Womb ledger head. Worktree was `stream/2026-12-08-s2-e1-sync` at `7b650d9f58f586cdf09e63a7d3b940828149f982`; it was clean before this receipt and map edit. All reconciler inputs and mutations were under `%TEMP%\womb-t10-737-7200b40e96ce4f869455cc335c711517`. Live ledger and all live replicas remained read-only. No birth step ran.

Fresh read-only SSH measurement of `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` via `ssh juno`: 737 records, 241,382 bytes, SHA-256 `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`. `wc -l -c` and `sha256sum` produced these values. The fetched base in scratch measured the same 737 LF records, 241,382 bytes, and SHA-256.

## Step 0: replica verification

All four replicas matched the live file by record count, byte count, and SHA-256:

| Replica | Read path | Records | Bytes | SHA-256 | Match |
| --- | --- | ---: | ---: | --- | --- |
| Juno off-machine | `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` via `ssh juno` | 737 | 241,382 | `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | yes |
| Juno versioned-remote | `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` via `ssh juno` | 737 | 241,382 | `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | yes |
| VPS | `/home/ubuntu/womb-ledger/womb-ledger.jsonl` via `ssh vps` | 737 | 241,382 | `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | yes |
| GitHub private replica | `kingcinder/womb-ledger`, `main`, `womb-ledger.jsonl` | 737 LF records | 241,382 | `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | yes |

GitHub branch-name lookup returned `main`. Fresh branch-ref fetch returned commit `266d03d49faacb229ef2e6bd4e2c041ce5bb8df6`. Branch-ref file fetch returned blob `a3fb405886190ab506fd1edf39d302796836e0e9`; decoded payload measured 737 LF records / 241,382 bytes and the SHA-256 above. The raw Git blob SHA is recorded separately and was not compared to the content SHA-256.

## Drill results

The controls were `skills/womb-memory/scripts/womb_ledger.py::reconcile`; the named regression was `skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence`. Registry files copied to scratch replicas were the local `skills/womb-memory/bar-registry.json`, identity version 2, SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`.

1. **Matching replicas accepted.** Scratch local, `off_machine`, and `versioned_remote` ledgers used the fetched 737-record base; each scratch replica received the local bar registry. Verbatim result:

   ```json
   {"findings":[],"observed":{"local":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"02c4b1bc478098c59c15980ca461ced2806c30baa9468a808b0a0c1c34684203"},"off_machine":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203"},"versioned_remote":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203"}},"ok":true}
   ```

2. **Stale 732-record copy refused.** Replaced only scratch `off_machine/womb-ledger.jsonl` with the first 732 LF records from fetched current bytes. Prefix measured 239,323 bytes and SHA-256 `908dfcbc4f9958cca3ae56b9e94eb49912cac289a2514952ce366720609a8bbc`; `womb_ledger.read(..., require_chain=True)` accepted all 732 records with head `a9a98fe8fda507e1ba8eb9e33cffcb0da7e83aa12c9b84379c6e1bcc995b1880`. Verbatim reconciliation result:

   ```json
   {"findings":[{"local":"02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203","location":"off_machine","observed":"a9a98fe8fda507e1ba8eb9e33cffcb0da7e83aa12c9b84379c6e1bcc995b1880","reason":"ledger_head_diverged"}],"observed":{"local":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203"},"off_machine":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"a9a98fe8fda507e1ba8eb9e33cffcb0da7e83aa12c9b84379c6e1bcc995b1880"},"versioned_remote":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203"}},"ok":false}
   ```

3. **Valid one-entry divergence refused.** Restored scratch `off_machine` to current bytes, then ran `womb_ledger.append` with `[{"action":"t10_scratch_divergence_control"}]`. `womb_ledger.read(..., require_chain=True)` accepted the 738-record fork with head `2676eae3400ac1f0584cde0fcb8d36c0a2f18df8468b11290af0e5d367f98fed`. Verbatim reconciliation result:

   ```json
   {"findings":[{"local":"02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203","location":"off_machine","observed":"2676eae3400ac1f0584cde0fcb8d36c0a2f18df8468b11290af0e5d367f98fed","reason":"ledger_head_diverged"}],"observed":{"local":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203"},"off_machine":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"2676eae3400ac1f0584cde0fcb8d36c0a2f18df8468b11290af0e5d367f98fed"},"versioned_remote":{"bar_registry":{"sha256":"12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127","version":2},"ledger_head":"02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203"}},"ok":false}
   ```

4. **Regression test.** Ran `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence`. Verbatim output:

   ```text
   .                                                                        [100%]
   1 passed in 0.09s
   ```

## Verdict

**T10 PASS** against the freshly measured 737-record head: matching scratch replicas accepted; valid stale prefix and valid one-entry fork refused with `ledger_head_diverged`; requested regression passed 1/1. No live ledger or live replica was mutated. No birth step ran.
