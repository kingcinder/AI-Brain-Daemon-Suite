# Registry Surgery — INDEPENDENT VERIFICATION (FINAL)

Seat: verification agent (6th seat), trusting nothing reported; every
number below marked CONFIRMED was re-measured by this seat.
First filed: 2026-12-02 ~07:05 PST as an interim; finalized 2026-12-02
~08:05 PST after all sibling reports landed and the final originals
re-hash completed. **Every sibling claim I could measure checked out.
The surgery's shared conclusion is verified: the 1,185 resolved
wa-appellate rows are not recoverable from any of the three registry
copies — see §6 for the reconciliation.**

Method: codypc identity guarded on every connection (DESKTOP-B6NEHFT /
cody / AMD Ryzen 7 3700X, probed fresh). All DB opens read-only
(`mode=ro&immutable=1`). All hash results read back from files written
on codypc, never from session stdout (a route-1 hash corruption was
caught earlier in this campaign; file-based readback is the rule).

---

## 1. Originals untouched — CONFIRMED (mid-surgery baseline)

Re-hashed all three originals on codypc with `Get-FileHash` (SHA-256),
each in its own run, records written to
`C:\Users\cody\womb\verify-originals-hash.json` on the PC and read back
via SFTP. Comparison targets: the hunt's recorded hashes
(`registry-hunt.md` + `C:\data-pour\hash-wa-law.jsonl`, read directly).

| File | Size (B) | Recorded SHA-256 | My re-hash (2026-12-02 06:17–06:18 PST) | Verdict |
|---|---|---|---|---|
| `genie-registry.db` | 28,999,168,000 | `17477025e7bb0b2f71afc14d4cb03b9b4b36394d595b1bccd7caecc5a3614a48` | identical | **MATCH** |
| `genie-registry.db.pre-v2-stage2-20261127.bak` | 28,785,713,152 | `c48c218473b62fc7def4edc42367410ec5e9ab5c26f46ff92cfb38330d1cc54a` | identical | **MATCH** |
| `backups\genie-registry.pre-llm-20261014-183744.db` | 13,458,956,288 | `0ccc7c4925fbba2d18de2e933b4d680270e478866c50008ae71ce36725f1c186` | identical | **MATCH** |

Mtimes on all three are 2026-12-01 (before the surgery began). No
breach.

**Final re-hash (2026-12-02 ~07:55–07:58 PST, after ALL sibling work
completed — no loaders or recovery processes running):** all three
hashes identical again — main `17477025…a48`, pre-v2 `c48c2184…54a`,
pre-llm `0ccc7c49…186`. The originals are byte-for-byte untouched,
start to finish.

## 2. WAL / sidecar claims (wal-sidecars.md) — CONFIRMED

My own recursive listing of the genie tree on codypc (live, this run):
**9 `-wal` files, every one 0 bytes; 5 `-shm` files, every one 32,768
bytes** — names and sizes match the sibling's inventory table exactly,
and match the hunt's `hash-wa-law.jsonl` (every `-wal` hashes to the
empty-input SHA-256). With 0-byte WALs, the sibling's reconstruction
result (empty DB, 0 tables) is forced by the inputs; the sidecar angle
is a proven dead end. No committed pages exist outside the main files.

## 3. Extraction standard (extraction-spec.md + extract_resolved.py) — CONFIRMED by re-run

I copied both files to a clean dir on this VM and re-ran the §7
synthetic test myself (`make_synthetic.py` + `extract_resolved.py`):

- `extracted=4 rejected=6 verdict=SHORTFALL (expected 1185)`, exit 0 —
  exactly as §7 claims.
- The 4 emitted rows are exactly the 4 resolved seeds; each carries
  tier `ai_adjudicated_candidate_not_human_gold`, the verbatim
  validator, the standing caveat (`dataset accuracy UNKNOWN — validator
  was the authoring agent`), and full provenance
  (`resolution_basis: status_column`).
- Rejections by reason match §7 exactly: `pending_review` ×2,
  `unreviewed` ×1, `proposed` ×1, `source_quarantined` ×1,
  `label_out_of_vocabulary` ×1. No pending/unreviewed row was emitted.

The extractor enforces the resolved-row definition as specified. Its
own stated limitation stands: the integrity gate proves structural
soundness, not byte-level content fidelity.

## 4. Carve fleet (24 slice reports: main ×10, pre-v2 ×7, pre-llm ×7) — SPOT-VERIFIED, all checks pass

Mechanical cross-checks of report claims against the artifacts on this
VM (my own `wc -l` / `stat` / sums):

