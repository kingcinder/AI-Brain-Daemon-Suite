# A5 qualification-readiness inventory — 2026-12-08

## Scope and verdict

**Verdict: NOT READY.** This is an inventory and hash verification only. No scoring, training, seed evaluation, checkpoint production, tier-rule adoption or application, eligibility-count change, founding-diet decision, signing, or birth step occurred. No ledger or replica was written, and the uncapped manifest was not re-derived.

## Inputs

### (a) Uncapped manifest — PASS, shard stream verified

Local original gzip: `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.jsonl.gz`, 47,657,041 bytes, SHA-256 `5e3fe7b8bcb59a49d47a43961ada3f566c4d7b9848c8b70af287f76efc8dbe84`. Its 14 local shards plus index were decompressed in index order: 526,523 rows, 526,523 unique `passage_id` values, row range 1–526,523, split counts train 416,995 / dev 54,392 / test 55,136, decompressed SHA-256 `503bc10cfe10fd3c317214eda75ce9d34ee24cec1d570541960aec9b81a700e4`.

Published branch `stream/2026-12-08-s3-a5-runner` was checked with GitHub MCP `github_fetch_file` for each exact path `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-001.jsonl.gz` through `part-014.jsonl.gz`, `ref="stream/2026-12-08-s3-a5-runner"`, `encoding="base64"`. All 14 calls succeeded. Returned Git blob SHAs matched the local bytes and the S85 publication receipt: `3691782879bc87dac9b7b271e62f4c7c1c1a5691`, `657bf2fafd3de5f8b4a6533d4985fa788be4b6e5`, `9c4926f4f393d576b6700c93f54fb2a06026794b`, `a5db7cbc02ce2db3541d834928c29f8b807fde8f`, `10c46a8abbcfff6a4cb3bb4ef02203ef6ee42146`, `708021f32b77692b0cf6032ac8e5bf83a89a0c2e`, `b611398c1f5ce3c0f371360c0c7b02110089f9a`, `5aed371a654d09d1e5eb2a6aaf2b80541fc0dc39`, `bef14a9504df854eaf9aa6d1d2b8e2a93114dcdd`, `a462aa4653cff349bb2039658fe55ea97b0bdd87`, `d4bb329d0257a99a47d11a707f09e744edbc9e03`, `b412f0a902e6ffc38cf5415e4b14f6e38ff8fe9a`, `f6ab5401bfbb4c0481a22c56926f24fbc3c8f71a`, `0f7927e3e4e9fd7e49f2a7a68da3a1a28969d860`. The S85 receipt and local index record the per-shard gzip hashes and row ranges.

The original whole gzip was not fetched from GitHub in this check; S85 says it is absent remotely. The published shard stream is the verified remote form. No shard fetch returned 404 in these exact calls. Evidence: `a5-uncapped-passages-2026-12-08.md`, `a5-uncapped-publish-2026-12-08.md`, and `a5-uncapped-passages-manifest-2026-12-08.index.json`.

### (b) Tier eligibility — PASS as blocker record; qualification input MISSING

Live root `tier-eligibility.json` SHA-256 `87512492d056a4c1ae5193f5ea5366fe4e4c4d01e4d42f6846c02124031038cf`. It records status `incomplete`, `tier_eligible_tokens: 0`, `checkpoint_sha256: null`, and checkpoint status `MISSING`. Tokenizer SHA is `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3`; owner suite package SHA is `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961`.

Eligible tokens stay 0 until a tier rule is adopted and applied through authorized lotting and adjudication. This file is not scoring authorization.

### (c) G1 tier rule — PASS, unsigned draft verified; decision MISSING

Fetched the draft from S83 branch `stream/2026-12-08-s83-g1-tier-rule`, exact path `docs_dev/womb/evidence/a5-g1-tier-rule-draft-2026-12-08.md`; returned blob SHA `7ea1e8652e87935ca0c402d47d24c8caf1a9a8db`. Its status is **DRAFT — unsigned, not adopted**. Exact open gate: **adopt / amend / reject** the proposed eligible-tier rule and row predicate. Adoption belongs to gate review, not this stream. The draft grants no scoring authorization and changes no current row or count.

### (d) Production tokenizer pin — PASS

