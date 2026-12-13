# S89 independent verification receipt — 2026-12-08

## Scope and remote head

Independent verification used GitHub MCP reads from `kingcinder/AI-Brain-Daemon-Suite`. No local S82/S85 worktree data was used as evidence.

- Branch verified: `stream/2026-12-08-s3-a5-runner`
- Fresh branch-ref lookup via `github_fetch_commit`: `a8693ea59123002ce97dce3ebdc7b384d024f423`
- Expected head: `a8693ea59123002ce97dce3ebdc7b384d024f423`
- Result: **PASS**
- Commit tree SHA from GitHub Git Data API: `8f02b6e58500bad13ac40b4989f7c7a8b9a2458c`; recursive tree response `truncated=false`.

## Fresh tree path confirmation and 404 diagnosis

The fresh recursive tree read confirmed each true path below. Every listed blob SHA matched both the tree entry and branch-ref fetch response.

| Repo-relative path | Tree blob SHA | Size (bytes) |
| --- | --- | ---: |
| `docs_dev/womb/evidence/a5-uncapped-passages-2026-12-08.md` | `db9bd9c9cef3b847e32792b845a49b78dc1c6589` | 4,207 |
| `docs_dev/womb/evidence/t1-t21-acceptance-map.md` | `fdcb7b5c9f262dc0d2e8a78946e8b60557817ee7` | 25,402 |
| `tier-eligibility.json` | `cd6a495f80fb0d73bca72b66c189e5cbae5f30b3` | 1,392 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.index.json` | `ed32350b87668b1b7a525ccf2b25881a8e4db7ed` | 5,687 |
| `docs_dev/womb/evidence/a5-uncapped-publish-2026-12-08.md` | `34ac771c55654a5033e8f57e6608d041793fa8dc` | 5,938 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-001.jsonl.gz` | `3691782879bc87dac9b7b271e62f4c7c1c1a5691` | 3,678,710 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-002.jsonl.gz` | `657bf2fafd3de5f8b4a6533d4985fa788be4b6e5` | 3,666,644 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-003.jsonl.gz` | `9c4926f4f393d576b6700c93f54fb2a06026794b` | 3,677,476 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-004.jsonl.gz` | `a5db7cbc02ce2db3541d834928c29f8b807fde8f` | 3,656,173 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-005.jsonl.gz` | `10c46a8abbcfff6a4cb3bb4ef02203ef6ee42146` | 3,670,849 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-006.jsonl.gz` | `708021f32b77692b0cf6032ac8e5bf83a89a0c2e` | 3,671,342 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-007.jsonl.gz` | `b611398c1f5ce3c0f3713606c0c7b02110089f9a` | 3,671,698 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-008.jsonl.gz` | `5aed371a654d09d1e5eb2a6aaf2b80541fc0dc39` | 3,669,407 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-009.jsonl.gz` | `bef14a9504df854eaf9aa6d1d2b8e2a93114dcdd` | 3,670,217 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-010.jsonl.gz` | `a462aa4653cff349bb2039658fe55ea97b0bdd87` | 3,668,894 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-011.jsonl.gz` | `d4bb329d0257a99a47d11a707f09e744edbc9e03` | 3,665,053 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-012.jsonl.gz` | `b412f0a902e6ffc38cf5415e4b14f6e38ff8fe9a` | 3,672,951 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-013.jsonl.gz` | `f6ab5401bfbb4c0481a22c56926f24fbc3c8f71a` | 3,672,790 |
| `docs_dev/womb/evidence/a5-uncapped-passages-manifest-2026-12-08.part-014.jsonl.gz` | `0f7927e3e4e9fd7e49f2a7a68da3a1a28969d860` | 599,568 |

S85’s receipt lists shard basenames as `part-NNN.jsonl.gz`, omitting the actual prefix and directory. The fresh tree confirms true shard names use prefix `a5-uncapped-passages-manifest-2026-12-08.` in `docs_dev/womb/evidence/`. S88’s `docs_dev/womb/evidence/part-001.jsonl.gz` path therefore does not exist. S88 also looked for `tier-eligibility.json` in the evidence directory; the fresh tree confirms it is at repository root. The 404s were wrong-path errors; the files are present remotely. No path disagreed with the supplied diagnosis.

## Fetched content and blob SHA comparison

All content below was fetched by branch ref. For binary shards, Git blob SHA was independently recomputed from `blob <byte-length>\0<stored bytes>`; each compressed byte count and gzip SHA-256 also matched the index and S85 receipt. Text blob SHAs came from branch-ref fetch and matched the fresh tree.

