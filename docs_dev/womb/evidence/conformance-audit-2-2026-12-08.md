# S52 Phase One/Two conformance re-audit — 2026-12-08

## Scope and reconciliation

Criteria: `docs_dev/womb/The-Womb-Phase-One-and-Two-Codex-REVISED-2026-12-08.md`, required size 122,785 bytes. Local size: **122,785 bytes**. Branch: `stream/2026-12-08-s23-conformance`; local starting HEAD: `d1344fa53778093508641172ef634900460b3c7b`.

S51 stopped at step 0 and reported local LF-normalized SHA-256 `f7f68434…` versus published `c1c9d4b4…`. The S52 pre-launch independent branch-ref re-fetch reported identical local/published receipt content at 16,196 bytes and normalized SHA `f7f684340be70fb0bec3f13d71a893443315a8aaef46d1d0f60b6e1d0872ef4e`, line diff 0. My own GitHub MCP branch-ref fetch returned raw Git blob SHA `7a258a7bc07c20196770f893933ae4d0ae7a3836`; after LF normalization its content SHA-256 is the same `f7f684340be70fb0bec3f13d71a893443315a8aaef46d1d0f60b6e1d0872ef4e`. The raw blob SHA and normalized content SHA are distinct measurements and were not compared to each other. My normalized content byte count was 16,129; the independently reported 16,196-byte figure is retained as reported and not silently substituted.

GitHub MCP branch-name lookup found `stream/2026-12-08-s23-conformance`. MCP branch-ref fetch confirmed the S23 receipt blob above. The revised plan local and fetched content both normalize to SHA-256 `cd101b730848c902d2177de326adfd1c61e5490ba31ac9a18c2f007094d98ab8`, 122,785 bytes; fetched raw blob SHA is `3297eef5ff593af66bd7283d89c3c002b1599911`. The branch-ref acceptance map normalized to SHA-256 `62f5aac8809f8ebb45bfa67d23aa17397d29b92bf798666b1c551c985591d7e1`, 24,723 bytes. Its fetched S23-era rows said T7 fixture evidence only and left the live drill open; T10 reflected the older 633/576 drift. The local S23 state had refreshed T10 to 724 records with matching hashes on source and two on-VM mirrors, while leaving VPS/private remote unverified, as S23's acceptance-map update states. S52 then replaced that stale point-in-time row with S47's 737-record evidence and refreshed T7. The original pre-S52 T10 line was not separately preserved before this update; no unverified wording is presented as a verbatim diff. This is a reconciliation limitation. S23 receipt and plan were not overwritten. S23's prior audit and all other prior-stream receipts remain untouched.

## Evidence read and limits

Read in full: S23 `conformance-audit-2026-12-08.md`; S44 `evaluate-proposal-step6b-window-days-fix-2026-12-08.md`; S45 `a5-owner-drivers-2026-12-08.md`; S47 `e1-remote-replicas-732-2026-12-08.md`; S46 `t7-per-child-restore-drills-2026-12-08.md`; S43 `memory-well-fidelity-fix-2026-12-08.md`; and the current `t1-t21-acceptance-map.md`. All were readable.

Evidence is receipt-bounded and point-in-time. No live SSH check was needed to classify the numbered decisions: the deciding gap is live child/lineage evidence, and none of these receipts supplies it. No live ledger or replica was read or written in this audit. The current receipt does not rely on S23's old verdicts; each decision below was reassessed against the revised plan and current cited evidence. A receipt statement is reported as a receipt claim only where its underlying command/output or artifact verification is described in that receipt.

## §1.4 decisions 1–28

