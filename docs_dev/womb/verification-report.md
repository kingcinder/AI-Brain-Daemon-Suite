> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** 'Final Re-Verification' dated 2026-12-01 (run 2026-12-02) predates the ROCm stack-of-record change, Dec 5–7 finish-out, and the current 22-skill roster; 'Final' no longer holds — see later evidence under `docs_dev/womb/evidence/`. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Womb Organ — Verification Report (Final Re-Verification)

Date: 2026-12-01 (run 2026-12-02T07:01Z) · Verifier: independent re-verification stream
Scope: organ 20, `womb-memory` — Placenta Engine governed as a Registry, with a Lineage conscience.
Method: criteria written before looking; every check measured live in this run unless marked
"original run" (numbers reproduced faithfully from the first verifier's handoff).

## Overall verdict: **VERIFIED**

All 11 original checks pass, check 9 is now completed (it was incomplete in the first
verification), and the three defects the first verifier found (D1–D3) are fixed and
re-verified in this run with fresh variants the test suites have never seen.

---

## 1. The original 11-check enumeration

| # | Check | Verdict | Evidence |
|---|-------|---------|----------|
| 1 | Organ scaffolding (SKILL.md, manifest, state, face, read/sync) | PASS | Scaffold shell test this run: "PASS: all five scaffold assertions" |
| 2 | Placenta spike (bait refusal / tier promotions / manifest count) | PASS (PARTIAL, as recorded) | Original run: baits 40/40 = 100% refused/quarantined, tier promotions 0/50, manifest 1,185 == 1,185 on the fallback corpus; real-corpus re-run remains a hard gate before any birth |
| 3 | Gestation contracts + trimester state machine | PASS | Gestation suite in this run's full suite (see §3); T3 freeze-break enforced |
| 4 | Womb-round pipeline + conservation accounting | PASS | Live sweep this run: `conservation=OK` (§5) |
| 5 | Barrier probes + midwife record | PASS | Live probe in state: leaked 0; negative control (weakened filter) leaked 20/40 in original run — the probe can catch a leak |
| 6 | Fine-tuning culmination, fail-closed (birth / sealed-eval / certify) | PASS | Birth-gates shell test this run: PASS=26 FAIL=0; unstubbed birth-run fails closed (§6) |
| 7 | Foundation architecture (growth-designed small LLM) | PASS | Foundation config suite in full suite; seed F0 recomputed honestly at 12,733,696 params (plan's sketch corrected, recorded) |
| 8 | Expansion + function preservation (Net2Net widening, identity deepening) | PASS | Original run measured **max_logit_diff = 2.29e-05** (bar < 1e-4, 256 probes, fp32, eval mode); train-mode negative control fails as designed; expansion suite re-passed in this run's full suite |
| 9 | Wiring + heartbeat checks (daemon row, flows, immune registration, organ count, womb card checks) | **PASS — completed this run** | See §4: heartbeat-check OVERALL PASS, 17/17, including all three womb checks |
| 10 | Automatic growth + experience integration + harness-in-LLM (Tasks 7A–7C) | PASS | Autogrowth/experience/modules suites in full suite; live consolidation fired in earlier rounds (32 rows, corpus v2) |
| 11 | No faked births / no silent shipping | PASS | No `womb-births/` directory exists anywhere in the workspace (§6); birth-run refuses by name |

## 2. Defects D1–D3 — fixes and independent re-verification

The first adversarial verifier found three real defects. Each was fixed (checkpoint:
`docs_dev/womb/backups/task-defectfix/`, regression suite `tests/test_womb_defectfix.py`)
and each is re-verified below with **fresh variants run by this verifier**, not the
regression suite's own fixtures.

### D1 — Tier-laundering hole (placenta-filter)
*Was:* the human-tier rule fired only when validator == author, so any other agent
claiming a human tier was admitted.
*Fix:* a human tier is admissible only with a human attestation as validator
(`human`, `human:`/`human/` prefixed); any other validator → quarantine `tier_laundering`.
**Repro (a), this run:** row with validator **`external-scorer-9`** (a name appearing in
no test), tier `human_gold` →
```json
{"row_id": "rv-a1", "tier": "human_gold", "source": "transcripts/fresh-probe", "validator": "external-scorer-9", "validator_caveat": "", "decision": "quarantine", "reason": "tier_laundering"}
```
✅ PASS — quarantined, reason `tier_laundering`.

### D2 — Consolidation bypass (consolidate.py)
*Was:* consolidation ran the placenta without allowed source prefixes, disabling the
private/uncontracted-source rule on the experience path.
*Fix:* consolidation passes `experience_source_prefixes()` (one per organ in the source
map); empty/undetermined prefixes fail closed with `allowed_source_prefixes_undetermined`.
**Repro (b), this run:** fresh private row `rv-priv-7`, source
`private/user-vault/memo-7.txt`, pushed through `consolidate.consolidate()` (circadian
trigger) → row **absent from the corpus** (`in_corpus: false`), present in
`rejected.jsonl` with reason **`private_or_uncontracted_source`**; the cycle otherwise
completed normally (2 rows consolidated, 1 rejected).
✅ PASS — refused on the consolidation path with the same decision + reason as the sweep path.

### D3 — Replay floor, first cycle (consolidate.py)
*Was:* the first consolidation recorded `replay_fraction 0.0` with no explicit exemption
marker — a silent floor breach.
*Fix:* first cycle carries `replay_exempt: "no_prior_corpus"`; the exemption is rejected
as spoofed whenever prior rows exist; below-floor mixes are rejected by `validate_mix`.
**Repro (c), this run:** two consecutive mixes built fresh (40-row v1, 8-row v2):
- Mix 1: `prior_rows_available: 0`, **`replay_exempt: "no_prior_corpus"`** ✅
- Mix 2: no exemption present, natural `replay_fraction: 0.2727` (≥ 0.20 floor) ✅
- Mix 2 forced to `replay_fraction: 0.07` → rejected with the named error:
  **`"replay_fraction 0.07 below the 0.2 floor"`** ✅
✅ PASS — exemption explicit on cycle 1 only; below-floor cycle 2 rejected by name.

## 3. Full suite, fresh this run

- **pytest: 121 passed, 0 failed** (foundation venv, torch CPU) — the original 107 plus
  the 14 defect-fix regression tests, all green together.
- **Scaffold shell test: PASS** (all five assertions).
- **Birth-gates shell test: PASS=26 FAIL=0.**

## 4. Check 9 completed — heartbeat-check, full run this run

```
PASS womb_face_fresh — WOMB_STATE.md 0m old (bar <=65m)
PASS placenta_barrier_leak — placenta barrier leak 0 on latest probe, 0.0h ago (bar: leaked == 0, probe <=26h old)
PASS womb_conservation_balanced — lastRound conservation OK, recomputed balanced=True (admitted=0, buckets={'born': 0, 'reabsorbed': 0, 'regestating': 0, 'archived': 0, 'still_in_gestation': 0}) (bar: conservation OK and recomputation agrees)
OVERALL PASS
```
All 17 checks PASS, including `organs_present — organs 20/20 (bar 20/20)`. The three
womb checks the first verifier could not run (they were not yet implemented) now exist,
are on the card, and pass on live state — with the conservation check recomputing the
balance rather than trusting the state's claim.

## 5. Live gestation sweep, this run

```
gestation-sweep round_20261202T070140Z: gestations=0 admitted=0 born=0 reabsorbed=0 regestating=0 archived=0 still_in_gestation=0 conservation=OK
```
Exit 0; face re-synced to WOMB_STATE.md.

## 6. No births, and birth still fails closed

- No `womb-births/` directory exists (checked workspace root and `memory/`).
- Unstubbed `birth-run.sh rv-nonexistent-gestation` this run:
  `birth-run: REFUSED gestation_not_found: no gestation rv-nonexistent-gestation in womb-state.json` — **exit 3**, named.
- (Original Task 6 live check, for the record: a signed, at-term gestation reached
  pre-flight and failed closed at `gpu_stability`, exit 2 — a liveness probe is not
  accepted as a stability check.)
- Standing honest blocks to a first real birth, unchanged: (a) spike re-run on the real
  wa-appellate corpus; (b) a genuine GPU stability verification wired via
  `WOMB_GPU_STABILITY_CMD`. Both refusals are the organ working as specified.

## Verdict restated

**VERIFIED.** The organ is built to its spec, wired into the daemon, the gate, the
immune patrol, and the heartbeat card at 20/20; its three found defects are fixed and
independently re-verified with fresh variants; its birth machinery remains fail-closed
with no births faked, simulated, or silently shipped.