| Fetched file | Blob SHA | S85 publication receipt |
| --- | --- | --- |
| S82 passages receipt | `db9bd9c9cef3b847e32792b845a49b78dc1c6589` | Match |
| Acceptance map | `fdcb7b5c9f262dc0d2e8a78946e8b60557817ee7` | Match |
| Root tier eligibility | `cd6a495f80fb0d73bca72b66c189e5cbae5f30b3` | Match |
| Shard index | `ed32350b87668b1b7a525ccf2b25881a8e4db7ed` | Match |
| Shard 001 | `3691782879bc87dac9b7b271e62f4c7c1c1a5691` | Match |
| Shard 002 | `657bf2fafd3de5f8b4a6533d4985fa788be4b6e5` | Match |
| Shard 003 | `9c4926f4f393d576b6700c93f54fb2a06026794b` | Match |
| Shard 004 | `a5db7cbc02ce2db3541d834928c29f8b807fde8f` | Match |
| Shard 005 | `10c46a8abbcfff6a4cb3bb4ef02203ef6ee42146` | Match |
| Shard 006 | `708021f32b77692b0cf6032ac8e5bf83a89a0c2e` | Match |
| Shard 007 | `b611398c1f5ce3c0f3713606c0c7b02110089f9a` | Match |
| Shard 008 | `5aed371a654d09d1e5eb2a6aaf2b80541fc0dc39` | Match |
| Shard 009 | `bef14a9504df854eaf9aa6d1d2b8e2a93114dcdd` | Match |
| Shard 010 | `a462aa4653cff349bb2039658fe55ea97b0bdd87` | Match |
| Shard 011 | `d4bb329d0257a99a47d11a707f09e744edbc9e03` | Match |
| Shard 012 | `b412f0a902e6ffc38cf5415e4b14f6e38ff8fe9a` | Match |
| Shard 013 | `f6ab5401bfbb4c0481a22c56926f24fbc3c8f71a` | Match |
| Shard 014 | `0f7927e3e4e9fd7e49f2a7a68da3a1a28969d860` | Match |

The fetched S85 publication receipt itself has blob SHA `34ac771c55654a5033e8f57e6608d041793fa8dc`. It cannot self-record a comparison SHA; its own fresh-tree entry and branch-ref fetch agree. All 18 artifact files enumerated by S85’s receipt match its recorded blob SHAs.

## Recomposition results

The index was fetched from the verified branch ref and used in its declared shard order. Each fetched gzip shard was byte-exact against its Git blob SHA, then decompressed and concatenated. SHA-256 was computed over the concatenated decompressed bytes.

- Index-declared decompressed SHA-256: `503bc10cfe10fd3c317214eda75ce9d34ee24cec1d570541960aec9b81a700e4`
- Recomputed decompressed SHA-256: `503bc10cfe10fd3c317214eda75ce9d34ee24cec1d570541960aec9b81a700e4`
- Decompressed byte length: 176,561,992
- Index-declared and recomputed row count: 526,523
- Recomputed unique `passage_id` values: 526,523
- Split counts: train 416,995; dev 54,392; test 55,136
- Index row ranges: 1–40,000; 40,001–80,000; 80,001–120,000; 120,001–160,000; 160,001–200,000; 200,001–240,000; 240,001–280,000; 280,001–320,000; 320,001–360,000; 360,001–400,000; 400,001–440,000; 440,001–480,000; 480,001–520,000; 520,001–526,523
- Every range begins at prior end + 1; each range length equals its row count and recomputed shard rows. No gaps or overlaps.

### Checks

| Check | Result | Evidence |
| --- | --- | --- |
| (a) Reconstructed decompressed SHA-256 | **PASS** | Found `503bc10cfe10fd3c317214eda75ce9d34ee24cec1d570541960aec9b81a700e4`; expected same |
| (b) Row count and contiguous ranges | **PASS** | 526,523 rows; contiguous rows 1–526,523 |
| (c) Unique IDs | **PASS** | 526,523 rows; 526,523 unique passage IDs |
| (d) Split counts | **PASS** | train 416,995; dev 54,392; test 55,136 |
| (e) Tier status | **PASS** | Fetched root `tier-eligibility.json` blob `cd6a495f80fb0d73bca72b66c189e5cbae5f30b3`: `tier_eligible_tokens=0`, `status=incomplete`; checkpoint status remains `MISSING`; no promotion stated |
| (f) S85 recorded blob SHAs | **PASS** | All 18 artifact files in S85’s fetch-back table match; S85 receipt’s own SHA is confirmed against tree and fetch, but is not self-listed |

## Disposition

All requested checks passed against remote head `a8693ea59123002ce97dce3ebdc7b384d024f423`. No remote publication files were changed. This receipt records verification only.

## Receipt publication

- Target branch: `stream/2026-12-08-s88-a5-verify`; fresh branch lookup returned absent before publication.
- Fresh source base lookup immediately before construction: `stream/2026-12-08-s3-a5-runner` at `b9157fdf132e158cf7163554152be37b10bf61d4`.
- Fresh Git Data API commit tree: `bf8bc4267dbf841ab1c358d277a62abae81f0067`; recursive tree was complete and confirmed `docs_dev/womb/evidence/` exists and this receipt path is absent.
- Publication uses this fresh remote tree and commit as the tree base and commit parent. The new branch ref will be created with `force=false`; branch absence is checked again before ref creation.