| Slice | Claim | My measurement | Verdict |
|---|---|---|---|
| main-r9 | 16,595 hit records; census sums to 707,987 pages | hits file = 16,595 lines; summary counts sum exactly | **CONFIRMED** |
| main-r1 | 230,047 hits; file 619,072,151 B | 230,047 lines; 619,072,151 B (an early count of mine caught the pull mid-flight at 42,160 lines; the completed artifact matches the claim) | **CONFIRMED** |
| bakv2-r2 | 1,103,574 total hits / records | hits file = 1,103,574 lines; page census sums to 1,003,966 = range size | **CONFIRMED** |
| bakv2-r3 | 85,570 hits emitted; file 124,420,665 B; census 1,003,966 | pattern hits sum to 85,570; census sums to 1,003,966; file = 85,570 lines, 124,420,665 B | **CONFIRMED** |
| prellm-r5 | 7,150 hit pages; file 7,150 lines / 1,708,586 B; census 469,411 | all three match exactly | **CONFIRMED** |

Geometry cross-checks (pages × 4096 = file size) hold for all three
files. **The tier string `ai_adjudicated_candidate_not_human_gold`
occurs 0 times in every one of the 24 slice reports — unanimous, no
exceptions.** Resolved-row tier metadata is not stored as plain text
anywhere the carve fleet scanned (all three files, full coverage).

## 5. Recovered DBs — independently opened and counted

### 5a. pre-llm → `recovered-prellm.db` — sibling report CONFIRMED in full

My own read-only open of `C:\Users\cody\womb\scratch\recovered-prellm.db`
(3,393,216,512 B), before the sibling's report landed:

- Tables: **`lost_and_found` only** — exactly as the sibling reports.
- Rows: **6,856,125** — identical to the sibling's count.
- `PRAGMA integrity_check` → **`ok`** (run by me).
- `lost_and_found` shape (mine): columns rootpgno/pgno/nfield/id +
  c0–c12; **129,875 distinct rootpgno** — identical to the sibling's
  figure. Largest roots: pgno 14 → 699,632 rows; 7 → 476,825;
  6 → 457,452; 4 → 452,275; 3 → 448,626; 5 → 434,663.
- The sibling's nfield distribution sums to exactly 6,856,125 ✓;
  their statement arithmetic (1 CREATE + 8 PRAGMA + 6,856,125 INSERTs
  = 6,856,134 executed) is consistent ✓.
- Sibling's SQL size (4,222,884,506 B) and recover status (EXIT=0,
  stderr empty) match the files I listed independently ✓.

**Resolved label rows in this recovery: 0 identifiable** (sibling's
forensic counts: tier fragment 0 rows, `rhetorical_role` 0,
`wa-appellate` 0). Consistent with §4's unanimous tier-string absence
and with the backup's date (2026-10-14, six days *before* the export
manifest was built). Under the extraction spec's binding, this DB has
no candidate label table, so extractable resolved rows from it = **0**.

### 5b. main → `recovered-main.db` — independently verified (sibling report not yet landed)

Recovery completed while this seat watched: `.recover` EXIT=0
(status file, DONE 2026-12-02 07:10:59 PST), dump
`recovered-main.sql` = 14,793,141,892 B; load EXIT=0 07:20:06 PST.
My own read-only open of `C:\Users\cody\womb\scratch\recovered-main.db`
(9,065,181,184 B):

- Tables: **`lost_and_found` only** — same shape as pre-llm: .recover
  reconstructed no original schema.
- Rows: **9,834,319**.
- `PRAGMA integrity_check` → **`ok`** (run by me).
- 72,720 distinct rootpgno; largest roots: 14 → 1,021,063 rows;
  7 → 834,188; 6 → 451,162; 4 → 448,366; 3 → 446,006; 5 → 428,833.
- My own forensic pattern scan over all 13 value columns
  (full-table LIKE scans, ~17–19 s each): `not_human_gold` **0 rows**,
  `rhetorical_role` **0**, `wa-appellate` **0**, `ai_adjudicated`
  **0**, `wa_appellate` 3 (passage-text profile, as in pre-llm).

**Resolved label rows identifiable in the main recovery: 0.**

**Report comparison (recover-main.md, landed after my measurements):
CONFIRMED on every number I measured** — 9,834,319 rows, 1 table,
integrity ok, 72,720 distinct rootpgno, DB/SQL sizes, per-root counts
(roots 3/4/5/6/7/14 and the four 225,770-row FTS roots all match), and
their nfield distribution sums exactly to 9,834,319. Their forensic
zero for resolved labels agrees with my own scans.

### 5c. pre-v2 → `recovered-bakv2.db` — independently verified; sibling report CONFIRMED

The rebuild finished while this seat watched (load3 EXIT=0, DONE
2026-12-02 07:34:47 PST, after two failed build attempts the sibling
logs honestly). My own read-only open of
`C:\Users\cody\womb\scratch\recovered-bakv2.db` (16,112,017,408 B):

- **The schema survived here** (unlike main/pre-llm): **47 tables**
  reconstructed with real names — `passages`, `sources`,
  `opinion_tree`, `argument_nodes`, etc. — plus `lost_and_found`.
