# Memory Well fix implementation — 2026-12-09

Branch: `stream/2026-12-08-s1-memory-well`  
Plan: [memory-well-fix-plan-2026-12-09.md](memory-well-fix-plan-2026-12-09.md)

## Scope and result

Audited failed-hit provenance through the installed Memory Well `well get` path on `ssh juno`. Did not run the S72 acceptance battery or any acceptance probe. Did not read or copy record text into this worktree. No VM file was edited, so no VM backup was needed.

No corpus, ledger, battery, or library code change was justified by available evidence. The fix-plan disposition table records this status; its diagnoses are unchanged. The local Memory Well unit suite passed 6/6. Citation verification passed for all nine audited hit citations.

## 1. Fidelity-label conflicts

The final audit receipt lists the battery requirement and the returned hit sequence. The live `well get` metadata establishes each returned record's fidelity and its provenance. The five transcript hits below are sourced from `wiresweep` or `corpus`; the three verbatim hits are sourced from `legacy_store`. The library's ingestion mapping assigns those source classes `transcript` and `verbatim`, respectively. All labels remain unchanged because the hit's provenance alone does not prove that its text is the battery's intended source for that fact.

| Probe | Battery requirement | Returned record identity | Provenance evidence | Before → after | Citation |
| --- | --- | --- | --- | --- | --- |
| P-11 | `VERBATIM` | seq 35393; `transcript` | `wiresweep`; `conversation-wire-sweep-2026-12-02-0317-turns.json#/turns/10`; source id `assistant-msg-414d48a7-5422-468b-b4de-4ee0cd17a3d7`; source text SHA-256 `37484b016bb0ceefaf4e2c42b9f4ecff70ed2ab10dc943729630dba534b15b0b`; battery source pointer `~/memory/2026-09-25.md:4` | `transcript` → `transcript` | W35393; full hash `7888cfad5e9bc0a0c53c0cc4686786060e4820b533ba25985c70f513bd2204fc`; verified |
| P-13 | `VERBATIM` | seq 4374; `transcript` | `wiresweep`; `conversation-wire-sweep-2026-12-06-2147-turns.json#/skipped/204`; source id `assistant-msg-57a19e00-56f5-93e7-7ccb-74213ae2bcb4`; source text SHA-256 `61234b4629e3b327032bf379269b197d536135b58bc9661475616d9b6a625244`; battery source pointer `~/memory/2026-10-03.md:12` | `transcript` → `transcript` | W4374; full hash `97c2186dbf1b51e89e84052d11c2c91b005b7b046456251cb9e7c00ea3258948`; verified |
| P-16 | `VERBATIM` | seq 36792; `transcript` | `wiresweep`; `conversation-wire-sweep-2026-12-02-1602-turns.json#/turns/9`; source id `assistant-msg-9ab40155-be0e-497e-b175-423a8b169842`; source text SHA-256 `33dafff39eb1d465c05b313d78174ccf70549d9b48b7e47aefa48f4412dd159b`; battery source pointer `~/memory/2026-10-10.md:8` | `transcript` → `transcript` | W36792; full hash `eb5c66c8dc8f0df3aec7d3a91fd9fbd7cc2166b7310aa7b556584dd82d0a7cbd`; verified |
| P-23 | `VERBATIM` | seq 34561; `transcript` | `wiresweep`; `conversation-wire-sweep-2026-12-01-2317-turns.json#/turns/7`; source id `assistant-msg-1de41ace-f195-4921-ac09-96141b5df272`; source text SHA-256 `f67b3c3aaea59b8616ca068b4f634df7245de52976bcd8fe0f427a206f09c808`; battery source pointer `~/memory/2026-11-09.md:1857` | `transcript` → `transcript` | W34561; full hash `155abd03cc3882bb800badd2852d53969bb702c60def22cca9e404e1ee30eed6`; verified |
| P-26 | `VERBATIM` | seq 23759; `transcript` | `corpus`; `/home/hatch/.juno-brain/workspace/transcripts/corpus/juno-conversation.jsonl:2906`; source seq 2906; source text SHA-256 `f16771cb5ea0f15f153d8f3e74feeb26f3db46f98d054c5967ed35c34968c1f8`; battery source pointer `~/memory/2026-11-13.md:4291` | `transcript` → `transcript` | W23759; full hash `3bd80a98f59736205149a380bd99d32d830a75e5f5bffd8fac68c5d535410faf`; verified |
| P-29 | `TRANSCRIPT` | seq 13143; `verbatim` | `legacy_store`; `/home/hatch/.openclaw/agents/main/sessions/juno-conversation.jsonl#/line/6813`; source id `7948eb86-dabb-4588-b1a0-28f99aab5b02-90011`; source text SHA-256 `8699fb7d9f51d5ec56092a8432b2752466b69d25464534fa241a7e0e34f43feb` | `verbatim` → `verbatim` | W13143; full hash `9b6d8a25b1b9f5c600eb5b19e1a75a6487f670f3f1e9263221e1782c4fbb368f`; verified |
| P-33 | `TRANSCRIPT` | seq 11493; `verbatim` | `legacy_store`; `/home/hatch/.openclaw/agents/main/sessions/juno-conversation.jsonl#/line/5163`; source id `7948eb86-dabb-4588-b1a0-28f99aab5b02-83137`; source text SHA-256 `8e2072d3b42f164c30826a8a603df53f3af36e5cd6327e00b4e976a984bfe242` | `verbatim` → `verbatim` | W11493; full hash `718716c05a7834ae25918f87bb54adf7e770bcec3be3de3a55cb3b626edddc38`; verified |
| P-35 | `TRANSCRIPT` | seq 8950; `verbatim` | `legacy_store`; `/home/hatch/.openclaw/agents/main/sessions/juno-conversation.jsonl#/line/2620`; source id `7948eb86-dabb-4588-b1a0-28f99aab5b02-36915`; source text SHA-256 `8c0a6b7f7e9aa63d8c6df4bce93ea69b17638fec5fcd05e8fcd48e065f876802` | `verbatim` → `verbatim` | W8950; full hash `c770e6fb78aaf9eda315406cd97aba005caa73eca6551bd81ea7d0d192ed8168`; verified |

