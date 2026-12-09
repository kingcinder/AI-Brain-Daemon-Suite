# E1 remote replica re-sync and T10 re-run — 2026-12-09, 818 records

## Live measurement

Identity guard: `ssh juno-admin hostname` returned exactly `htch-runtime`. Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl`. Live head measured at 818 records, the requested target; no later movement was observed in this measurement.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 818 | 274,144 | `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2` | `594c4509c65790fa44bcf034e87255498676c20a` | `9a17ab93163be940e84f03f8cacdce6c5fee822f720fbd5a276bc66ac1f919d9` |

The four records since the 814 head are routine daemon round `round_20261209T122917Z`: `barrier_probe`, `round_started`, `barrier_probe_stage`, and `round_completed` with conservation `OK`. The first new entry chains from `773b97ed2b354bde8937e9e4c917682a1c5cca16c09510bacf1909af96ba3b1a`. No admission occurred. The live ledger was never written.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit / verification source |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` | 818 | 274,144 | `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2` | `594c4509c65790fa44bcf034e87255498676c20a` | Read-only SSH measurement after identity guard |
| Juno off-machine `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 818 | 274,144 | `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2` | `594c4509c65790fa44bcf034e87255498676c20a` | Re-copied from live; independently measured over SSH |
| Juno versioned-remote `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 818 | 274,144 | `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2` | `594c4509c65790fa44bcf034e87255498676c20a` | Re-copied from live; independently measured over SSH |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 814 | 272,796 | `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7` | Not measured | One read-only `ssh vps` `wc -l -c` and `sha256sum` read-back; stale at the 814 head. VM-side re-sync to 818 is owed to main chat. No VPS write attempted. |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 818 | 274,144 | `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2` | `594c4509c65790fa44bcf034e87255498676c20a` | Fetch-back from `main`; SHA-256 computed over fetched base64-decoded bytes; commit `f5949e264116154714390d58b69997ed2e7a9c09` |

The off-machine mirror was pulled by SFTP (`scp -s juno-admin`) to `womb-ledger-818-pulled.jsonl`. It measured 274,144 bytes, SHA-256 `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2`, and Git blob `594c4509c65790fa44bcf034e87255498676c20a`. The GitHub `create_blob` result matched expected blob `594c4509c65790fa44bcf034e87255498676c20a` before any commit was created.

GitHub `kingcinder/womb-ledger:main` was freshly resolved at `ded61bf080e18a920c2e3c0953e32f97d6a69bf3`. Commit `f5949e264116154714390d58b69997ed2e7a9c09` used that fresh head as parent; `main` moved with expected head `ded61bf080e18a920c2e3c0953e32f97d6a69bf3`, `force=false`. Fetch-back returned blob `594c4509c65790fa44bcf034e87255498676c20a`; fetched bytes measured 274,144 bytes, SHA-256 `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2`, and 818 LF records.

The VPS remains at 814. The VM-side VPS re-sync to 818 is owed to main chat. E1 is **not closed at 818** until the VPS also verifies byte-identical.

## T10 divergence-refusal re-run

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch-only files under `%TEMP%/womb-t10-818-s119`; live ledger and replicas remained read-only.

1. Matching 818-record scratch copies were accepted (`ok: true`); all heads were `9a17ab93163be940e84f03f8cacdce6c5fee822f720fbd5a276bc66ac1f919d9`.
2. Valid 814-record prefix was refused with `ledger_head_diverged`; prefix head was `773b97ed2b354bde8937e9e4c917682a1c5cca16c09510bacf1909af96ba3b1a`. It was not accepted against the 818-record scratch ledger.
3. One-entry fork was refused with `ledger_head_diverged`; fork head was `42a3639ae6a7bf5a0794e807fa6d0b243ecb289617c192ac519c6a10ef4a1003`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.07s`.

**T10 PASS at 818. E1 remains open: VPS is stale at 814, so all four replicas are not byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

## Task summary

- Live head: 818 records / 274,144 bytes / SHA-256 `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2`; blob `594c4509c65790fa44bcf034e87255498676c20a`; chain head `9a17ab93163be940e84f03f8cacdce6c5fee822f720fbd5a276bc66ac1f919d9`.
- Live ledger, both Juno mirrors, and GitHub fetch-back verify at 818 with matching bytes, SHA-256, and blob.
- VPS read-back source: one read-only `ssh vps` command. Result: 814 records / 272,796 bytes / SHA-256 `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7`; stale. VM-side sync to 818 owed to main chat.
- GitHub `create_blob` returned `594c4509c65790fa44bcf034e87255498676c20a`, expected same. `kingcinder/womb-ledger:main` before `ded61bf080e18a920c2e3c0953e32f97d6a69bf3`; after `f5949e264116154714390d58b69997ed2e7a9c09`. Fetch-back SHA-256 `2ce6d32770e4bd751d10a838eccaf2a81a23ee342e506387199dfd89b4e270e2`, 818 records.
- T10: matching copies accepted; valid 814 prefix and one-entry fork refused with `ledger_head_diverged`; regression 1/1 passed.
- Receipt and map were published to AI-Brain-Daemon-Suite branch `stream/2026-12-08-s2-e1-sync`; publication commits recorded in the task output.
- E1 is **not closed at 818**. Main chat must complete VM-side VPS re-sync and verify byte-identical 818 bytes before E1 closes.
