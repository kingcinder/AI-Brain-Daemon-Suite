# E1 remote replica re-sync and T10 re-run — 2026-12-09, 814 records

## Live measurement

Identity guard: `ssh atlas-admin hostname` returned exactly `htch-runtime`. Read-only source: `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl`. The measured head stayed at the requested 814-record target.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 814 | 272,796 | `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7` | `53d43fd4fd2ca39f951a0a67d834aece204353e6` | `773b97ed2b354bde8937e9e4c917682a1c5cca16c09510bacf1909af96ba3b1a` |

The four records after the S117 head are routine daemon round `round_20261209T112913Z` entries (`barrier_probe`, `round_started`, `barrier_probe_stage`, `round_completed`) with conservation `OK`. The first new entry chains from S117's 810 head `9b009ba59b9162d29ebd432c91c1dc33078ce0e31b6320d840aca0ebb79c6f36`. No admission occurred. The live ledger was never written.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit / source |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl` | 814 | 272,796 | `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7` | `53d43fd4fd2ca39f951a0a67d834aece204353e6` | Read-only SSH measurement after identity guard |
| Atlas off-machine `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 814 | 272,796 | `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7` | `53d43fd4fd2ca39f951a0a67d834aece204353e6` | Re-copied from live and measured over SSH |
| Atlas versioned-remote `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 814 | 272,796 | `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7` | `53d43fd4fd2ca39f951a0a67d834aece204353e6` | Re-copied from live and measured over SSH |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 810 | 271,448 | `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1` | Not measured | One read-only `ssh vps` `wc -l -c` and `sha256sum` read-back; stale at S117's 810 head. VM-side re-sync to 814 is owed to main chat. No VPS write attempted. |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 814 | 272,796 | `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7` | `53d43fd4fd2ca39f951a0a67d834aece204353e6` | Fetch-back from `main`, base64-decoded bytes; commit `ded61bf080e18a920c2e3c0953e32f97d6a69bf3` |

The two Atlas mirrors were re-copied from the live ledger and independently measured. SFTP transfer via `scp -s atlas-admin` pulled the off-machine mirror to `womb-ledger-814-pulled.jsonl`; local checks measured 272,796 bytes, SHA-256 `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7`, and blob `53d43fd4fd2ca39f951a0a67d834aece204353e6`.

GitHub `kingcinder/womb-ledger:main` was freshly resolved at `67531f067381c8e2635e91cbcb65e97e1187d3d6`, tree `09e8e9909c8606594e65628ce4160c8495fdfad6`. `create_blob` returned `53d43fd4fd2ca39f951a0a67d834aece204353e6`, matching expected before commit creation. Commit `ded61bf080e18a920c2e3c0953e32f97d6a69bf3` used the fresh head as parent; `main` moved with expected head `67531f067381c8e2635e91cbcb65e97e1187d3d6`, `force=false`. Fetch-back returned blob `53d43fd4fd2ca39f951a0a67d834aece204353e6`; SHA-256 was computed over fetched base64-decoded bytes and verified at `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7`, 272,796 bytes, 814 LF records.

The VPS remains at 810. The VM-side VPS re-sync to 814 is owed to main chat. E1 remains open until all four replicas verify byte-identical at 814.

## T10 divergence-refusal re-run

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch-only files under `%TEMP%/womb-t10-814-s118`; live ledger and replicas remained read-only.

1. Matching 814-record scratch copies were accepted (`ok: true`); all heads were `773b97ed2b354bde8937e9e4c917682a1c5cca16c09510bacf1909af96ba3b1a`.
2. Valid 810-record prefix was refused with `ledger_head_diverged`; prefix head was `9b009ba59b9162d29ebd432c91c1dc33078ce0e31b6320d840aca0ebb79c6f36`. It was not accepted against the 814-record local scratch ledger.
3. One-entry fork was refused with `ledger_head_diverged`; fork head was `f99ebc67747101ca9f2f4a34ed10556ed519a012e18397d50fc06ff626c85a92`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.08s`.

**T10 PASS at 814. E1 remains open: VPS is stale at 810, so all four replicas are not byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

## Task summary

- Live head measured: 814 records / 272,796 bytes / SHA-256 `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7`; blob `53d43fd4fd2ca39f951a0a67d834aece204353e6`; chain head `773b97ed2b354bde8937e9e4c917682a1c5cca16c09510bacf1909af96ba3b1a`.
- Live ledger and both Atlas mirrors verify at 814 with matching bytes, SHA-256, and blob hash.
- VPS read-back source: one read-only `ssh vps` command. Result: 810 records / 271,448 bytes / SHA-256 `f815c63a7440b151a89ea5ec845e9969a1725d826d28798e9e6d917673c0d3d1`; stale. VM-side sync owed to main chat.
- GitHub ledger: blob SHA returned `53d43fd4fd2ca39f951a0a67d834aece204353e6`, expected same. `main` before `67531f067381c8e2635e91cbcb65e97e1187d3d6`; after `ded61bf080e18a920c2e3c0953e32f97d6a69bf3`. Fetch-back SHA-256 `6b5e96eab19687fb57bcd6facf04824cd0f5c7e604366949b4063f8ecb8ff5b7`, 814 records.
- T10: matching copies accepted; valid 810 prefix and one-entry fork refused with `ledger_head_diverged`; regression 1/1 passed.
- E1 is **not closed at 814**. Main chat must complete VM-side VPS re-sync and verify byte-identical 814 bytes before E1 closes.
- Receipt and acceptance map publication commits are listed in the stream task summary.

