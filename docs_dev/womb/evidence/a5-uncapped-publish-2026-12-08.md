# S85 uncapped A5 publication receipt - 2026-12-08

## Path and guard

Published three small S82 files first, then 14 gzip shards and an index. The prior 47,657,041-byte whole-file transfer failed at the bridge. No whole-manifest transfer was retried. Largest shard: 3,677,476 bytes; base64 upload stayed below 5 MB.

Branch: `stream/2026-12-08-s3-a5-runner`.

- Head before first write: `53abdf247d56c885f13be141faa63e36cde1c53e`.
- Head after small files: `12443e27aaa04a366f56f24ce4dce6e7453e72e7`.
- Head before shard/index write: `12443e27aaa04a366f56f24ce4dce6e7453e72e7`.
- Payload head after shards/index: `64210671b6bd7f44471de6cbf77fbd07cb21c71d`.
- Every ref update used a fresh branch lookup, returned head as `expected_sha`, and `force=false`.

## Fetch-back blob SHAs

Fetched by branch ref. Text matched local content after LF normalization. Shard base64 matched local bytes and Git blob SHA.

| File | Git blob SHA |
| --- | --- |
| a5-uncapped-passages-2026-12-08.md | db9bd9c9cef3b847e32792b845a49b78dc1c6589 |
| t1-t21-acceptance-map.md | fdcb7b5c9f262dc0d2e8a78946e8b60557817ee7 |
| tier-eligibility.json | cd6a495f80fb0d73bca72b66c189e5cbae5f30b3 |
| part-001.jsonl.gz | 3691782879bc87dac9b7b271e62f4c7c1c1a5691 |
| part-002.jsonl.gz | 657bf2fafd3de5f8b4a6533d4985fa788be4b6e5 |
| part-003.jsonl.gz | 9c4926f4f393d576b6700c93f54fb2a06026794b |
| part-004.jsonl.gz | a5db7cbc02ce2db3541d834928c29f8b807fde8f |
| part-005.jsonl.gz | 10c46a8abbcfff6a4cb3bb4ef02203ef6ee42146 |
| part-006.jsonl.gz | 708021f32b77692b0cf6032ac8e5bf83a89a0c2e |
| part-007.jsonl.gz | b611398c1f5ce3c0f3713606c0c7b02110089f9a |
| part-008.jsonl.gz | 5aed371a654d09d1e5eb2a6aaf2b80541fc0dc39 |
| part-009.jsonl.gz | bef14a9504df854eaf9aa6d1d2b8e2a93114dcdd |
| part-010.jsonl.gz | a462aa4653cff349bb2039658fe55ea97b0bdd87 |
| part-011.jsonl.gz | d4bb329d0257a99a47d11a707f09e744edbc9e03 |
| part-012.jsonl.gz | b412f0a902e6ffc38cf5415e4b14f6e38ff8fe9a |
| part-013.jsonl.gz | f6ab5401bfbb4c0481a22c56926f24fbc3c8f71a |
| part-014.jsonl.gz | 0f7927e3e4e9fd7e49f2a7a68da3a1a28969d860 |
| manifest index | ed32350b87668b1b7a525ccf2b25881a8e4db7ed |

## Shard layout

Index: [a5-uncapped-passages-manifest-2026-12-08.index.json](a5-uncapped-passages-manifest-2026-12-08.index.json). Each row lists row range, count, gzip byte count, gzip SHA-256, and fetched-back Git blob SHA.