- My row counts (all of them, counted by me): lost_and_found
  **33,770,678**; passage_anchors 2,713,044; passages_fts 2,088,105;
  passages 2,051,096; argument_nodes 1,873,986; passage_segments
  1,857,934; opinion_tree_passages 1,369,385; argument_edges 942,498;
  statute_case_links 727,489; opinion_tree 511,459; sources 478,595;
  passages_fts_data 450,538; citation_nodes 409,383; citation_edges
  316,073; courtroom_genie_opinion_tree 270,659; doc_segments
  149,419; passage_embeddings 133,234;
  courtroom_genie_statute_versions 95,484; opinion_statute_links
  87,574; courtroom_genie_opinion_statute_links 69,172;
  statute_cite_counts 52,406; statute_versions 46,652;
  standard_of_review 19,980; caseload_stats 17,937; rule_cards 6,517;
  top_clusters 6,517; build_state 73; authority_tiers 8;
  sqlite_stat1 11; overrule_signals 355; treatment_signals 304;
  passages_fts_config 1; passages_fts_docsize 2,088,105;
  passages_fts_idx 68,892; and 13 tables at 0 (incl. entities,
  entity_mentions, offense_seriousness, sentencing_grid,
  sentencing_meta, opinion_decision_meta).
- **`PRAGMA integrity_check` does NOT return ok** — it returns
  exactly: `malformed inverted index for FTS5 table
  main.passages_fts`. Identical to the sibling's own reported
  finding. Consequence under the extraction spec §4: this DB fails
  the extractor's integrity gate as it stands (the FTS index is
  rebuildable; the data tables show no integrity errors).
- **No label table exists.** None of the 47 tables matches the
  spec's candidate patterns (label/adjudicat/annotation/sft), and my
  column-level sweep found no final-label + status + validator
  profile anywhere: `passages` is exactly the tier-1 shape (rowid,
  source_id, chunk_idx, section_anchor, char_start, char_end, text —
  no label column); `passage_segments.seg_type` is segmentation, not
  adjudication. The labelish columns that exist (authority_tiers,
  passage_anchors.sem_label, entity_mentions.role, build_state.status)
  are other machinery.
- My forensic scan of its lost_and_found (33,770,678 rows, 205,375
  distinct rootpgno): `not_human_gold` **0**, `rhetorical_role`
  **0**, `wa-appellate` **0**, `ai_adjudicated` **0**, `wa_appellate`
  36 (passage-text profile).

**Resolved label rows identifiable in the pre-v2 recovery: 0.**

**Report comparison (recover-bakv2.md): CONFIRMED on every number I
measured** — 47 tables; every row count in their selected table
matches mine exactly (including lost_and_found 33,770,678 and
passages 2,051,096); the single integrity finding is quoted
identically; DB/SQL sizes, recover EXIT=0, and the copy hash all
match. One trivial prose omission: their zero-row list leaves out
`offense_seriousness` (my count: 0) — noted for completeness, not a
contradiction of any stated number.

## 6. Reconciliation against 1,185 — FINAL

- **No extraction was performed by anyone.** All three recovery
  reports state it plainly, and no extraction JSONL exists: there was
  nothing label-shaped to extract from any recovered DB, so my
  extraction-verification step (line count / hash / 10-row spot-check
  / provenance audit) has no artifact to run against. The extractor
  itself is proven ready (§3) for any future DB that does carry the
  label tables.
- Resolved rows verified present across all three recoveries:
  **0 of 1,185.**
  - pre-llm: 6,856,125 salvaged rows, 0 label rows (§5a).
  - main: 9,834,319 salvaged rows, 0 label rows (§5b).
  - pre-v2: full schema + 33,770,678 orphaned rows, 0 label rows
    (§5c) — and this backup *postdates* the export, so the absence
    is not a vintage artifact: the label set was never a table in
    this registry lineage. Combined with the export manifest's
    empty-input hash for `labels_audit`, the verified picture is
    that the 1,185 resolved rows lived in the pipeline's label
    files, which are 0 bytes everywhere they survive.
- **Final shortfall: 1,185 of 1,185.** Stated plainly: the surgery
  recovered the corpus the labels pointed into — passages, sources,
  citations, argument graphs — and did not recover the labels. The
  resolved set is not in these registries in any form this seat
  could find, and I looked with my own queries, not the siblings'.
  Nothing was padded, promoted, or relabelled anywhere: every zero
  in this operation was reported as a zero.
- The remaining path is the one the hunt already named:
  regeneration from the surviving passages + proposals (the
  recovered registries now make that materially easier — the
  pre-v2 registry is readable again), tier and validator caveat
  intact. That decision is the gate's, not this seat's.

All assigned verification work is complete: every landed sibling
claim confirmed or (in one trivial prose omission, §5c) noted;
originals proven untouched at the start, middle, and end of the
surgery (§1).
