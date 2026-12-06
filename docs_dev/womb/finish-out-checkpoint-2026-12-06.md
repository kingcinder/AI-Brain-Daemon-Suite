# Womb Phase One and Two finish-out checkpoint (2026-12-06)

Supersedes finish-out-checkpoint-2026-12-05.md; the earlier dated checkpoint remains unchanged.

Checked: 2026-12-06T00:01:23Z
Repository: kingcinder/AI-Brain-Daemon-Suite, main
Checkout: C:/Users/cody/AppData/Local/Temp/biometronic-main-work-92e425
Verified starting main tip before this evidence update: 6e5f3279758d218f1f873c963a684d8d682e31b2
Specification: Womb Phase One and Two Codex prompt §12 and the December 5 finish-out prompt.

## Completed or reverified

- A1–A4, C1, D1–D2, G1–G2 remain closed per the current evidence and reconciliation record. Existing receipts must still be rechecked if affected by later code changes.
- The Womb birth-gate suite passed a fresh 54/54 local rerun on 2026-12-06; receipt: evidence/womb-birth-gate-local-rerun-2026-12-06.json. An earlier full declared-test sweep reported 48/49 with this suite red. The focused rerun now passes. A full local rerun under Git Bash is not valid because the host lacks Linux flock and other utilities; the repository workflow runs on ubuntu-latest. Current main has no GitHub status checks and no Actions run on this tip was found, so CI disposition remains open.
- T18–T21 fixture suites passed 16/16 on 2026-12-05. These are fixture results, not live paired-contact, founding, or succession acceptance.
- W1 production-tokenizer evidence was independently replayed on codypc. The exact source trainer and admitted row hashes matched the supplied training record. The retained tokenizer hash is 848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3, with 32,768 contiguous vocabulary entries and pad id 0. The runtime replay covered 41,584 texts at 1.482569 tokens per whitespace word and passed tokenizer-tamper refusal and padding-mask checks. Full receipt: evidence/a5-tokenizer-independent-verification-2026-12-05.json.
- The A5 certificate validator now rejects malformed checkpoint/evidence SHA-256 values, blank suite versions, and missing or malformed organ measurement entries. Its focused regression and batch tests passed 6/6 using an isolated pytest temp directory. This protects certificate structure; it does not supply scoring instruments or results.
- Commit 89aad5d is on GitHub main but is not deployed to Juno. The Juno identity remains read-only, and the current connection exposes no authorized deployment path.
- Host was DESKTOP-D5EBT8P, Ryzen 7 3700X, 31.9 GiB installed RAM. This replay used CPU and did not consume a 20 GiB training allocation.
- A fresh read-only Juno audit used deployed audit code matching its recorded 725f556-era source. Live state has one gestating member, zero births, zero lineages, and balanced conservation. Both negative controls passed. The latest audit returned not-ok because the live ledger is 375 records at 0dfcc76a… while both Juno-local replicas remain at 349 records at 3aedac67…. Full hashes, findings, and the scratch-only divergence control are in evidence/e1-live-audit-2026-12-06.json.
- C8 live check passed with the explicit deployed WORKSPACE, SKILLS_DIR, and system PATH. OpenClaw resolved to /home/hatch/.local/bin/openclaw. Receipt: evidence/c8-live-daemon-check-2026-12-05.json. This closes C8's environment check only.

## Still open

### A5–A6 and B1–B5

A5 remains open. The supplied A5 package has a December 4 draft certificate and lineage-measurement inventory, not 20 held-out scoring instruments with defined acceptance criteria. No evaluated F0 checkpoint or independent per-organ evaluation results were found. The later verified tokenizer supersedes the draft's claim that no tokenizer exists; it does not supersede the missing checkpoint or scoring suite. Do not turn structural probes or package inventories into scores.

A6 cannot be signed without a valid A5 certificate. B1–B5 remain gated by the freeze and fresh ordered S1–S4 device receipts. The installed GPUs are NVIDIA Quadro K600 and AMD Radeon RX 5700 XT; this checkpoint ran no GPU work and grants no device qualification.

### E1–E2

Juno currently exposes two stale Juno-local replica directories in womb-paper-locations.json. The versioned_remote files match the private repo root files at kingcinder/womb-ledger main commit e8f5adf1391a9645efadcfc18a1fe867bb9fd67c, verified by identical Git blob hashes. The 2026-12-06T00:01:23Z audit found both replicas at 349 records (head 3aedac67…) while the live ledger has 375 (head 0dfcc76a…). Conservation and both negative controls pass; reconciliation refuses both stale replicas. The approved vps.py driver cannot read the root-owned /home/hatch/.ssh/known_hosts_vps path as Juno. Direct Oracle VPS provenance remains open; no key ACL was weakened and no synchronization was done through the read-only identity. Receipt: evidence/e1-live-audit-2026-12-06.json.

### C2–C7, D3–D5, T18–T21 live, E3–E5, F1–F5, G3

Live member, lineage, reciprocal-dispatch, starvation/reset, recall/re-screening, signed mode, twin development, birth, and succession evidence remains open per evidence/t1-t21-acceptance-map.md. C8's requested daemon environment check passed; it does not complete the other C drills. The last recorded live state had one gestating member and zero births. Fixture passes do not authorize a live gate act. D3 still requires an independently adjudicated replacement resolved tier; candidate-tier admissions remain candidate-tier.

E3 signed mode act, E4 reserved decision, and E5 birth decision remain reserved. F1–F5 founding, sealed evaluation, and succession remain gated by the missing prebirth qualification. Ask Dither for the actual birth decision only when all prebirth gates pass. G3 is closed for evidence-index acceptance: every T1–T21 row and each A1–G3 group now has an evidence disposition, with reserved decisions and open outcomes recorded in this checkpoint and the acceptance map. Overall finish-out remains incomplete.

## Next required inputs

1. Supply the approved sealed held-out suite for each exact registry organ, including suite version, scoring rule, pass criteria, and data hashes; name the independent evaluator.
2. Supply or authorize the F0 training recipe and input checkpoint/config required by A5, with the intended device and 20 GiB RAM allocation. Do not dispatch unqualified GPU work.
3. Restore or identify the approved vps.py invocation and the direct Oracle ledger path so E1 can hash, sync, reconcile, and run its negative control back-to-back.
4. Provide independently adjudicated resolved-tier labels for D3. Keep the original shortfall and the candidate-tier lot history.
5. Provide an authorized deployment path for the main-only A5 validator guard, without changing the Juno audit identity's read-only scope.

The detailed task-by-task owner, test, evidence, and missing-proof map is docs_dev/womb/evidence/t1-t21-acceptance-map.md. This checkpoint records the current blockers; it does not mark the entire finish-out complete.
