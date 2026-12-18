# E1 remote replica re-sync and T10 re-run — 2026-12-09, 834 records

## Live measurement

Identity guard: `ssh atlas-admin hostname` returned exactly `htch-runtime` before Atlas reads and mirror writes. Read-only source: `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl`. The live head was exactly 834; the S71 stop threshold was not crossed. No live-ledger write occurred.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 834 | 279,536 | `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253` | `c9c61d30936f79d4c5b41811dec71c39ab085f89` | `ebb63b28b83d74de39d012dd0a0fae1d6a900b09a29701e9292941d01a0febce` |

The four records after 830 chain from head `f75ec22d8d4fc02de4755fc1e555ee4818c1674f47aa9bc6dd03474248b69fd4`. They are one routine daemon round, `round_20261209T162919Z`: `barrier_probe`, `round_started`, `barrier_probe_stage`, and `round_completed`. The round completed with `conservation: OK`, `born: 0`, and `still_in_gestation: 1`. No admission occurred.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Verification source / state |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl` | 834 | 279,536 | `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253` | `c9c61d30936f79d4c5b41811dec71c39ab085f89` | Read-only SSH measurement after exact hostname guard. |
| Atlas off-machine mirror `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 834 | 279,536 | `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253` | `c9c61d30936f79d4c5b41811dec71c39ab085f89` | Re-copied from live ledger bytes; independently measured over guarded SSH. |
| Atlas versioned-remote mirror `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 834 | 279,536 | `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253` | `c9c61d30936f79d4c5b41811dec71c39ab085f89` | Re-copied from live ledger bytes; independently measured over guarded SSH. |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 822 | 275,492 | `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2` | Not measured | One read-only `ssh vps` read-back; `wc -lc` and `sha256sum` returned these values. VM-side VPS re-sync to 834 is owed to main chat. No codypc-side VPS write attempted. |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 834 | 279,536 | `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253` | `c9c61d30936f79d4c5b41811dec71c39ab085f89` | Fetched back from `main` as base64. Decoded fetched bytes measured 279,536 bytes, SHA-256 above, and 834 LF records. |

The exact SFTP pull from the off-machine mirror to `womb-ledger-834-pulled.jsonl` measured 279,536 bytes, SHA-256 `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253`, and Git blob `c9c61d30936f79d4c5b41811dec71c39ab085f89`. First `create_blob` attempt used UTF-8 text read through `Get-Content -Raw`; it returned `8845c7d6a90b10011870bdc3e3b0b40ae591c489`, not the expected blob, so no commit was created from it. The one permitted alternate byte-exact path encoded the pulled file's raw bytes with `[IO.File]::ReadAllBytes` and passed base64 content to `create_blob`; returned blob matched expected: `c9c61d30936f79d4c5b41811dec71c39ab085f89`.

GitHub `kingcinder/womb-ledger:main` fresh branch head before sync: `a091edb38ac2602d5516bfcc678212600d1ec132`. Commit `dc054ebb232e4dc4c0cfadbb35cf7b124b722d95` used that fresh head as parent. Ref update used the fresh expected head and `force=false`. Fetch-back from `main` verified blob `c9c61d30936f79d4c5b41811dec71c39ab085f89`, 279,536 bytes, SHA-256 `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253`, and 834 LF records.

## T10 divergence-refusal re-run

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch files under `%TEMP%/womb-t10-834-s125`; live ledger and replicas remained read-only.

1. Matching 834-record scratch copies were accepted (`ok: true`); all heads were `ebb63b28b83d74de39d012dd0a0fae1d6a900b09a29701e9292941d01a0febce`.
2. Valid 830-record prefix was refused with `ledger_head_diverged`; prefix head was `f75ec22d8d4fc02de4755fc1e555ee4818c1674f47aa9bc6dd03474248b69fd4`. It was not accepted against the 834-record scratch ledger.
3. One-entry scratch fork was refused with `ledger_head_diverged`; fork head was `301a694091a083c400ad9b31dfc14f2243ba190d3ad661ed2e1d46bc2e1e797e`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.06s`.

**T10 PASS at 834. E1 remains open: VPS read-back is at 822, so four replicas are not byte-identical. VM-side VPS re-sync to 834 and SHA-256 verification are owed to main chat. E1 closes at 834 only after all four replicas verify byte-identical.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.

## Task summary

- Live head: 834 records / 279,536 bytes / SHA-256 `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253`; blob `c9c61d30936f79d4c5b41811dec71c39ab085f89`; chain head `ebb63b28b83d74de39d012dd0a0fae1d6a900b09a29701e9292941d01a0febce`.
- Live ledger, Atlas off-machine mirror, and Atlas versioned-remote mirror verify byte-identical at 834.
- VPS source: one read-only `ssh vps` read-back. Result: 822 records / 275,492 bytes / SHA-256 `6ecffed988c57543ba35bfa436543069859084c5d1d2b23447385d5fd04ecbf2`; VM-side sync to 834 is owed to main chat. No codypc-side VPS write attempted.
- GitHub blob returned first `8845c7d6a90b10011870bdc3e3b0b40ae591c489` (mismatch, not committed), alternate raw-byte base64 call returned expected `c9c61d30936f79d4c5b41811dec71c39ab085f89`. `main` before `a091edb38ac2602d5516bfcc678212600d1ec132`; after `dc054ebb232e4dc4c0cfadbb35cf7b124b722d95`. Fetch-back SHA-256 `4f104b71ee274a099ef822f57c070cc1ff347bf5ee30663521f5e3ffaedf5253`, 834 records.
- T10 passed: matching copies accepted; valid 830 prefix and one-entry fork refused with `ledger_head_diverged`; regression passed 1/1.
- Map publication commit on `stream/2026-12-08-s2-e1-sync`: `77c589668742bd5fad5bdde360013688f9e07731`. Receipt publication commit is recorded in the final task summary.
- **E1 is not closed at 834.** VPS remains open. E1 closes only when all four replicas verify byte-identical.
