# E1 remote replica resync and T10 rerun — 2026-12-08, 797 records

## Live measurement

Identity guard: `ssh atlas-admin hostname` returned exactly `htch-runtime` on the Atlas connection. Read-only source: `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl`.

| Records | Bytes | SHA-256 | Git blob hash | Chain head |
| ---: | ---: | --- | --- | --- |
| 797 | 266,693 | `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0` | `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee` | `62cbde092bb301ca3ad3acfd0454fc4100c4d0e561d23f53b40df30d8a74b35b` |

The measured live head remained at 797. The four records after the 793 head are routine daemon round `round_20261209T072904Z`; no new admission occurred. No write targeted the live ledger.

## Replica verification

| Replica | Records | Bytes | SHA-256 | Git blob hash | Commit / source |
| --- | ---: | ---: | --- | --- | --- |
| Live `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl` | 797 | 266,693 | `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0` | `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee` | Source; read-only |
| Atlas off-machine `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 797 | 266,693 | `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0` | `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee` | N/A; file replica |
| Atlas versioned-remote `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 797 | 266,693 | `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0` | `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee` | N/A; file replica |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 797 | 266,693 | `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0` | `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee` | N/A; direct read-only `ssh vps` read-back |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 797 | 266,693 | `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0` | `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee` | `99909871e479a6c47567ea305dc4eb17dd70e27f` |

Both Atlas mirrors were independently measured at the expected bytes. VPS read-back from codypc succeeded: `wc -l -c` and `sha256sum` returned the expected values. No VPS write was attempted. The off-machine mirror was pulled to codypc over SFTP through the `atlas-admin` hub path; the pulled file verified at 797 records / 266,693 bytes, SHA-256 `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0`, Git blob `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee`.

GitHub `kingcinder/womb-ledger` `main` before update: `1ad626b024760fe0b30f322926a12252ee58f36c`; branch-name lookup supplied fresh head and tree. `create_blob` returned `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee`, matching expected before commit creation. Tree: `74d1f2ce20963c6c9584482074e800db5938e5cc`; commit: `99909871e479a6c47567ea305dc4eb17dd70e27f`; `main` updated with expected old head and `force=false`. Fetch-back from `main` returned blob `f7bcbc0d84bac274a04d5a259ffeeb28a02e83ee`, 266,693 bytes, 797 records, and SHA-256 `ed30c5a031323ea88deb4628d01b207a3fe09929eed22e1857690f9016548cf0`.

## T10 divergence-refusal rerun

Method: `skills/womb-memory/scripts/womb_ledger.py::reconcile`; registry v2 SHA-256 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. Drills used scratch files under `%TEMP%/womb-t10-797-*`; live ledger and replicas remained read-only.

1. Matching scratch copies of the measured ledger were accepted with `ok: true` and no findings. All three heads matched `62cbde092bb301ca3ad3acfd0454fc4100c4d0e561d23f53b40df30d8a74b35b`.
2. The valid 793-record prefix was refused with `ledger_head_diverged`.
3. A valid 793-record one-entry fork from the 792-record prefix was refused with `ledger_head_diverged`.
4. Regression: `python -m pytest -q skills/womb-memory/tests/test_womb_governance.py::test_paper_reconciliation_reports_tamper_and_divergence` — `1 passed in 0.05s`.

**T10 PASS at the measured 797-record head. E1 closes at 797 because all four remote replicas verify byte-identical to the live ledger.** No scoring, training, checkpoint production, tier/diet decision, signing, or birth step ran.