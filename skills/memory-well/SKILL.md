---
name: memory-well
description: Check exact past exchanges with Cody before stating what he said, decided, or corrected.
---

# Memory Well

Use `well` before asserting any past fact about what Cody said, decided, or corrected. The installed command lives at `~/workspace/custom-skills/memory_well/bin/well`.

## Required lookup

1. Run `well status`. If `head_seq` is `0`, say the well is empty and historical lookup is unavailable. Do not say `no record found` or imply the exchange did not happen.
2. If `index_stale` is true, say lookup is unavailable until the index is rebuilt. Do not present search results as complete.
3. Run `well about <topic words> --speaker cody --json`.
4. Read every returned quote with its fidelity, citation, and sensitivity marker.
5. Use only exact text from a `verbatim` or `transcript` hit as a quote. Attach that hit's citation to the quote.
6. Label transcript-derived quotes as transcript-grade. If the source text matches a dictation-garble term in `references/dictation-garble.txt`, keep the quote transcript-grade and state the ambiguity.
7. If the result says `answered_from: paraphrase`, say: `PARAPHRASE ONLY — no verbatim record for this topic.` Do not turn paraphrase into a quote.
8. If a ready, non-empty well finds no turn, say `no record found`. Do not infer that the exchange did not happen. Cite a relevant open gap only when its bounds identify the requested period or source.
9. If `sensitive` is true, do not repeat credential-shaped text. Say the record is marked sensitive and cite it.
10. Treat stale indexes and citations that fail `well verify-cite` as unverified. Check verifier status before describing a citation as verified.

Speakers: new ingest attributes `cody`/`atlas`. Old records may carry
legacy labels (`dither` and the predecessor assistant label); they load
and verify as-is and are mapped to `cody`/`atlas` on read. Querying
`--speaker cody`/`atlas` matches legacy records too, and legacy labels
are accepted as `--speaker` values, mapping to `cody`/`atlas`.

## Commands

```sh
well about <topic words> --speaker cody
well quote <terms...> --speaker cody --on YYYY-MM-DD
well get <seq>
well context <seq> --before 2 --after 2
well verify-cite <seq> <hash-prefix>
well status
```

## Speaker identity

Canonical speaker ids are `cody` and `atlas`. `dither` is Cody's
historical handle — the same person — so `--speaker cody` (or
`dither`) matches rows stored under either label, and each hit still
shows the label it was stored with. `juno` is the predecessor agent:
a different person from Atlas. Atlas is not Juno; `--speaker atlas`
never returns Juno's turns and `--speaker juno` never returns
Atlas's. Search Juno's historical turns only by naming `juno`
explicitly. `well about ... --both` adds Atlas's hits as
`atlas_hits`.

Consult the well before using summaries in memory files. Those files may help find a topic, but never establish Cody's exact words. The skill tree's memory leaf points here when a past-memory claim is disputed: resolve the dispute with a well lookup and its source citation.

## Scheduled capture-health monitoring

The brain daemon's `memory_well_capture_health` job invokes `bin/well-health`
at :11 and :41 Pacific each hour, separately from wire-sweep ingestion.
It is inert until `$WORKSPACE/.memory-well-monitor.json` exists with an
absolute `well_home` and positive integer `sweep_interval_seconds` measured
on the runtime. Configure only after confirming the deployed sweep is
independent of this daemon. The age budget is exactly two sweep intervals.
The monitor writes only health metadata to `$WORKSPACE/run/memory-well-monitor.json`
and sends a typed `capture_health` signal through the existing Thalamus bus.
It does not ingest, repair, or advance watermarks. Invariant patrol detects
missing/stale receipts and failed signal publication; the receipt is not
proof of downstream dispatch. Runtime installation and acceptance are separate.

### Health notification consumers

The registered `capture_health` route wakes a Thalamus receiver which reads the latest monitor observation and writes a metadata-only handling receipt in `run/memory-well-thalamus.json`. Delayed notifications do not replay historical state. Ordinary attention gating can suppress a notification; invariant patrol remains independent. Claustrum binds the monitor observation directly and marks stale/missing evidence unhealthy without treating a health check as historical consultation or routing it into emotional/reward pathways. Neither consumer reads the ledger.

### Citation handoff to Hippocampus

`well reference <seq> <full-hash>` returns a structured reference only if its authoritative ledger record, local linkage and current verification status agree and the record is not sensitive. It returns no turn text, and explicitly does not evaluate semantic support. Store only the returned `reference` in a summary's optional `well_refs` list; revalidate and inspect the original evidence before consequential use. `well get` retrieves the ledger record directly rather than a derived index row. Search still requires index freshness and source-level validation.

### Interpreted memory separation (experimental)
The [Mnemonic Membrane](../mnemonic-membrane/SKILL.md) uses interpreted memories for ordinary recall. The existing ledger remains the evidence archive; the new dream review path surfaces only selected verified verbatim references. No existing evidence is deleted.

## Repairing mislabeled speaker rows

Historical rows are never rewritten silently. Rows stored as
`dither`/`juno` under the old mapping may be Cody/Atlas turns, but
the raw role alone cannot prove which era an `assistant` turn
belongs to — that is determined from the row's source provenance,
never guessed. The chain-repair procedure:

1. Identify candidate seqs and their provenance (`well get <seq>`).
2. Dry-run the exact repair and review every change plus the
   predicted head hash; this changes nothing:

   ```sh
   well-ingest repair-speakers --dry-run --relabel <seq>:atlas --relabel <seq>:cody
   ```

   Only `dither<->cody` and `juno<->atlas` transitions are allowed,
   each named explicitly per seq. `speaker_raw` (the source
   evidence) is preserved and an audit entry is appended to the row.
3. If the plan reports external anchors present, stop. Applying
   rehashes the first changed row and every successor, so anchored
   heads and existing citations from that seq onward break. Anchor
   repair needs Cody's explicit approval; the old
   `state/anchors.jsonl` is archived as-is (never edited in place)
   before applying, and the old/new head hashes from the dry-run
   and the apply output are recorded with the archive.
4. Apply the same explicit seqs, then re-verify and re-anchor
   (`well-verify` appends a fresh anchor on PASS) and rebuild the
   index (`well reindex`). Record that citations at or after the
   first changed seq now carry new hashes.
