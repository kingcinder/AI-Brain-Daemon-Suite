# E1 remote replica resync — 2026-12-08

## Result

All four replicas now match the freshly measured live ledger at 741 records. Live bytes remained read-only. No birth step ran. No refusal drill ran.

## Live source and chain

Read-only source: `/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl` via `ssh atlas`.

| Records | Bytes | SHA-256 | mtime |
| ---: | ---: | --- | --- |
| 741 | 242,730 | `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705` | `2026-12-08 20:29:28.621674305 +0000` |

Fresh measurement matches S65's stopped-attempt measurement. Chain validator `womb_ledger.read(..., require_chain=True)` passed all 741 records; final entry hash is `bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63`. Records 738–741 link continuously from record 737 entry hash `02c4b1bc478098c59c15980ca461ced2806c30baa9468a808b0a0c1c34684203`:

| Record | previous_hash | entry_hash |
| ---: | --- | --- |
| 738 | `02c4b1bc478098c59c15980ca461ced2806c30baa9468a808b0a0c1c34684203` | `5e06215e1d9343fe2de809451ae41ecb8b51bdaa8d8397933d32d4be2f5c56ce` |
| 739 | `5e06215e1d9343fe2de809451ae41ecb8b51bdaa8d8397933d32d4be2f5c56ce` | `c77f5a9447c924daf14804a647f75062bab0c19c6086aabfd81d573c37ec7611` |
| 740 | `c77f5a9447c924daf14804a647f75062bab0c19c6086aabfd81d573c37ec7611` | `bcb7fbcb47f453adb33fcba3a0d0209af7c841064ac654db665017e64b3d94c5` |
| 741 | `bcb7fbcb47f453adb33fcba3a0d0209af7c841064ac654db665017e64b3d94c5` | `bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63` |

## Replica states and resync

Initial preflight measured all four replicas at 737 records / 241,382 bytes / SHA-256 `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`.

| Replica | Before | Action | After and re-verification |
| --- | --- | --- | --- |
| Atlas off-machine `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 737 / 241,382 / `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | Replaced from live bytes via `ssh atlas`. | 741 / 242,730 / `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`; exact count, bytes, and SHA-256 match. |
| Atlas versioned-remote `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 737 / 241,382 / `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | Replaced from live bytes via `ssh atlas`. | 741 / 242,730 / `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`; exact count, bytes, and SHA-256 match. |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 737 / 241,382 / `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479` | Replaced from live stream via `ssh atlas` to `ssh vps`. | 741 / 242,730 / `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`; exact count, bytes, and SHA-256 match. |
| GitHub private `kingcinder/womb-ledger:main/womb-ledger.jsonl` | 737 LF records / 241,382 bytes; SHA-256 `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`; blob `a3fb405886190ab506fd1edf39d302796836e0e9` | Appended the four verified live records through GitHub MCP blob/tree/commit calls. Branch moved with expected head `266d03d49faacb229ef2e6bd4e2c041ce5bb8df6`, `force=false`. | Fresh `main` branch-ref fetch returned commit `b8a694f9fd46bdc349ac39b0aa0037f24b90a9b7`; file fetch returned blob `9360c79b714a050c98a29a7bead503a60dbe5d1b`. Fetched content is 741 LF records / 242,730 bytes and equals expected LF-normalized bytes; SHA-256 matches live. |

The four before measurements were independently obtained through `ssh atlas`, `ssh vps`, and GitHub MCP branch-ref/file fetch. The Atlas and VPS after measurements used successful remote commands that returned real count/hash output. GitHub published content was fetched back by `main` ref and compared directly with the expected normalized content; the Git blob SHA is recorded separately from the content SHA-256.

## S65 stopped attempt

Included `e1-remote-replicas-741-2026-12-08.md` from S65 as historical evidence. It records the earlier stopped attempt and its invocation/stop-rule blockers; this receipt supersedes its disposition.

