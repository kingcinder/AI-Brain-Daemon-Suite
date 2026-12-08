# E1 remote replica resync — 2026-12-08, 745 records

## Target live measurement

Read-only source: `/home/hatch/.juno-brain/workspace/memory/womb-ledger.jsonl` via `ssh juno` (absolute path).

| Records | Bytes | SHA-256 | mtime (UTC) | Head entry hash |
| ---: | ---: | --- | --- | --- |
| 745 | 244,078 | `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6` | `2026-12-08T21:29:33.324489Z` | `e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3` |

Fresh target was re-measured after replica writes and remained at the same count, byte length, SHA-256, mtime, and head. Live ledger was read-only throughout.

## Replica measurements and outcomes

| Replica | Before | Action | After |
| --- | --- | --- | --- |
| Juno off-machine `/home/hatch/.juno-brain/workspace/memory/womb-replicas/off-machine/womb-ledger.jsonl` | 741 records / 242,730 bytes / SHA-256 `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`; mtime `2026-12-08T20:52:36.347752Z` | Copied live bytes locally on Juno | 745 / 244,078 / `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6`; exact count, bytes, SHA-256 and head match |
| Juno versioned-remote `/home/hatch/.juno-brain/workspace/memory/womb-replicas/versioned-remote/womb-ledger.jsonl` | 741 / 242,730 / `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`; mtime `2026-12-08T20:52:36.349751Z` | Copied live bytes locally on Juno | 745 / 244,078 / `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6`; exact match |
| VPS `/home/ubuntu/womb-ledger/womb-ledger.jsonl` | 741 / 242,730 / `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`; mtime `2026-12-08T20:52:35.597127Z` | Streamed live bytes from Juno over SSH to VPS | 745 / 244,078 / `0c8009351035cd6f728270789d0efcdc480f6ec67945d1464a5a95a8d40704d6`; exact match |
| GitHub `kingcinder/womb-ledger:main/womb-ledger.jsonl` | MCP fetch: 741 LF records / 242,730 bytes / SHA-256 `1c4d8fa4824a55366def31f37d65dc5b3911ee0421538577837ee31373b07705`; blob `9360c79b714a050c98a29a7bead503a60dbe5d1b`; main commit `b8a694f9fd46bdc349ac39b0aa0037f24b90a9b7` | Not updated. MCP write payload path was not completed/verified; no GitHub ref was moved. | Still 741; stale but measurable. Remains owed. |

## Chain verification

The 741-prefix head equals the expected `bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63`. All four new records link continuously:

| Record | previous_hash | entry_hash |
| ---: | --- | --- |
| 742 | `bafe6df7063d60cde6f7040ad4ce6545fd28a863054eb5d9c0001fa638cf3e63` | `a09d4259f52c1e61010633d701f6c1b37fb5a1871374581db79333e92ab0ba90` |
| 743 | `a09d4259f52c1e61010633d701f6c1b37fb5a1871374581db79333e92ab0ba90` | `fec9e213d20be011cad226263ae7e10a706db42f098ada665201331a818df4f4` |
| 744 | `fec9e213d20be011cad226263ae7e10a706db42f098ada665201331a818df4f4` | `fe97da0d77ab70e66009a2e3420f96c7d55b6601a4c72b879313b1aeb7207a20` |
| 745 | `fe97da0d77ab70e66009a2e3420f96c7d55b6601a4c72b879313b1aeb7207a20` | `e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3` |

Chain verification passed; new head is `e696752e393335dfa167ceff566f7f9c6456481cf5cb728eb0bcb896f1eaf4a3`.

## Acceptance map and publication

Updated T10 and E1 rows in `t1-t21-acceptance-map.md` to distinguish the 745-record resync from the T10 refusal drill that passed only at 741. The separate womb-ledger citation `b8a694f9fd46bdc349ac39b0aa0037f24b90a9b7` is preserved unchanged. Main's map remains stale: T10 says PASS remains from a 737-record run while describing the 741 resync, with the 737 drill receipt; E1 says complete at 741 and does not mention the stale T10 drill. Main also lacks the 745-record measurements, chain head, receipt link, and the statement that GitHub's womb-ledger replica is still 741. Main map publication remains owed; no force update was made.

Local map commits: `04b7554`, `1df02bc`, `342f2df`. No birth step or T10 drill ran. No live ledger bytes were written. A target movement during the run was not observed; no resync-owed newer head was found.