| Shard | Rows | Count | Gzip bytes | Gzip SHA-256 | Blob SHA |
| --- | --- | ---: | ---: | --- | --- |
| part-001.jsonl.gz | 1-40000 | 40000 | 3678710 | 5967fb8f57ef2223bc7c36cbe16c45380d56b17c99d2b2de5a7fd628897591d9 | 3691782879bc87dac9b7b271e62f4c7c1c1a5691 |
| part-002.jsonl.gz | 40001-80000 | 40000 | 3666644 | f9a676b3927203ec342cfe2b1e519b6672264577e28e5fb79001b7942efe7de7 | 657bf2fafd3de5f8b4a6533d4985fa788be4b6e5 |
| part-003.jsonl.gz | 80001-120000 | 40000 | 3677476 | a06dc5a8830e3c59bab7c0396c30c19b8721d767c1f6b2d8abed699fc73c78a1 | 9c4926f4f393d576b6700c93f54fb2a06026794b |
| part-004.jsonl.gz | 120001-160000 | 40000 | 3656173 | 153ecba20234ed546411d61c1e6016f5fea7cbf95e59c3a21769b7842a4a62de | a5db7cbc02ce2db3541d834928c29f8b807fde8f |
| part-005.jsonl.gz | 160001-200000 | 40000 | 3670849 | 5cac887916e4649d8a478fc6ed32c43fb09792a5456142b798ac34f51574afb2 | 10c46a8abbcfff6a4cb3bb4ef02203ef6ee42146 |
| part-006.jsonl.gz | 200001-240000 | 40000 | 3671342 | ac7b06f6c8d4edeed689ce28ce6bb8175cfb605f47fa4e60937b1ebc15de6b78 | 708021f32b77692b0cf6032ac8e5bf83a89a0c2e |
| part-007.jsonl.gz | 240001-280000 | 40000 | 3671698 | 40bb263dcf5a708047c2e2b23bec5869e115e9755fccb64fcba5c26a19bf1f24 | b611398c1f5ce3c0f3713606c0c7b02110089f9a |
| part-008.jsonl.gz | 280001-320000 | 40000 | 3669407 | 31897478119f736889263773f53c0541e21e908a86605d9f635eb99deaeaad6a | 5aed371a654d09d1e5eb2a6aaf2b80541fc0dc39 |
| part-009.jsonl.gz | 320001-360000 | 40000 | 3670217 | ce8bf6cbfa823367e47ad3ab89111a3699ee01eff5d20272360e78e5c81e0a9f | bef14a9504df854eaf9aa6d1d2b8e2a93114dcdd |
| part-010.jsonl.gz | 360001-400000 | 40000 | 3668894 | 5fbaafe5d28b0d85543be7aab4b70c5319e7b4baff27c9d2ceeeca0ff01fb377 | a462aa4653cff349bb2039658fe55ea97b0bdd87 |
| part-011.jsonl.gz | 400001-440000 | 40000 | 3665053 | d83a3320528e5c7d621854b81b58adadca6981307cc865ccb8e7ab9edfc27081 | d4bb329d0257a99a47d11a707f09e744edbc9e03 |
| part-012.jsonl.gz | 440001-480000 | 40000 | 3672951 | aeeeb057caed95b49abef7944cf626407d09986703d417fbfce89277818b38f9 | b412f0a902e6ffc38cf5415e4b14f6e38ff8fe9a |
| part-013.jsonl.gz | 480001-520000 | 40000 | 3672790 | 0a3f0fd19d6896566b8e6ac61f0f862fe357f8e4c0480e5bc9b5dabc6a4ae210 | f6ab5401bfbb4c0481a22c56926f24fbc3c8f71a |
| part-014.jsonl.gz | 520001-526523 | 6523 | 599568 | c9d6ac2b28073f6c1c812b781219078e73b930d91fd09b3eb5052b346da424fb | 0f7927e3e4e9fd7e49f2a7a68da3a1a28969d860 |

## Recomposition and status

Fetched shard bytes matched local bytes. Decompression in index order and concatenation reproduced the original JSONL bytes exactly.

- Rows: **526,523**.
- Reconstructed decompressed SHA-256: `503bc10cfe10fd3c317214eda75ce9d34ee24cec1d570541960aec9b81a700e4`.
- Original gzip SHA-256: `5e3fe7b8bcb59a49d47a43961ada3f566c4d7b9848c8b70af287f76efc8dbe84`.
- Index SHA-256: `9b58fbceb5da82d752762d7c5003ab5dd6248d9ba6b57f9878589c40d94e04ad`.
- Reconstructed bytes equal original decompressed manifest: **yes**.

Acceptance map already reflected S82; not edited. Eligible tokens remain **0**. Checkpoint and checkpoint SHA remain missing. No row was adjudicated. No tier rule was adopted or applied.

Remaining gap: original 47.6 MB gzip object itself is absent remotely. Its exact decompressed content is verifiable from shards and index; consumers must recompose the shard stream. Receipt commit follows the payload head. Final branch head was checked after its guarded update.

## End log

Remote before: `53abdf247d56c885f13be141faa63e36cde1c53e`. Payload after: `64210671b6bd7f44471de6cbf77fbd07cb21c71d`. Fourteen shards cover rows 1-526,523. Recomposition matches SHA-256 `503bc10cfe10fd3c317214eda75ce9d34ee24cec1d570541960aec9b81a700e4` and 526,523 rows. Remaining gap: whole gzip omitted; exact decompressed data preserved by shards.