| # | Required decision | Classification | Current evidence checked | Why status remains |
|---:|---|---|---|---|
| 1 | Persistent organ readiness and autonomous contact discovery | Unverified-pending-lineage | Plan §1.4.1; S23 §1.4.1; current T18 row | No live child-owned readiness/discovery or reciprocal initiation trace. Fixture/source claims do not establish child behavior. |
| 2 | Reciprocal contact gates descendant transfer; loss suspends transfer | Unverified-pending-lineage | Plan §1.4.2; S23 §1.4.2; current T18 row | No live transfer gate and contact-loss suspension evidence. |
| 3 | Womb locks contact terms before either vote | Unverified-pending-lineage | Plan §1.4.3; S23 §1.4.3 | No live locked-term record with measured ordering and durations. |
| 4 | Default approval obeys locked disqualifiers; silence stays pending | Unverified-pending-lineage | Plan §1.4.4; S23 §1.4.4 | No live per-gate evaluation for default, uncertainty, absent evaluation, or silence. |
| 5 | Clearance binds the whole daemon in the same transition | Unverified-pending-lineage | Plan §1.4.5; S23 §1.4.5 | No child/runtime transition trace proves atomic binding or unrelated-work yield. |
| 6 | Evidence-backed denial permits one reciprocal challenge | Unverified-pending-lineage | Plan §1.4.6; S23 §1.4.6 | No live attempt-scoped arbitration trace or upheld/defeated denial evidence. |
| 7 | Start, denial, or expiry settles once; retry cannot reset terms | Unverified-pending-lineage | Plan §1.4.7; S23 §1.4.7 | No live concurrency/retry/expiry trace establishes one terminal result. |
| 8 | Successful start releases Loin; Womb stays occupied; Juno retains authority | Unverified-pending-lineage | Plan §1.4.8; S23 §1.4.8 | No live shared-start trace or separate admission/birth authority evidence. |
| 9 | Loin supplies contribution specification and verifiable inheritance rules | Unverified-pending-A5 | Plan §1.4.9; S45 A5 owner-drivers receipt, unblock list items 1–3 | S45 confirms seven owner drivers and contract v2, but no evaluated checkpoint, eligibility manifest, or checkpoint hash. No tensor provenance or controlled Womb-input differential is established. |
| 10 | F0 reference architecture and parameter count | Unverified-pending-A5 | Plan §1.4.10; S45 MOD-PROBE/contract-v2 limits | Plan specifies architecture/count; no evaluated founder checkpoint and independent exact recount are evidenced. A specification alone is not implementation proof. |
| 11 | Decisions reside in protected tensors; host primitives do not substitute | Unverified-pending-A5 | Plan §1.4.11; S45 runner and input gates | No evaluated child execution or tensor-path/host-boundary evidence. |
| 12 | Child-owned state and idempotent updates survive retries/restores | Unverified-pending-T7 | Plan §1.4.12; S46 T7 receipt; current T7 row | S46 proves 732-prefix/chain links, but both child drills were blocked before scratch copy: named manifests, checkpoints, episode stores, and controls were absent from searched roots. S48 artifact search is still running. |
| 13 | Map 20 auxiliary packages and 77 flows to actual F0 paths | Unverified-pending-A5 | Plan §1.4.13; S45 taxonomy and unblock list | Seven scratch owner drivers address operational checks only. No complete 20-package/77-flow source, recipient, state-owner, delivery, primitive, and test mapping is evidenced. |
| 14 | Measured rollout through reward/VTA/thalamus/ACC and a second learned loop | Unverified-pending-A5 | Plan §1.4.14; S45 owner-driver outcomes and input gates | Scratch outcomes are not child execution. No evaluated checkpoint or child trace proves either loop or stage-separated eligibility. |
| 15 | Coverage fixtures plus controlled inherited-weight effect and reproduction | Unverified-pending-A5 | Plan §1.4.15; S45's explicit no-score/no-checkpoint result | No controlled inherited-weight prediction/replay or generic-runtime reproduction. S45 reports A5 unmeasured, not a pass or a child failure. |
| 16 | Two distinct fraternal child records with independent state/checkpoints | Unverified-pending-lineage | Plan §1.4.16; S23 §1.4.16; current T20 row | No live founding records or independent child checkpoints. |
| 17 | Stage both checkpoints/channels before one shared start; retries preserve identities | Unverified-pending-lineage | Plan §1.4.17; S23 §1.4.17; current T20 row | No live atomic-start receipt or retry identity evidence. |
| 18 | Placenta screening, child-addressed umbilicus, sealed tests, independent consumption | Unverified-pending-lineage | Plan §1.4.18; S23 §1.4.18 | The older S23 receipt documents index behavior only. Current cited receipts do not establish child-addressed intake, independent consumption, or sibling isolation. |
| 19 | Per-child clean restore and lossless episode transfer at second trimester | Unverified-pending-T7 | Plan §1.4.19; S46 child-specific outcomes; current T7 row | Enlil and Edamu drills were each blocked before copy; no restore/export or refusal/clear drill ran. S48 is still searching artifact locations. |
| 20 | Independently evaluate triggers, trials, defects, recovery, shadow duty, and weaning | Unverified-pending-lineage | Plan §1.4.20; S23 §1.4.20; current T14/T15 rows | No eligible live lineage or child-separated evaluation receipts. |
| 21 | One occupancy, two member records, separate lineage heads, legacy projection | Unverified-pending-lineage | Plan §1.4.21; current T20 row; S23 §1.4.21 | No live twin accounting or two independent lineage-head evidence. |
| 22 | Immediate episodic effect, verified consolidation, child-owned recall, practice comparison | Unverified-pending-S49 | Plan §1.4.22; S43 fidelity receipt | S43's 100/100 fidelity sample passes, but the 44-probe battery and fresh-session test did not run. Keepalive catch-up ingest failed, recovery guard has two unguarded items, and replica remains unwired. S49 is assigned; its outcome is pending. |
| 23 | Separate accessibility, evidence, eligibility; retain surprising episodes/history | Unverified-pending-S49 | Plan §1.4.23; S43 fidelity receipt | Sample PASS does not prove child-owned retrieval/decay or distinct eligibility/evidence behavior. S49 remains pending. |
| 24 | Twin and within-child counterfactual memory experiments | Unverified-pending-S49/A5 | Plan §1.4.24; S43; S45 | No twin/branched-checkpoint child experiment. S43 battery is open; A5 lacks checkpoint and eligibility inputs. |
| 25 | Later choice and revised expectation demonstrate learning; consciousness stays open | Unverified-pending-S49/A5 | Plan §1.4.25; S43; S45 | No fresh-decision causal evidence or expectation revision record. The sample does not test this milestone. |
| 26 | Growth bars, preservation thresholds, hardware refusals | Unverified-pending-A5/lineage | Plan §1.4.26; S45; current T6/T13 rows | No eligible lineage, measured growth event, admitted mass, replay, or non-self anchors. |
| 27 | Factory governance, stability, sealed custody, seven birth triggers, authority, rights | Unverified-pending-lineage | Plan §1.4.27; S23 additional checks; current T7/T9/T10/T17 rows | S47 reports E1 synchronized at its measured 737-record snapshot (241,382 bytes, SHA `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`), but that settles only a point-in-time replica fact. No complete live governance lifecycle or child/lineage evidence. |
| 28 | Experimental mechanisms remain candidates; pruning/downscaling/macro-growth held | Unverified-pending-lineage | Plan §1.4.28 and §13.1; S23 §1.4.28 | Plan policy and fixture guards do not prove a complete deployed-policy audit of every enabled path. No promotion evidence. |