Rehashed `C:\Users\cody\Documents\The Biometronic Harness\feedstock-staging\a5-production-tokenizer-2026-12-05\verified-run\founding-tokenizer.json`: 934,105 bytes, SHA-256 `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3`, matching the stated pin and `tier-eligibility.json`.

Other files in `verified-run` (name — bytes — SHA-256):

- `founding-tokenizer-coverage-audit.json` — 1,656 — `7854614a595d617492baab4540b3f285a7add47e7d80a9516114198019e9b255`
- `founding-tokenizer-runtime-coverage-audit.json` — 1,717 — `137c2cfbf2ed62237270dc11d794f7ef63248553cc8f1c405cbe4a98622c2eb0`
- `run-production-tokenizer.py` — 3,636 — `6b7a148a6630696aa920f523ec8277c7e1b42d07338eaf62e214b02eed063d0c`
- `tokenizer-pin.json` — 1,156 — `a7f4dc2c55745fb6c7412ac40a378403d42127a3258cfd57c418ecb4777f6e84`
- `training-run.json` — 2,962 — `8bf88a8e44665816844742dad78ac430ddc8741b1f417973ab505eb4ada61d36`
- `verify-production-tokenizer.py` — 5,168 — `81234013199e78f647ab8ee4c69ae8197358c474c10782ac5589d2be8073edbf`

### (e) Owner organ suites — PASS for worktree v2 bundle and contract; owner VM package not re-read

Worktree `docs_dev/womb/evidence/a5-organ-suites-v2-2026-12-08.json`: 40,123 bytes, SHA-256 `e28f20649e909ee8efc730bf91b1d3addb3220b5cf93afac563176cd25846060`; parsed count is 20 organs / 92 checks. Contract `docs_dev/womb/a5-suite-contract-v2.md`: SHA-256 `2ec7b528e1e00a6dffe39ae35612943717498abb5dea6c383230c0bf4d2303b6`.

Owner package `/home/hatch/workspace/a5-production/organ-suites.json` is on the VM, not codypc. Its hash `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961` and size 66,007 bytes are recorded by S60's live read and the current acceptance map. This stream did not re-read the VM package. The prior S50 comparison recorded zero field differences between source and v2 bundle.

### (f) F0 configuration — PASS, sourced from checked-in architecture records

The cert draft at `~/workspace/a5-production/founding-alphabet-certificate.DRAFT2.json` was not reachable from this worktree, so its contents are not claimed as read. Checked-in `docs_dev/womb/foundation-architecture.md` records 12,733,696 parameters, width 256 × 6 blocks (with `d_ff` 896), vocabulary 32,768, and an F0 target of approximately 100M tokens. `docs_dev/womb/llm-factory-plan.md` §5.2 records the target as ~100M and says it is counted from manifests only. These establish the inventory figures from repository files, not from the inaccessible cert draft.

### (g) VTA-LOG — MISSING (0)

`docs_dev/womb/evidence/a5-owner-drivers-2026-12-08.md` records VTA-LOG at 0: its positive scratch `log-reward.sh` action succeeded, but the owner's real rejection fixture is absent, so the full positive-plus-rejection bar is unobserved. The live ledger preserves rejection outcomes, not rejected inputs. VTA-LOG needs a real rejected-input fixture preserved by design; none was found or created in this task. No fixture was fabricated.

### (h) A5–A6 acceptance row — PASS, prior text preserved

Read the full `docs_dev/womb/evidence/t1-t21-acceptance-map.md` before editing. Existing A5–A6 row content is preserved verbatim before the appended S90 sentence. No other acceptance-map content was changed.

## Ordered blockers before a qualification run can launch

1. **DITHER DECISION — gate review:** decide the G1 draft: adopt, amend, or reject. Adoption is not granted here.
2. **DITHER DECISION — founding-diet ruling:** decide the reserved founding-diet question; no decision is inferred here.
3. **STREAM WORK — authorized lotting/adjudication stream (not assigned here):** after the gate decision, apply only the adopted rule and predicate through authorized row review, lotting, and independent recount. Until then, eligible tokens remain 0.
4. **STREAM WORK — authorized checkpoint-production/qualification stream (not assigned here):** produce and identify the evaluated F0 checkpoint under its authorized process, then record and verify its SHA-256. This stream did not produce a checkpoint.
5. **STREAM WORK — VTA-LOG owner fixture stream (not assigned here):** preserve a real rejected-input fixture by design and establish the rejection observation; current VTA-LOG remains 0.


