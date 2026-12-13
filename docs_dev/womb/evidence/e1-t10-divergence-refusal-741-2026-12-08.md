# E1/T10 divergence-refusal re-run — 2026-12-08

## Scope and base

Re-ran the S54 T10 drill procedure against the fresh live Womb ledger head. Worktree is `stream/2026-12-08-s2-e1-sync` at local base `f53ba31146d9006c5b7ab2a91bd6203232f92f58`; the tree was clean before this receipt and map edit. All drill mutations were confined to `%TEMP%\womb-t10-741-20261208`. Live ledger and all live replicas remained read-only. No birth step ran.

## Step 0: live measurement

Read `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` via `ssh juno` using its absolute path. Commands returned real file measurements:

```text
242730 2026-12-08 20:29:28.621674305 +0000
   741 242730 /home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl
1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705  /home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl
```

Measured head: **741 records / 242,730 bytes / SHA-256 `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`**, mtime `2026-12-08 20:29:28.621674305 +0000`. Fetched scratch base matched these bytes. Full chain validation passed through final entry hash `bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63`.

## Replica verification

All four replicas matched the live source by record count, byte count, and SHA-256. Each SSH invocation used the listed absolute path and returned a real `wc`/`sha256sum` file result.

| Replica | Path and read route | Records | Bytes | SHA-256 | Match |
| --- | --- | ---: | ---: | --- | --- |
| Juno off-machine | `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` via `ssh juno` | 741 | 242,730 | `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705` | yes |
| Juno versioned-remote | `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` via `ssh juno` | 741 | 242,730 | `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705` | yes |
| VPS | `/home/ubuntu/womb-ledger/womb-ledger.jsonl` via `ssh vps` | 741 | 242,730 | `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705` | yes |
| GitHub private replica | `kingcinder/womb-ledger`, `main`, `womb-ledger.jsonl`; GitHub MCP only | 741 LF records | 242,730 | `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705` | yes |

GitHub branch lookup returned `main` at commit `b8a694f9fd46bdc349ac39b0aa0037f24b90a9b7`. Branch-ref file fetch returned blob `9360c79b714a050c98a29a7bead503a60dbe5d1b`. Fetched bytes contain 741 LF records and zero CR bytes; normalized content is 242,730 bytes with the live SHA-256 above. The Git blob SHA is recorded separately and was not compared to the content SHA-256.

Verbatim SSH outputs:

```text
   741 242730 /home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl
1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705  /home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl
   741 242730 /home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl
1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705  /home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl
   741 242730 /home/ubuntu/womb-ledger/womb-ledger.jsonl
1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705  /home/ubuntu/womb-ledger/womb-ledger.jsonl
```

## Drill results

Controls were `skills/womb-memory/scripts/womb_ledger.py::reconcile`; the exact requested regression was `skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence`. Scratch replicas used the local `skills/womb-memory/bar-registry.json`, identity version 2, SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`.

1. **Matching scratch replicas accepted.** Scratch `local`, `off_machine`, and `versioned_remote` ledgers used the fetched 741-record bytes; each replica got the local bar registry. Verbatim outcome:

   ```json
   {"check": "womb_ledger_chain_integrity", "ok": true, "observed": {"local": {"ledger_head": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "off_machine": {"ledger_head": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "versioned_remote": {"ledger_head": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}}, "findings": []}
   ```

2. **Valid 737-record prefix refused.** Replaced only scratch `off_machine/womb-ledger.jsonl` with the first 737 LF records from fetched live bytes. Prefix measured 241,382 bytes and SHA-256 `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`; `womb_ledger.read(..., require_chain=True)` accepted 737 records with head `02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203`. Verbatim reconciliation outcome:

   ```json
   {"check": "womb_ledger_chain_integrity", "ok": false, "observed": {"local": {"ledger_head": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "off_machine": {"ledger_head": "02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "versioned_remote": {"ledger_head": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}}, "findings": [{"location": "off_machine", "reason": "ledger_head_diverged", "local": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "observed": "02c4b1bc478098c59c15980baa9468a808b0a0c1c34684203"}]}
   ```

3. **Valid one-entry scratch fork refused.** Restored scratch `off_machine` to the 741-record bytes, then appended `[{'action':'t10_scratch_divergence_control'}]`. The 742-record fork passed chain validation with head `c1e8c6fb470bc266025c108289f65e6338fd46583c31490be6f1294d7874f4a2`. Verbatim reconciliation outcome:

   ```json
   {"check": "womb_ledger_chain_integrity", "ok": false, "observed": {"local": {"ledger_head": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "off_machine": {"ledger_head": "c1e8c6fb470bc266025c108289f65e6338fd46583c31490be6f1294d7874f4a2", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}, "versioned_remote": {"ledger_head": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "bar_registry": {"version": 2, "sha256": "12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127"}}}, "findings": [{"location": "off_machine", "reason": "ledger_head_diverged", "local": "bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63", "observed": "c1e8c6fb470bc266025c108289f65e6338fd46583c31490be6f1294d7874f4a2"}]}
   ```

4. **Regression test.** Ran the same test S54 named:

   ```text
   .                                                                        [100%]
   1 passed in 0.09s
   ```

## Verdict

**T10 PASS** against freshly measured 741-record head. Matching scratch replicas were accepted; the valid 737-record prefix and valid one-entry fork were refused with `ledger_head_diverged`; regression passed 1/1. All live ledger and replica files remained read-only. No birth step ran. E1 remains closed at 741. If the live head advances after this measurement, a resync to that new head is owed; that resync is outside this drill.