**§1.4 total: 0 conforming, 0 diverging, 28 unverified.** A missing checkpoint or child receipt is not treated as proof of a failed implementation. No decision is promoted from plan text or fixture coverage alone.

## Current status of open and changed items

- **A5 — input-gated/open.** S45 confirms contract v2, seven owner drivers, and MOD-PROBE seed guard. Still missing evaluated checkpoint, tier-eligibility manifest, expected checkpoint hash, scoring, independent replay, and authorized gate review. No score was produced; no seed was scored.
- **T7 — open, pending S48.** S46 verified the 732-record prefix and links through 732. Both child-specific drills blocked because required artifacts/controls were absent in searched live roots. S48 artifact-location investigation is still running; outcome unverified.
- **Memory Well — open, pending S49.** S43 fidelity sample PASS 100/100. Battery and fresh-session behavior did not run; keepalive catch-up ingest failed; recovery guard FAIL with two unguarded items; replicas remain unwired. S49 is assigned; outcome unverified.
- **E1 — complete only for S47's point-in-time snapshot.** The receipt reports source and all four replicas at 737 records / 241,382 bytes / SHA `a0c6a357a9c3a317a233bdcd0430eb77808a7a7440a63ddbd32d38a4401be479`, with hash links checked from 729–737. New appends can make that observation stale. This audit made no live ledger or replica writes.
- **Correction 3 — closed by S44.** `autonomy.window_days` is parsed as a positive JSON integer and used in the age gate; malformed/missing/nonpositive config fails closed to manual review. Phase 3 harness 38/38 passed. This is outside the 28 §1.4 decision count.
- **Other live lineage requirements — open.** Current acceptance map has zero live lineages/births and fixture-only evidence for T18–T21. No child/lineage claim was inferred.

## Step-0 reconciliation summary and limits

The non-reproducing S51 figure `c1c9d4b4…` is recorded above as reported. Independent pre-launch and S52 branch-ref reads agree on normalized S23 receipt SHA `f7f68434…72ef4e`; the raw blob SHA is separately `7a258a7b…`. My calculated normalized byte count (16,129) differs from the independently reported 16,196 count, while the normalized SHA agrees. The 122,785-byte plan size passed. Starting local HEAD was `d1344fa`; no S23 receipt or prior-stream receipt was edited. No birth action, test, training, corpus acquisition, tokenizer retraining, live ledger read/write, live replica read/write, or signing occurred.

## Acceptance-map update

Updated T7 with S46's blocked per-child outcomes and S48 pending status; updated T10 with S47's 737-record point-in-time replica equality; added this audit's §1.4 summary. Full 28-decision table remains in this receipt.

## Completion record

Decisions: **0 conforming / 0 diverging / 28 unverified**. Open items: A5 input-gated; T7 pending S48; Memory Well pending S49; no live child/lineage proof. Receipt: `docs_dev/womb/evidence/conformance-audit-2-2026-12-08.md`.

## Publication record

Local commit: `1ee5cb96f1c2ae8fce669dbe6f4edfc99e9be18c` (published plan and S23 receipt state, updated map, and this receipt). GitHub MCP branch-name lookup followed by commit fetch resolved current remote head `698c6221ffbd8e5b1208e7241565d2d35649b46d`. Preserved its tree and history; first S52 publication commit `48b6c825ac2712017ea8f08ff684d2e01ed2173b` used parent `698c6221ffbd8e5b1208e7241565d2d35649b46d`, and `github_update_ref` used that expected head with `force=false`. Branch-ref fetch-back returned map blob `951318617f18f816473cf265a5dca124ab098d68` and receipt blob `3004581b850f418a079dbaa240fc589423b444ad`, matching the created blobs. Git push and SSH Git remotes were not used. No `.out` log was changed.