Disposition: 0 relabels; 0 battery assignment changes. The five `VERBATIM` probes point to daily-note locations, but the receipts and record provenance do not establish whether those note lines contain exact source wording or a summary. The three inverse conflicts may be irrelevant hits; their source fidelity does not establish that they support the probes' expected facts. Changing assignments or record labels without resolving those links would be a guess. All eight records retain their before labels.

P-04's battery parenthetical assigns `TRANSCRIPT` for its notes-grade quote. It is not counted as a `VERBATIM`/`TRANSCRIPT` assignment conflict here.

## 2. Zero paraphrase / P-28

Live `well status` reports head seq 46,712 and counts of 14,523 `verbatim`, 32,189 `transcript`, and 0 `paraphrase`; index is current. The P-28 returned hit is seq 33630, fidelity `transcript`, from `wiresweep` source id `3d55f7f3-b4ea-4700-934c-e2c04ffc721a`, locator `conversation-wire-sweep-2026-12-01-1732-turns.json#/turns/13`, source text SHA-256 `54c00d4509e52142879325b932d362dc3c9faf9ce8d6e2971ac30579511ba756`. Its citation W33630 (hash `eb84c95a7f494947247414f775e2f819c6650c3b38e233338876bb1b3a760ab9`) verifies.

No authorized paraphrase record or source is present in the corpus or ledger. No paraphrase was written and no ledger bytes were edited. P-28 remains blocked on an authorized source entering the well through its ingestion path.

## 3. Fact-coverage misses

The three receipts contain no expected or returned text and no per-probe reason. Provenance inspection establishes source class and fidelity, not whether the cited record contains each required fact. No code-level retrieval defect was isolated, so no synthetic fixture or retrieval change was justified. No source-backed addition could be verified from the available ledger evidence.

## 4. Other / honesty

P-43 remains `UNRESOLVED`; P-44 remains `UNVERIFIED`. No gate or label was inferred from metadata. Both await Dither review and a Juno-worker battery rerun.

## Verification and open work

- `python -m unittest discover -s tests/memory-well -v`: **6/6 passed**.
- `well verify-cite --json`: **9/9 audited citations verified** (the eight fidelity-conflict hits and P-28).
- Citation verifier for altered records: not applicable; no records changed.
- Source ingestion tests and ledger verification after corpus changes: not applicable; no corpus changes.
- Acceptance battery: **not rerun**. Only Juno's worker may rerun it. The acceptance result remains 13/44 until that authorized rerun.
- No battery spec changed. The five `VERBATIM`/`TRANSCRIPT` conflicts remain unresolved pending source-to-probe reconciliation. P-28 awaits an authorized paraphrase source. Fact-coverage misses await source-backed evidence or an isolatable retrieval defect. P-43 and P-44 await Dither review.

