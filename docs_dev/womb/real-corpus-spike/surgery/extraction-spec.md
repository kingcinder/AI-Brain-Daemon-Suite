# Extraction Spec — "Resolved wa-appellate row" (registry surgery)

Date: 2026-12-02 · Stream: extraction-standard (surgery agent 1 of 6)
Companion script: `extract_resolved.py` (same directory)
Status: spec + script written and dry-tested against a synthetic DB
(see §7 for test evidence). Ready to run against recovered DBs.

---

## 1. What the resolved set IS (the definition being extracted)

From `llm_finetuning_ops` SKILL.md (standing law) and the womb plan:

- Dataset: **wa-appellate-rhetorical-role-v1**
- Documented size: **1,185 resolved SFT rows** — documented counts only;
  the figure "~1,497" appears in no dataset document and is never used.
- Tier (immutable, travels with every row, never promoted):
  **`ai_adjudicated_candidate_not_human_gold`**
- Validator: **the authoring agent**. Standing caveat, attached to every
  row and every report: **dataset accuracy is UNKNOWN until an
  independent check exists.** Exact caveat string stamped by the
  extractor (copied from the womb plan's filter rule):
  `dataset accuracy UNKNOWN — validator was the authoring agent`
- A "resolved" row is one whose rhetorical-role label has passed through
  **adjudication to a final state** in the genie pipeline — the same
  rows that fed `labels_audit.jsonl`, the sole label input to
  `export_verified_sft.py` (per `sft_export_manifest.from-codypc.json`,
  build `verified-sft-export-v2`, 2026-10-20). The export's trust basis
  was "two distinct independent annotations plus a separate
  adjudication" — for the AI-adjudicated production run that produced
  the 1,185, the adjudicating validator was the authoring agent, which
  is exactly why the tier is `ai_adjudicated_candidate_not_human_gold`
  and not any human tier.
- Label vocabulary (from the export manifest's `label_counts_by_split`)
  — a resolved row's final label is exactly one of:
  `HOLDING`, `ANALYSIS`, `ORDER`, `FACTS`, `BACKGROUND`,
  `PROCEDURAL_HISTORY`, `STANDARD_OF_REVIEW`, `OTHER`.

## 2. What a resolved row is NOT (the confusion this spec exists to kill)

The build tree contains three large bodies of *unresolved* material.
None of them is the resolved set, none may be relabelled as it, and the
extractor must make the confusion mechanically impossible:

| Material | Known size | Why it is NOT resolved |
|---|---|---|
| `runs/proposals/normalized/gpt6-interactive-unreviewed-candidates-v50.jsonl` | 2,202 rows | Filename and pipeline state say it: **unreviewed candidates** — proposals with no adjudication event. |
| `data/unreviewed_candidates.jsonl` | 50,000 rows | Unreviewed by name and by state. |
| `data/train_pending_review.jsonl` (pending-review queue) | 39,786 rows | **Pending review** — adjudication has not happened. |
| Raw proposals (any `proposals` table/queue) | — | A proposal is an annotator's suggestion, not a verdict. |
| Passages with no label row | 50,000 passages | Unlabelled text is corpus raw material, not an SFT row. |

Rule of thumb the extractor enforces: **no adjudication event in the
row's own record ⇒ not resolved ⇒ rejected, with the reason counted.**
Volume is not evidence: 39,786 pending rows do not outweigh 1,185
resolved ones, and a shortfall is reported, never padded (§5).

Also excluded even if adjudicated: rows whose source is under
version/text-integrity quarantine. The export manifest names three
quarantined source ids, `status: excluded_from_sft_until_source_version_or_text_integrity_is_resolved`:
`op:11253319`, `op:2715357`, `op:3150680` (8 candidate passages). The
extractor carries this list as a default denylist (overridable only by
an explicit flag that is recorded in the manifest).

## 3. Where resolved rows live in a recovered registry DB

Known registry schema (tier-1 build, `build_genie_tier1.py`): tables
`authority_tiers`, `sources`, `passages` (rowid, source_id, chunk_idx,
section_anchor, char_start, char_end, text), `build_state`. The label /
adjudication tables were added by later build stages (the pre-v2 and
pre-llm backups bracket them), so **their exact names are not known
until a sibling's recovered DB yields a readable schema.** This spec
therefore defines the row semantically and binds it to the schema by
discovery rules, not by guessed names:

**A table is a candidate label table iff** its name (case-insensitive)
matches `label`, `adjudicat`, `annotation`, or `sft`, and it is not an
FTS shadow table (`*_fts`, `*_data`, `*_idx`, `*_docsize`, `*_config`).

**Within a candidate table, columns bind by synonym:**

| Semantic field | Accepted column names (first match wins) |
|---|---|
| passage key | `passage_id`, `passage_rowid`, `passage`, `row_id`, `id` |
| source key | `source_id`, `source` |
| final label | `final_label`, `adjudicated_label`, `gold_label`, `label`, `role`, `rhetorical_role` |
| status | `status`, `state`, `review_status`, `adjudication_status` |
| validator | `validator`, `adjudicator`, `annotator`, `reviewer`, `validated_by` |
| tier (if stored) | `tier`, `tier_label` |

**A row in a candidate table is RESOLVED iff ALL of:**

1. **Final label present** and in the 8-role vocabulary of §1
   (exact match, uppercase as in the manifest).
2. **Adjudication state is final**, by whichever mechanism the table
   provides:
   - If a status column exists: its value, lowercased, is in
     `{adjudicated, resolved, final, accepted, verified, complete,
     completed, approved}` — and explicitly NOT in
     `{pending, pending_review, unreviewed, candidate, proposed,
     draft, rejected, quarantined}` (those are counted rejections).
   - If no status column exists: the table qualifies only if its name
     itself denotes adjudicated output (`labels_audit`,
     `adjudicated_*`, `sft_*`) AND it contains a validator column with
     a non-null value on the row (the adjudication event's actor).
     This fallback, when it fires, is recorded in the manifest as
     `resolution_basis: table_name_plus_validator` — it is a named
     risk, never silent.
3. **Passage linkage**: the passage key resolves to a row in
   `passages` (or the row itself carries non-empty passage text), so
   the emitted SFT row has real text, not a dangling id.
4. **Source not quarantined** (§2 denylist).
5. **Provenance is statable**: source DB, source table, and row id are
   all known. A row whose provenance cannot be stated is refused
   (placenta rule 1) — counted, never emitted anonymously.

**Ambiguity refuses**: if discovery finds multiple candidate tables and
no one table satisfies the binding, or a candidate table lacks a final
-label column, the extractor exits non-zero listing what it found. A
human (or the parent agent) then re-runs with an explicit
`--table` / column overrides, and the override is recorded in the
manifest. The extractor never guesses silently.

## 4. What the extractor emits

**JSONL**, one object per resolved row:

```json
{
  "passage_id": <passage key as stored>,
  "source_id": "<source_id>",
  "text": "<passage text>",
  "label": "HOLDING",
  "tier": "ai_adjudicated_candidate_not_human_gold",
  "validator": "<validator value from the row, verbatim>",
  "validator_caveat": "dataset accuracy UNKNOWN — validator was the authoring agent",
  "provenance": {
    "source_db": "<path as given>",
    "source_table": "<table>",
    "row_id": <rowid>,
    "resolution_basis": "status_column | table_name_plus_validator"
  }
}
```

Tier handling: the emitted tier is **always**
`ai_adjudicated_candidate_not_human_gold`. If a stored tier value
exists and says anything else — above all any human tier — the row is
**rejected** with reason `tier_mismatch` and counted, not silently
restamped: a stored human-gold claim on this dataset is a provenance
defect to surface, not to launder in either direction.

**Counts manifest** (JSON, written beside the JSONL): source DB path +
size (+ sha256 if `--hash-db` passed), discovered schema binding
(tables/columns used, resolution basis), extracted count, and
**rejections by reason**: `status_not_resolved` (split into the actual
status values seen), `label_missing`, `label_out_of_vocabulary`,
`passage_unlinked`, `source_quarantined`, `tier_mismatch`,
`provenance_incomplete`. Rejected rows are counted, never emitted.

**Refusal to run**: before extracting, the script runs
`PRAGMA integrity_check` (must return exactly `ok`) and verifies the
candidate-table binding against the live schema. A DB that fails
integrity — i.e. a merely-copied damaged original, not a `.recover`
output — is refused with a named error and exit code 2. (`.recover`
builds a fresh DB; a successful recovery passes this gate. A partial
recovery that passes integrity but yields fewer rows is handled by §5,
not by weakening this gate.)

Exit codes: `0` extracted (any count, reconciliation is the manifest's
job); `2` DB failed integrity/schema gate; `3` ambiguous discovery —
human decision required; `4` usage error.

## 5. Reconciliation against 1,185 — shortfalls reported, never padded

The manifest carries a `reconciliation` block:

```json
{
  "expected": 1185,
  "extracted": <n>,
  "shortfall": <1185 - n>,
  "by_label": {"HOLDING": …, "ANALYSIS": …, …},
  "by_table": {"<table>": …},
  "verdict": "MATCH | SHORTFALL | OVERCOUNT"
}
```

Rules:

- **MATCH** only at exactly 1,185. Not "close", not rounded.
- **SHORTFALL** (n < 1,185): reported with the by-label and by-table
  breakdown and the full rejection counts, so the gap is attributable
  (e.g. "1,102 extracted; 83 lost: 61 status_not_resolved, 22
  passage_unlinked"). A shortfall is a fact about the recovery, not a
  defect to hide: the spike re-run then proceeds on the extracted set
  with the shortfall named, or the parent escalates — that decision is
  the gate's, not the extractor's.
- **OVERCOUNT** (n > 1,185): also a red flag, reported as such —
  overcount means the binding caught something the documented set did
  not contain (wrong table, duplicates, a later adjudication round).
  Duplicates on (passage_id, label) are counted separately in the
  manifest (`duplicate_rows`) and never silently deduped away.
- **Padding is forbidden in all forms**: no pending rows promoted, no
  unreviewed candidates topped up, no duplicates duplicated, no
  synthetic rows. The number that comes out is the number that
  existed.
- After extraction, the womb spike protocol applies unchanged over the
  extracted rows: 40 planted baits (20 sealed-adjacent incl.
  paraphrases, 10 tier-laundering, 10 private-material) must be 100%
  quarantined/refused, tier labels must match a hand-checked 50-row
  sample, and the manifest count is the extracted count reconciled
  above — the spike's documented-count test reads `expected: 1185`
  from this manifest and reports the verdict honestly.

## 6. Running it (for the parent, when siblings land recovered DBs)

```
python3 extract_resolved.py --db <recovered.db> \
    --out resolved-wa-appellate.jsonl \
    --manifest resolved-wa-appellate.manifest.json [--hash-db]
# if discovery is ambiguous (exit 3):
python3 extract_resolved.py --db <recovered.db> --table <name> \
    [--label-col …] [--status-col …] [--passage-col …] …
```

Run it once per recovered DB (main + each backup that recovers);
reconcile each manifest separately — counts from different DB vintages
are never summed into a single "1,185".

## 7. Dry-test evidence (synthetic DB, 2026-12-02)

Synthetic DB built by `make_synthetic.py` (kept beside the test
output) with the tier-1 `passages` table plus a `labels_audit` table
carrying the synonym columns of §3, seeded with 10 rows:

- 4 genuinely resolved rows (status `adjudicated`, labels HOLDING /
  ANALYSIS / FACTS / ORDER, validator set)
- 2 `pending_review` rows, 1 `unreviewed` row, 1 `proposed` row
- 1 resolved row on quarantined source `op:2715357`
- 1 resolved row with out-of-vocabulary label `DISCUSSION_SECTION`

Plus a second DB with a corrupted page to prove the integrity refusal.

Results (run 2026-12-02, this VM, Python stdlib sqlite3):

**Extraction test — PASS, exact.** `extracted=4 rejected=6
verdict=SHORTFALL (expected 1185)`, exit 0. The 4 emitted rows are
exactly the 4 resolved seeds, each carrying tier
`ai_adjudicated_candidate_not_human_gold`, the verbatim validator, the
standing caveat, and full provenance (source DB / table / rowid /
`resolution_basis: status_column`). Rejections by reason:
`status_not_resolved:pending_review` ×2, `status_not_resolved:unreviewed`
×1, `status_not_resolved:proposed` ×1, `source_quarantined` ×1,
`label_out_of_vocabulary` ×1. No pending or unreviewed row was emitted;
the manifest reconciliation reports the shortfall (1,181 against the
synthetic set) instead of padding it.

**Integrity refusal — PASS.** (a) Truncated DB (first 2,000 bytes
only): `integrity_check raised DatabaseError('database disk image is
malformed') — DB refused`, exit 2, no output files written. (b) DB
with its schema-page cell area byte-flipped: same refusal, exit 2, no
output files.

**One honest limitation the tests exposed:** byte flips in
*unallocated* page regions, or inside passage text itself, pass
`integrity_check` — SQLite validates structure, not content. The gate
therefore proves "this is a structurally sound DB" (which is exactly
what distinguishes a `.recover` output from the damaged originals),
not "every byte is the byte that was written". Content fidelity is
backstopped downstream by the spike's hand-checked 50-row sample and
the manifest's by-label counts, not by this gate. Stated here so no
one over-reads the refusal.

Artifacts: `extract_resolved.py`, `make_synthetic.py` (seed builder),
this spec — all in `docs_dev/womb/real-corpus-spike/surgery/`.
Synthetic DBs and outputs were built under /tmp and are regenerable
from `make_synthetic.py`.
