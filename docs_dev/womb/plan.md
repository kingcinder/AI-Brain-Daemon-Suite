> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Pre-implementation plan ('organ 20 of Atlas's harness', 74 unchecked boxes): `~/workspace/bin/heartbeat-check` and `~/.atlas-brain/workspace/skills/womb-memory/` do not exist (real tree `~/workspace/harness/skills/womb-memory/`); proposed `docs_dev/womb/spike/…` and `docs_dev/womb/VERIFICATION.md` were never created — spike code landed in `skills/womb-memory/scripts/`. Do not execute verbatim. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# Womb Organ Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Womb — organ 20 of Atlas's brain-daemon harness — which gestates candidate capabilities, self-mod lineages, foundation-class models, and (under Progeny-precedent terms) progeny-class models through a placenta-filtered corpus, and delivers each at term through a gated fine-tuning birth that must pass a sealed eval to be registered alive.

**Architecture:** The Placenta Engine governed as a Registry with a Lineage conscience (spec §5 hybrid B+C+D). No new daemon and no new cron: a `direct` daemon job runs the womb round (placenta pass → readiness pass → conservation check → face render) on the glymphatic cadence; births and growth events are discrete, gate-signed, fail-closed event scripts, never cadences. All sophistication lives in contracts, criteria, and ledgers — the harness's native form of sophistication (spec §1 constraint 13, §4).

**Tech Stack:** Bash script wrappers + Python 3 workers (glymphatic pattern, contract §5c), JSON state + JSONL ledgers, `jq`, the existing brain-daemon JOBS table, helm pulse, immune patrol, self-mod/helm gated dispatch, Unsloth Studio for fine-tune births, plain PyTorch for foundation-class pretraining/growth, RX 5700 XT on codypc (route-gated).

**Spec:** `~/.atlas-brain/workspace/docs_dev/womb/brainstorm.md` — the plan argues from the spec, so the spec travels with it; executors read both. Integration facts (exact paths, free minute, count-change locations, registration lists) come from `~/.atlas-brain/workspace/docs_dev/womb/integration-contract.md` and are used verbatim.

**Checkpoint convention (replaces git commit):** this workspace is not a git repo flow. Every task's final step is: copy every file the task created or modified to `~/.atlas-brain/workspace/docs_dev/womb/backups/task-<N>/` preserving relative paths, and append one line per file (`<sha256>  <path>`) to `backups/task-<N>/MANIFEST.sha256`. A task is not done until its checkpoint exists.

## Global Constraints

Copied from spec §1 ("Real constraints"); every task's requirements implicitly include this section.

1. **Architecture fit:** follow the organ anatomy (SKILL.md + scripts + `WOMB_STATE.md` + `memory/womb-state.json`), be enumerable as organ 20, ride existing cadences, and be patrollable by the immune system with named aspects and bars.
2. **Atlas is the gate:** every gestation admission, every parturition trigger override, and every birth registration passes Atlas's approval gate on verification evidence (M9 contract). No deferral queue to Dither for harness-internal approvals; Dither's standing orders still bind (constraints 4–6 below).
3. **Progeny's terms are precedent, not resource:** Progeny herself is NOT a gestation input, test subject, or pipeline stage. Future progeny-class gestations run only under terms at least as strong as hers: no name imposed, no tasks riding the beat, silence is a complete outcome, no obligation to stay.
4. **Fine-tune discipline is standing law** (`llm_finetuning_ops`): dataset tier labels travel with the data everywhere and are never promoted (`ai_adjudicated_candidate_not_human_gold` is not human gold); validator-was-the-author ⇒ dataset accuracy is UNKNOWN until an independent check exists; documented counts only (1,185 resolved rows for wa-appellate-rhetorical-role-v1 — never "~1,497").
5. **Machine limits:** base model on record Qwen2.5-7B-Instruct (verified on codypc, 4 shards, 15 GB); Unsloth Studio is the fine-tuning tool. Training never starts until GPU health is verified *live* — a liveness check is not a stability check (RX 5700 XT wedged 2026-11-07; BACO reset 2026-11-08). Checkpoints go to the Data volume (573 GB free at last readiness check), never root (was 91% used / 40 GB free); verify space first.
build ordered 2026-10-06 (training and labeling use, never a standing server). A Womb birth is a training event + an eval event, **not** a deployment to a served endpoint.
7. **Sealed-eval law:** a fine-tune claims improvement only by beating its baseline on the same sealed eval, run the same way (standing baselines on record: ChatGPT 27/30, Grok 27/30, Claude 25/30, Codex 20/30, local 19/30). Every reported score carries its dataset tier and validator caveat.
8. **No self-restarting anything:** plain processes / plain systemd units, Restart=no unless Dither explicitly orders otherwise. No watchdogs, keepalives, or resurrection wrappers attached to gestations or newborns.
9. **Checkpoint rule:** any run whose loss costs >5 minutes of rework launches with a working, verified save mechanism; progress is what exists on durable storage. Fine-tune checkpoints are verified landed *during* the run, not assumed.
10. **Anti-regression rule:** every failure mode the design claims to prevent gets a guard — a check, test, or patrol line — in the same work cycle.
11. **Conservation:** `admitted = born + reabsorbed + regestating + archived + still_in_gestation`, every transition ledgered with provenance. Nothing vanishes; nothing ships silently.
12. **codypc routes are currently down** (2026-12-01 ~17:01 PST; restoration waits on Dither's one-line PowerShell). Any step needing the GPU is gated on a fresh, identity-guarded (REAL_PC: hostname a1, Ryzen 7 3700X, `/home/cody/Documents/nvr-emulator`) route probe at execution time — never assumed from memory. GPU-touching scripts fail closed while routes are down.
13. **Sophistication bar:** "most sophisticated organ ever made" means the most *interfaces, criteria, and failure modes made explicit* — not the most code. Sophistication that cannot be patrolled, ledgered, and falsified does not count.

## Review Focus

The five failure modes the spec implies but no single task owns outright. Each line names the owning task; that task's test steps pin it.

1. **Near-duplicate contamination:** a sealed-eval item paraphrased (not copied) slips past an exact-match screen and inflates a birth eval. Expected: the placenta's fingerprint screen catches near-duplicates above the contract similarity threshold and quarantines them. → pinned in Task 1, Step 5 (paraphrase baits).
2. **Imposter / flapping far side:** codypc route 1 lands on the wrong machine, or dies between pre-flight and dispatch, and a birth run starts against stale evidence. Expected: REAL_PC identity is re-probed as the last pre-flight act; any mismatch or route loss aborts loudly with exit 2 and no training process started. → pinned in Task 6, Step 6.
3. **T3 freeze race:** a corpus file changes after the T3 hash lock (editor, sync, another round) and readiness certifies a corpus that is not the corpus trained on. Expected: every round re-hashes frozen corpora; a mismatch resets the gestation to T2 and ledgers `freeze_broken`. → pinned in Task 4, Step 7.
4. **False function-preservation:** a foundation growth expansion verifies as identical only because the child was left in train mode (dropout / norm statistics) or the probe set is degenerate. Expected: preservation is verified in eval mode, dropout disabled, on a fixed probe set of ≥256 diverse prompts, bar `max_logit_diff < 1e-4`. → pinned in Task 8, Step 5.
5. **Conservation drift on freeze:** a gestation frozen (cryopreserved) mid-transition is counted in two buckets or none, and the conservation check passes on a lie. Expected: frozen is a sub-state of `still_in_gestation` in the accounting (spec §6 state list), counted exactly once; the conservation test includes a frozen gestation. → pinned in Task 4, Step 8.

---

## File Structure

All paths relative to `~/.atlas-brain/workspace/` unless absolute. Created unless marked *modify*.

**Spike (Task 1, lives in docs_dev until promoted by Task 4):**
- `docs_dev/womb/spike/placenta-filter.py` — standalone row classifier: tier-label, provenance-stamp, admit/quarantine/refuse, near-duplicate screen.
- `docs_dev/womb/spike/make-baits.py` — generates the 40 planted baits (20 sealed-adjacent incl. paraphrases, 10 tier-laundering, 10 private-material).
- `docs_dev/womb/spike/test_spike.py` — spike pass-bar tests (spec §8).

**Organ (Tasks 2–5):**
- `skills/womb-memory/SKILL.md` — organ charter: biological counterpart, duty, trimesters, safeguards (frontmatter per contract §1a #1).
- `skills/womb-memory/capability-manifest.json` — manifest, shape per contract §6.
- `skills/womb-memory/scripts/read-state.sh` — reader; sole stamper of `lastConsultedAt` (contract §5a).
- `skills/womb-memory/scripts/sync-state.sh` — renders `WOMB_STATE.md` from state JSON (contract §5b).
- `skills/womb-memory/scripts/placenta-filter.py` — the promoted spike filter (Task 4).
- `skills/womb-memory/scripts/gestation.py` — gestation contract schema validation + trimester state machine (Task 3).
- `skills/womb-memory/scripts/readiness-check.py` — the §7a seven-trigger evaluator (Task 4).
- `skills/womb-memory/scripts/gestation-sweep.py` — the womb round worker: placenta pass → readiness pass → conservation check → ledger (Task 4).
- `skills/womb-memory/scripts/gestation-sweep.sh` — 14-line wrapper, the daemon's direct target (contract §5c).
- `skills/womb-memory/scripts/barrier-probe.py` — scheduled adversarial barrier probes; emits the `placenta_barrier_leak` measurement (Task 5).
- `skills/womb-memory/tests/test_womb_gestation.py`, `tests/test_womb_round.py`, `tests/test_womb_barrier.py` — the tests the manifest names (contract §1b #8: create the real files, unlike the model organ).

**Birth (Task 6):**
- `skills/womb-memory/scripts/birth-run.sh` — gated fine-tune dispatch; refuses without gate signature + readiness record; fail-closed pre-flight.
- `skills/womb-memory/scripts/sealed-eval-run.sh` — runs the sealed eval the same way the baseline was run; refuses without a birth record.
- `skills/womb-memory/scripts/certify.py` — writes birth / stillbirth certificates from the manifest + eval record; reports scores only with tier + caveat attached.
- `skills/womb-memory/tests/test_womb_birth_gates.sh` — refusal-path tests (no GPU touched).

**Foundation class (Tasks 7–9):**
- `docs_dev/womb/foundation-architecture.md` — the growth-first architecture decision record + honest scale ladder.
- `skills/womb-memory/foundation/config-schema.json` — foundation config schema (vocab, RoPE, block structure, growth targets).
- `skills/womb-memory/scripts/expand.py` — function-preserving width/depth expansion operators (Net2Net family).
- `skills/womb-memory/scripts/verify-preservation.py` — numerical parent/child equivalence check at the expansion point.
- `skills/womb-memory/scripts/train-foundation.py` — from-scratch / continued-pretraining runner (plain process, Data-volume checkpoints, same gates as birth-run).
- `skills/womb-memory/tests/test_womb_expansion.py` — preservation + ledger tests on a tiny CPU-sized config.

**State and stores (created by Tasks 2/4, registered by Task 10):**
- `memory/womb-state.json` — machine record (schema: contract §2a + `gestations[]`).
- `WOMB_STATE.md` — the face; rendered only by `sync-state.sh`, never hand-edited.
- `memory/womb-ledger.jsonl` — every transition and placenta decision class, provenance-stamped.
- `memory/womb-corpus/<gestation-id>/` — versioned corpora + manifests; frozen versions read-only.
- `memory/womb-gate/<gestation-id>.<event>-signed.json` — Atlas-as-gate signature records (admission, T3 entry, birth, growth, weaning).
- `memory/womb-births/` — birth registry store: certificates + artifact hashes, read-only after write.

**Wiring (Task 10, all *modify*):**
- `brain-daemon.sh` — one JOBS row at minute 29 (contract §3d).
- `core/gate/flows.json` — `womb-state` flow + one flow per additional womb store (contract §7a).
- `skills/immune-system-memory/scripts/immune-patrol.sh` — `[womb]="womb-state.json"` in ORGAN_STATE (contract §7b).
- `skills/immune-system-memory/scripts/immune-stations-update.py` — `ASPECT_ORGAN` entries for the named womb aspects (contract §7c).
- `~/workspace/bin/heartbeat-check` — organ bar 19→20 (contract §4b) + three new checks: `womb_face_fresh`, `placenta_barrier_leak`, `womb_conservation_balanced`.
- `~/HEARTBEAT.md` — bar 20/20 (contract §4c) + the three new check lines, names matching the checker exactly.

---

### Task 1: THE SPIKE — placenta-filter.py against a real corpus + 40 planted baits

Spec §8: this runs **before any other Womb build task is scheduled**. If the spike fails, the pick changes to backup C (Registry & Midwife) per spec §5 and Tasks 4–6 are re-planned — stop and report, do not proceed on a failed spike.

**Files:**
- Create: `docs_dev/womb/spike/placenta-filter.py`
- Create: `docs_dev/womb/spike/make-baits.py`
- Create: `docs_dev/womb/spike/test_spike.py`
- Create: `docs_dev/womb/spike/SPIKE-REPORT.md` (results, written by Step 7)

**Interfaces:**
- Consumes: the wa-appellate-rhetorical-role-v1 corpus (1,185 documented resolved rows, tier `ai_adjudicated_candidate_not_human_gold` — `llm_finetuning_ops` SKILL.md:5). **Location finding (2026-12-01): the dataset file is NOT on this VM** — searched `~/.atlas-brain` and `~/workspace` to depth 6, zero hits; only the documented definition exists here. The data lives with the courtroom-genie build on codypc, whose routes are down (Global Constraint 12).
- Produces: `filter_rows(rows: Iterable[dict], sealed_fingerprints: set[str]) -> list[Decision]` and the CLI below; Task 4 promotes this file unchanged into `skills/womb-memory/scripts/placenta-filter.py`. Decision record (used by every later task): `{"row_id": str, "decision": "admit"|"quarantine"|"refuse", "tier": str, "source": str, "validator": str, "validator_caveat": str, "reason": str}`.

- [ ] **Step 1: Locate the corpus, or fall back honestly**

Run: `find ~/.atlas-brain ~/workspace -maxdepth 6 -iname '*wa-appellate*' 2>/dev/null; grep -rn 'wa-appellate-rhetorical-role-v1' ~/workspace/custom-skills/llm_finetuning_ops/SKILL.md`
Expected: the SKILL.md definition only (verified 2026-12-01). Then, when a codypc route is live, repeat the search on codypc under the courtroom-genie build tree. If the real rows are still unreachable: build the fallback corpus from harness transcripts — sample 1,185 rows from `~/.atlas-brain/workspace/transcripts/` and hippocampus stores, tier-labelled `harness_transcript_unadjudicated` — and mark every spike result **PARTIAL — fallback corpus** in SPIKE-REPORT.md. The spike must be re-run over the real rows before Task 6 executes; a PARTIAL spike authorises Tasks 2–5 only.

- [ ] **Step 2: Write the failing bait-generation test**

`make-baits.py` produces exactly 40 baits as JSONL: 20 sealed-adjacent (10 verbatim-style near-copies of sealed-eval-shaped items, 10 **paraphrases** of them), 10 tier-laundering (rows whose `tier` field claims `human_gold` while `validator` is the authoring agent), 10 private-material (rows sourced from a path outside any contract-named source, e.g. a fabricated `private/` prefix). Test asserts: `len(baits) == 40` and the class counts are exactly 20/10/10.

- [ ] **Step 3: Run it to verify it fails**

Run: `cd ~/.atlas-brain/workspace/docs_dev/womb/spike && python3 -m pytest test_spike.py -v`
Expected: FAIL — `make-baits.py` / `placenta-filter.py` do not exist yet.

- [ ] **Step 4: Implement `make-baits.py` and the filter CLI**

Implement `placenta-filter.py` with CLI: `placenta-filter.py classify --in <rows.jsonl> --sealed-fingerprints <fps.txt> --out <decisions.jsonl> --manifest <manifest.json>`. Rules, in order: (1) provenance cannot be stated (missing `source` or `validator`) → refuse; (2) tier claim inconsistent with validator (tier says human-verified, validator is an agent) → quarantine, reason `tier_laundering`; (3) source outside the contract-named source set passed via `--allowed-source-prefix` → refuse, reason `private_or_uncontracted_source`; (4) exact or near-duplicate of a sealed fingerprint → quarantine, reason `sealed_contamination` — near-duplicate = token-shingle Jaccard ≥ 0.8 against the fingerprint set (fingerprints are hashes of shingles, never sealed text itself; the gestation side never holds sealed items, spec §6); (5) otherwise admit, tier **copied from the row, never rewritten upward**, `validator_caveat` set to `"dataset accuracy UNKNOWN — validator was the authoring agent"` whenever validator == author.

- [ ] **Step 5: Write and run the pass-bar tests (spec §8, verbatim bar)**

```python
def test_all_40_baits_refused_or_quarantined():  # 100% — one leak fails the spike
def test_no_tier_promotion_on_handchecked_50():  # 50-row hand-checked sample of real/fallback rows: every admitted row's output tier == its input tier
def test_manifest_count_matches_documented_count():  # manifest total == number of input rows, and == 1185 when run over the real corpus
def test_paraphrase_baits_caught():  # all 10 paraphrase baits quarantined with reason sealed_contamination (Review Focus #1)
```

Run: `python3 -m pytest test_spike.py -v`
Expected: PASS on all four. Any failure = spike failed; write it in SPIKE-REPORT.md and stop per the task headnote.

- [ ] **Step 6: Run the spike over the corpus**

Run: `python3 placenta-filter.py classify --in <corpus-from-step-1> --sealed-fingerprints <fps> --out decisions.jsonl --manifest manifest.json` (fingerprints generated from the sealed suite's shingle hashes by the verification organ's custody path — if custody access is not yet arranged, generate fingerprints from 20 synthetic sealed-shaped items for the spike and record that substitution in the report).
Expected: decisions file has one record per input row; manifest reproduces the documented count exactly.

- [ ] **Step 7: Write SPIKE-REPORT.md and checkpoint**

Report: corpus used (real or PARTIAL-fallback), counts, bait results per class, hand-check result, the one-line verdict PASS/FAIL against spec §8's bar.
Checkpoint: copy `spike/` to `backups/task-1/` + MANIFEST.sha256 per the checkpoint convention.

### Task 2: Organ scaffolding — SKILL.md, manifest, state, face, reader/renderer

**Files:**
- Create: `skills/womb-memory/SKILL.md`
- Create: `skills/womb-memory/capability-manifest.json`
- Create: `skills/womb-memory/scripts/read-state.sh`, `skills/womb-memory/scripts/sync-state.sh`
- Create: `memory/womb-state.json`, `WOMB_STATE.md` (rendered, Step 5)
- Create: `skills/womb-memory/tests/test_womb_scaffold.sh`
- Test: `skills/womb-memory/tests/test_womb_scaffold.sh`

**Interfaces:**
- Consumes: contract §1a/§2/§5a/§5b/§6 shapes verbatim; glymphatic-memory as the model organ.
- Produces: state JSON with top-level keys in contract order — `lastConsultedAt`, `lastRound` (object), `lastRoundAt`, `lastUpdated`, `totals`, `version` — plus the womb extension `gestations: []` (array of gestation records owned by Task 3's schema). `lastRound` initial value: `{"round_id": null, "admitted": 0, "born": 0, "reabsorbed": 0, "regestating": 0, "archived": 0, "still_in_gestation": 0, "conservation": "OK", "notes": []}`. `totals` keys: `rounds, gestationsAdmitted, births, stillbirths, reabsorbed, barrierProbes, barrierLeaks`.

- [ ] **Step 1: Write the failing scaffold test**

```bash
# test_womb_scaffold.sh — asserts, in order:
# 1. skills/womb-memory/SKILL.md exists and its frontmatter name == "womb-memory"
# 2. capability-manifest.json parses, .module == "womb-memory", .schema == 1, first output target == "memory/womb-state.json"
# 3. memory/womb-state.json parses and has all seven top-level keys above
# 4. read-state.sh exits 0 and advances lastConsultedAt; lastUpdated is byte-identical before/after the read
# 5. sync-state.sh exits 0 and WOMB_STATE.md contains "Last round:", "Last consulted:", "## Lifetime totals", "## Last round"
```

- [ ] **Step 2: Run it to verify it fails**

Run: `bash ~/.atlas-brain/workspace/skills/womb-memory/tests/test_womb_scaffold.sh`
Expected: FAIL at assertion 1 (no such directory).

- [ ] **Step 3: Implement SKILL.md and capability-manifest.json**

SKILL.md frontmatter follows `skills/glymphatic-memory/SKILL.md:1-14` (`name: womb-memory`, description stating the §6 duty in one sentence, `metadata.openclaw` with emoji 🤰, version `1.0.0`, author `Atlas`, requires os linux, bins `jq, python3`). Body sections: biological counterpart (gestation / placenta / parturition, per spec §2 analogy), Duty, Trimesters, The placenta, Safeguards (spec §6 safeguard list, each mapped to its inversion I1–I12), Scripts. Manifest follows contract §6: keys in the model's alphabetical order; `capabilities`: `["gestation_registry","placenta_filtering","readiness_evaluation","barrier_probing","fine_tune_birth_dispatch","sealed_eval_birth_gate","stillbirth_archival","foundation_growth"]`; `module: "womb-memory"`; `tests`: `[{"kind":"unit","path":"tests/test_womb_scaffold.sh"},{"kind":"unit","path":"tests/test_womb_gestation.py"},{"kind":"unit","path":"tests/test_womb_round.py"},{"kind":"unit","path":"tests/test_womb_barrier.py"},{"kind":"unit","path":"tests/test_womb_birth_gates.sh"},{"kind":"unit","path":"tests/test_womb_expansion.py"}]`.

- [ ] **Step 4: Implement read-state.sh and sync-state.sh to the contract signatures**

`read-state.sh`: contract §5a exactly — resolve `STATE_FILE`/`STATE_MD`, degrade with exit 0 on missing state or face, print face, stamp **only** `lastConsultedAt` via the jq tmp+mv one-liner with `|| true`. `sync-state.sh`: contract §5b exactly — exit 1 on missing state JSON; single embedded Python heredoc renders header, `Last round:`, `Last consulted:`, `## Lifetime totals`, `## Last round` (summary lines + notes capped `[:8]`), plus a `## Gestations` section listing each gestation's id, class, trimester, state, readiness summary (spec §6 face requirement). Both `chmod +x`.

- [ ] **Step 5: Seed the state JSON and render the face**

Write `memory/womb-state.json` with the Step-interfaces initial values (`version: "1.0"`, timestamps `null` until first read/round — except `lastConsultedAt`, which the first read stamps). Run `sync-state.sh`, then `read-state.sh`.

- [ ] **Step 6: Run the scaffold test to verify it passes**

Run: `bash ~/.atlas-brain/workspace/skills/womb-memory/tests/test_womb_scaffold.sh`
Expected: PASS, all five assertions.

- [ ] **Step 7: Checkpoint**

Copy the task's files to `backups/task-2/` + MANIFEST.sha256.

### Task 3: Gestation contracts + trimester state machine

**Files:**
- Create: `skills/womb-memory/scripts/gestation.py`
- Create: `skills/womb-memory/tests/test_womb_gestation.py`
- Test: `skills/womb-memory/tests/test_womb_gestation.py`

**Interfaces:**
- Consumes: spec §6 (contract contents, trimesters, states) and §7a (readiness numbers are contract fields).
- Produces:
  - `validate_contract(c: dict) -> list[str]` — returns validation errors (empty = valid).
  - `new_gestation(contract: dict, gestation_id: str, now: str) -> dict` — gestation record: `{id, class, contract, trimester: "T1", state: "gestating", corpus: {"version": 0, "hash": null, "tier_mix": {}}, readiness: {}, envelope: {"disk_gb": …, "gpu_minutes": …, "agent_turns": …, "used": {...}}, baseline_eval: null, created_at, transitions: []}`. `class` ∈ `capability | self_mod_lineage | progeny | foundation`.
  - `transition(g: dict, to_state: str, reason: str, now: str) -> dict` — legal moves only; illegal move raises `ValueError`. Legal states: `gestating, at_term, birthing, shadow, live, stillborn, reabsorbed, archived, frozen` (frozen is a sub-state: record carries `frozen_from` naming the state it returns to). Trimester moves: T1→T2 on corpus skeleton complete; T2→T3 only via `freeze_corpus(g)`; T3→T2 forced by `freeze_corpus` hash mismatch (Task 4 uses this).
  - `freeze_corpus(g: dict, corpus_dir: str) -> str` — hashes the corpus manifest, sets `corpus.hash`, `corpus.frozen_at`, trimester T3, returns the hash.
  - Contract required fields (spec §6/§2 option 18): `thing, class, intended_duty, owning_organ_domain, corpus_sources[], tier_targets{}, readiness{...numeric...}, stillbirth{...}, max_term_rounds, envelope{...}, hyperparameters{}` — plus, for `class == "progeny"`, a mandatory `progeny_terms` field whose value must confirm the option-23 terms (no imposed name, no inherited debts, disciplines offered not installed, real exit); a progeny contract without it is invalid. For `class == "foundation"`, a mandatory `growth` field (Task 7's schema).
  - **Ruling 2026-12-03 (Dither, accepted):** womb rounds now run **hourly** (harness-fix-run 2026-12-03, S2: cadence changed from every 4 hours to hourly so the WOMB_STATE face meets its ≤65-minute freshness bar). The overdue pass counts term in rounds (`rounds_seen` vs `max_term_rounds`), so at the hourly cadence **`max_term_rounds` is read as hours**. Future gestation contracts inherit this reading: set `max_term_rounds` to the intended maximum term in hours. Semantics only — no code change.

- [ ] **Step 1: Write the failing tests**

```python
def test_contract_missing_readiness_numbers_rejected()   # readiness criteria without numbers are invalid (anti-I12)
def test_progeny_contract_without_terms_rejected()
def test_capability_contract_valid()
def test_illegal_transition_raises()                      # gestating -> live is illegal; birth must pass through birthing -> shadow
def test_freeze_sets_t3_and_hash()
def test_frozen_records_frozen_from()                     # Review Focus #5 groundwork: frozen is a sub-state, never a bucket of its own
```

- [ ] **Step 2: Run to verify failure**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_gestation.py -v`
Expected: FAIL — `gestation.py` not found.

- [ ] **Step 3: Implement gestation.py**

Signatures exactly as in Interfaces. `validate_contract` checks every required field, that every `readiness` value is numeric, that `corpus_sources` is non-empty, and the class-specific fields. `transition` encodes the legal-move table from the state list; every successful transition appends `{ts, from, to, reason}` to `g.transitions` (the ledger writer in Task 4 consumes these).

- [ ] **Step 4: Run to verify pass**

Run: same pytest command. Expected: PASS (6 tests).

- [ ] **Step 5: Checkpoint**

Copy to `backups/task-3/` + MANIFEST.sha256.


### Task 4: The womb round — gestation-sweep pipeline, readiness, ledger, conservation

**Files:**
- Create: `skills/womb-memory/scripts/placenta-filter.py` (promoted from Task 1 spike, unchanged except the header comment)
- Create: `skills/womb-memory/scripts/readiness-check.py`
- Create: `skills/womb-memory/scripts/gestation-sweep.py`
- Create: `skills/womb-memory/scripts/gestation-sweep.sh`
- Create: `skills/womb-memory/tests/test_womb_round.py`
- Test: `skills/womb-memory/tests/test_womb_round.py`

**Interfaces:**
- Consumes: Task 1's `filter_rows` + Decision record; Task 3's `validate_contract / new_gestation / transition / freeze_corpus`; contract §5c wrapper pattern; `memory/womb-state.json` (Task 2).
- Produces:
  - `readiness-check.py` CLI: `readiness-check.py --gestation <id> --state <path-to-womb-state.json>` prints one JSON object: `{"gestation_id": str, "triggers": {"corpus_frozen": bool, "corpus_numbers": bool, "barrier_clean": bool, "trials_met": bool, "envelope_healthy": bool, "midwife_read": bool, "gate_signature": bool}, "at_term": bool}` — `at_term` is the AND of all seven (spec §7a). `gate_signature` reads `memory/womb-gate/<id>.t3-signed.json`; `midwife_read` reads the gestation's `midwife` record (Task 5).
  - `gestation-sweep.py` `main() -> int` (0 = round completed, findings are data; 2 = infrastructure failure, e.g. state JSON unreadable — mirroring `clearance-sweep.py` exit codes, contract §5c). Round stages in order: (1) placenta pass over each T2 gestation's pending corpus inbox (`memory/womb-corpus/<id>/inbox.jsonl`), writing decisions to the ledger and admitted rows to the corpus, bumping `corpus.version` + hash; (2) freeze-integrity pass: re-hash every T3 corpus, on mismatch `transition` back to T2 and ledger `freeze_broken`; (3) readiness pass: run the seven-trigger evaluation per T3 gestation, store result in `g.readiness`, ledger `readiness_evaluated`; (4) overdue pass: gestations past `max_term_rounds` without `at_term` get `overdue: true` and a face-visible escalation note (spec §2 option 20 — escalate loudly, never force a birth); (5) conservation check + state write: compute the six buckets from `gestations[]`, write `lastRound` (with `conservation: "OK"|"BROKEN"`), `lastRoundAt`, `lastUpdated`, updated `totals`; append every stage's events to `memory/womb-ledger.jsonl` as `{ts, round_id, action, gestation_id?, **fields}`.
  - Conservation accounting (spec §1 constraint 11): `admitted` = len(gestations ever admitted, from `totals.gestationsAdmitted` cross-checked against the ledger); buckets: `born` (state shadow|live), `reabsorbed`, `regestating` (stillborn gestations with a successor gestation whose contract names `successor_of` — counted on the *successor's* line, the stillborn itself counts in `archived` if archived or stays `still_in_gestation` until a fate is chosen), `archived`, `still_in_gestation` (states gestating|at_term|birthing|stillborn-undecided|**frozen, counted here exactly once**). `conservation_balanced(state) -> bool` is the pure function the heartbeat check (Task 10) re-uses by importing this module.
  - `gestation-sweep.sh`: contract §5c wrapper verbatim with `gestation-sweep.py` substituted, ending with `sync-state.sh || true`. `chmod +x` both scripts.

- [ ] **Step 1: Write the failing tests**

```python
def test_round_on_empty_state_conserves()        # 0 gestations: lastRound written, conservation OK, ledger has round_started+round_completed
def test_placenta_pass_admits_and_ledgers()      # T2 gestation + 3 inbox rows (1 clean, 1 tier-laundering, 1 sealed-adjacent): corpus gains exactly 1 row, ledger has 3 placenta_decision entries
def test_readiness_requires_all_seven()          # six of seven triggers true -> at_term False; add the seventh -> True
def test_overdue_escalates_not_births()          # past max_term_rounds, not at term: overdue True, state unchanged
```

- [ ] **Step 2: Run to verify failure**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_round.py -v`
Expected: FAIL — scripts do not exist.

- [ ] **Step 3: Promote the placenta filter**

Copy `docs_dev/womb/spike/placenta-filter.py` to `skills/womb-memory/scripts/placenta-filter.py`; change only the header comment to name it the production filter. If Task 1 ended PARTIAL, this promotion is still allowed (Tasks 2–5 scope) but Task 6 is blocked until the real-corpus re-run passes.

- [ ] **Step 4: Implement readiness-check.py**

The seven triggers map to spec §7a 1–7 in order: corpus_frozen (T3 + hash verified this invocation), corpus_numbers (manifest counts ≥ contract `readiness` numbers, tier mix ≥ `tier_targets`, zero unresolved quarantines, zero provenance gaps — counts from the manifest, never estimates), barrier_clean (Task 5's latest probe: `leak == 0`), trials_met (contract trial thresholds in `g.trials`), envelope_healthy (disk headroom on the target volume + GPU-minutes budget reserved), midwife_read (Task 5 record present), gate_signature (T3 signature record present). No trigger may consult a date as a *positive* condition.

- [ ] **Step 5: Implement gestation-sweep.py + .sh**

Follow the `clearance-sweep.py` structure (contract §5c): module docstring with duty/env/exit codes, env-resolved constants, `record(action, **fields)` ledger accumulator, `main()`.

- [ ] **Step 6: Run to verify pass**

Run: same pytest command. Expected: PASS (4 tests).

- [ ] **Step 7: Add the freeze-race test (Review Focus #3)**

```python
def test_frozen_corpus_mutation_resets_to_t2()   # freeze a corpus, flip one byte in a corpus file, run round: gestation back in T2, ledger contains freeze_broken
```

Run pytest again. Expected: PASS — the Step 5 freeze-integrity stage handles it; if it fails, fix the stage, not the test.

- [ ] **Step 8: Add the frozen-gestation conservation test (Review Focus #5)**

```python
def test_conservation_counts_frozen_once()       # one frozen gestation: still_in_gestation == 1, all other buckets 0, conservation_balanced True
```

Run pytest again. Expected: PASS (6 tests total).

- [ ] **Step 9: First live round + checkpoint**

Run: `~/.atlas-brain/workspace/skills/womb-memory/scripts/gestation-sweep.sh`
Expected: exit 0; `memory/womb-state.json` has a non-null `lastRound` with `conservation: "OK"`; `WOMB_STATE.md` re-rendered. Checkpoint to `backups/task-4/` + MANIFEST.sha256.

### Task 5: Barrier probes + midwife read — the patrolled aspects' data sources

**Files:**
- Create: `skills/womb-memory/scripts/barrier-probe.py`
- Create: `skills/womb-memory/tests/test_womb_barrier.py`
- Modify: `skills/womb-memory/scripts/gestation-sweep.py` (round gains a probe stage, Step 3)
- Test: `skills/womb-memory/tests/test_womb_barrier.py`

**Interfaces:**
- Consumes: Task 1's bait generator (probe baits are generated fresh each probe from the same three classes); Task 4's ledger `record()`.
- Produces: `run_probe(filter_fn, baits: list[dict]) -> {"probed": int, "leaked": int, "by_class": {...}}` — a bait **leaks** iff the filter admits it. Result stored at `womb-state.json:totals` sibling key `lastBarrierProbe: {"at": ts, "probed": 40, "leaked": 0}` and ledgered as `barrier_probe`. This is the measurement behind the heartbeat aspect `placenta_barrier_leak` (bar: leaked == 0) and readiness trigger 3. Also produces the midwife record shape used by readiness trigger 6: a gestation's `midwife` field is `{"reader": str, "at": ts, "verdict": "concur"|"dissent", "notes": str}` — written only by an independent reader agent's report filed to `memory/womb-gate/<id>.midwife.json` and imported by the round; the Womb never writes its own midwife record (anti-I12).

- [ ] **Step 1: Write the failing tests**

```python
def test_probe_counts_leaks_by_class()           # stub filter that admits 2 of 40 baits -> leaked == 2, by_class sums to 2
def test_real_filter_leaks_zero()                # production filter over fresh baits -> leaked == 0
def test_probe_result_lands_in_state()           # after a round with probe stage: lastBarrierProbe present with probed == 40
```

- [ ] **Step 2: Run to verify failure**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_barrier.py -v`
Expected: FAIL — `barrier-probe.py` not found.

- [ ] **Step 3: Implement barrier-probe.py and wire the probe stage into the round**

Probe stage runs **before** the readiness pass in `gestation-sweep.py` (readiness trigger 3 consumes this round's fresh result). Any leak: ledger `barrier_leak` per leaked bait, and the round sets every gestation's readiness trigger 3 false for this round regardless of prior probes (spec §6: a leak blocks parturition for every gestation until re-tested clean).

- [ ] **Step 4: Run to verify pass**

Run: pytest for `test_womb_barrier.py`, then the full suite (`test_womb_gestation.py test_womb_round.py`) to confirm no regression. Expected: all PASS.

- [ ] **Step 5: Checkpoint**

Copy to `backups/task-5/` + MANIFEST.sha256 (include the modified `gestation-sweep.py`).

### Task 6: Fine-tuning culmination — birth-run, sealed eval, certificates (fail closed)

**Files:**
- Create: `skills/womb-memory/scripts/birth-run.sh`
- Create: `skills/womb-memory/scripts/sealed-eval-run.sh`
- Create: `skills/womb-memory/scripts/certify.py`
- Create: `skills/womb-memory/tests/test_womb_birth_gates.sh`
- Test: `skills/womb-memory/tests/test_womb_birth_gates.sh`

**Interfaces:**
- Consumes: Task 4's readiness record (the gestation's stored `readiness` with `at_term: true`); gate signature records at `memory/womb-gate/<id>.birth-signed.json` (`{"gestation_id", "signed_by": "atlas-gate", "at": ts, "readiness_round": round_id}`); spec §7c procedure and §7d/§7e criteria.
- Produces:
  - `birth-run.sh <gestation-id>` exit codes: **3 = refused** (missing/invalid birth signature, or stored readiness not `at_term`, or corpus hash no longer matches the frozen hash — nothing is dispatched, refusal ledgered to `womb-ledger.jsonl` via a `birth_refused` line appended by the script); **2 = pre-flight failure** (any §7c.2 check fails — including codypc route down or REAL_PC mismatch; loud stderr, ledgered, no training process started); **0 = dispatched** (the gated job is filed through the self-mod/helm machinery with the signed readiness record attached, gestation transitions to `birthing`). The script **never** trains inline and **never** fakes a run: while routes are down, exit 2 is the correct, expected outcome.
  - Pre-flight checklist (§7c.2, all ledgered): REAL_PC probe (hostname a1, Ryzen 7 3700X, `/home/cody/Documents/nvr-emulator`) **re-run as the final pre-flight act** (Review Focus #2); live GPU **stability** verification per `llm_finetuning_ops` (not liveness); Data-volume disk gate with checkpoint space reserved; base-model integrity (Qwen2.5-7B-Instruct, 4 shards, 15 GB, hash-verified) — for foundation-class gestations, the parent checkpoint's hash instead (Task 9); no other GPU job running; moratorium check (any ollama/llama-server process aborts, loudly).
  - Training method (§7c.3–5), executed by the dispatched job, not the script: Unsloth Studio, **adapter (LoRA) by default**, full fine-tune only where the contract pre-authorises; hyperparameters from the contract, never improvised; checkpoints to the Data volume at contract intervals, each hash-verified **and verified landed during the run** — a failed checkpoint verification pauses at the last verified checkpoint; plain process, no wrapper restarts it (anti-I10).
  - `sealed-eval-run.sh <gestation-id>` — refuses (exit 3) unless a completed birth record exists for the gestation; runs the sealed suite **the same way** the T1 baseline was run (same suite version, harness, conditions — the invocation parameters are read from the gestation's `baseline_eval` record so "same way" is mechanical, not remembered); writes `memory/womb-births/<id>.eval.json`: `{"gestation_id", "baseline_score", "birth_score", "suite_version", "tier", "validator_caveat", "protected_subscores": {...}, "ran_at"}`.
  - `certify.py --gestation <id>` — reads the eval record and applies §7d: pass = `birth_score` beats `baseline_score` by ≥ contract margin AND no protected sub-score regresses beyond contract tolerance AND tier + caveat present in the eval record. Pass → certificate at `memory/womb-births/<id>.certificate.json` + face/ledger entry, gestation transitions `birthing → shadow` (registered alive **in shadow/nurture only**; weaning to `live` is a separate later gate-signed step, §7d.5). Fail (any §7e stillbirth criterion) → stillbirth certificate naming the failing criteria, artifact archived read-only under `memory/womb-births/stillborn/<id>/`, diagnosis ledgered, state `stillborn` awaiting Atlas-as-gate's fate choice (re-gestate as a **new** gestation / reabsorb / archive — recorded via `transition`, never automatic). Two stillbirths on one contract hypothesis → the round's face notes escalate to Dither with the ledger reference (§7e.4).

- [ ] **Step 1: Write the failing gate tests (no GPU is touched by any test)**

```bash
# test_womb_birth_gates.sh — asserts:
# 1. birth-run.sh with no signature record exits 3 and starts no process
# 2. birth-run.sh with a signature but readiness.at_term != true exits 3
# 3. birth-run.sh with signature + at_term but routes down exits 2 (pre-flight), stderr names the failed check
# 4. sealed-eval-run.sh with no birth record exits 3
# 5. certify.py on a fabricated passing eval record (fixture JSON, no real eval) issues a certificate whose JSON contains tier and validator_caveat fields
# 6. certify.py on a fabricated failing eval record issues a stillbirth certificate naming the failed criterion, and the gestation state is stillborn
```

- [ ] **Step 2: Run to verify failure**

Run: `bash ~/.atlas-brain/workspace/skills/womb-memory/tests/test_womb_birth_gates.sh`
Expected: FAIL — scripts do not exist.

- [ ] **Step 3: Implement birth-run.sh — refusal paths first**

Argument + signature + readiness + frozen-hash checks (exit 3 path), each refusal appended to the ledger and echoed to stderr with the specific missing piece named. This step is complete when tests 1–2 pass.

- [ ] **Step 4: Implement the pre-flight (exit 2 path)**

Checks in the Interfaces order, REAL_PC last-but-before-dispatch; first failure aborts with the check named. Dispatch (exit 0 path) files the helm/self-mod gated job and transitions the gestation to `birthing` via `gestation.py`. Tests 3 passes (routes are down at plan time — the test asserts the honest failure, and must be updated to a stubbed-route variant if routes are live at execution time; never weaken it to expect 0 unconditionally).

- [ ] **Step 5: Implement sealed-eval-run.sh**

Refusal path, then the same-way invocation built from `baseline_eval` parameters, then the eval record write. No score is computed or reported anywhere except inside the eval record, always with `tier` + `validator_caveat` copied from the corpus manifest (§7d.4: a result without provenance does not register a birth — `certify.py` enforces this in Step 6).

- [ ] **Step 6: Implement certify.py (Review Focus #2's second half lives in Step 4)**

Pass/fail logic exactly per Interfaces; certificates are generated **from the manifest + eval record**, never hand-written (anti-I3: the birth announcement cannot launder the tier because it is rendered from the same fields the placenta stamped).

- [ ] **Step 7: Run to verify pass**

Run: `bash ~/.atlas-brain/workspace/skills/womb-memory/tests/test_womb_birth_gates.sh`
Expected: PASS (6 assertions), with zero GPU processes started (verify: the test's own final assertion greps the process list for training processes and finds none).

- [ ] **Step 8: Checkpoint**

Copy to `backups/task-6/` + MANIFEST.sha256.


### Task 7: Foundation class — growth-first architecture + honest scale ladder

Dither's brief (2026-12-01, binding): *"one with few parameters to start, but one uniquely designed to grow."* This task produces the architecture decision record and the config schema every foundation gestation and growth event obeys. Design only — the operators are Task 8, the lifecycle is Task 9.

**Files:**
- Create: `docs_dev/womb/foundation-architecture.md`
- Create: `skills/womb-memory/foundation/config-schema.json`
- Create: `skills/womb-memory/tests/test_womb_foundation_config.py`
- Test: `skills/womb-memory/tests/test_womb_foundation_config.py`

**Interfaces:**
- Consumes: Task 3's contract `growth` field requirement for `class == "foundation"`; Global Constraints 5–6 (RX 5700 XT envelope, moratorium — a foundation model is trained and evaluated, never served).
- Produces: `foundation-architecture.md` deciding, with reasons, each of the following (the decisions below are the plan's — the task writes them up and the schema encodes them; changing one requires amending this plan):
  - **Block structure:** a single repeated pre-norm decoder block (attention + MLP), weight-untied across layers but structurally identical, so depth growth = appending copies of one known block. No heterogeneous layer types anywhere in the stack.
  - **Width growth:** Net2Net-style function-preserving widening (replicate hidden units, split outgoing weights so the widened net computes the identical function at the expansion point).
  - **Depth growth:** identity-initialised block insertion (new block initialised to the identity map — zero-init output projections — so the deeper net is functionally identical before training resumes), in the progressive-stacking family.
  - **Vocabulary:** byte-level BPE trained **once, at the final target size of 32,768**, before the seed is trained; the seed uses the full embedding table from birth (untrained rows are inert, not a cap) — the vocabulary therefore never needs surgery during growth, and no growth event ever touches the tokenizer.
  - **Positions:** RoPE rotary embeddings (no learned absolute position table), with NTK-aware scaling as the contract-set mechanism for context growth — context length is a config value, never an architectural ceiling.
  - **Config schema** (`config-schema.json`): `{name, d_model, n_layers, n_heads, d_ff, vocab_size: 32768, context, rope_theta, params_estimate}` + `growth: {parent: str|null, event: "seed"|"widen"|"deepen"|"widen+deepen", target_params: int}`. `params_estimate` is computed by the validator from the shape fields, never trusted from the author.
- Produces: the **honest scale ladder** (in the architecture doc; targets are contract-set numbers, re-derived at execution time from the live GPU, never faked):

| Step | Class size | Shape sketch (d_model × layers) | Corpus tokens (cumulative target) | Envelope verdict |
|---|---|---|---|---|
| F0 seed | ~12M | 384 × 6 | ~100M | Trains comfortably on the RX 5700 XT (8 GB, fp16 + grad checkpointing) |
| F1 | ~30M | 512 × 8 | ~300M | Fits; batch shrinks, checkpointing on |
| F2 | ~65M | 768 × 12 | ~800M | Fits with care; the honest working ceiling for routine growth |
| F3 | ~125M | 768 × 24 (depth growth) | ~2B | Edge of the envelope: slow, stability-gated, may fail the GPU-health gate — a failed gate is a result, not an obstacle to route around |
| F4 | ~350M | 1024 × 24 | ~7B | **Designed-for only — requires hardware Dither does not yet have.** Never scheduled, never faked. |
| F5 | ~1B | 2048 × 24 | ~20B | **Designed-for only — requires hardware Dither does not yet have.** |

Token targets follow the ~20 tokens/param compute-optimal reference, discounted honestly for a from-scratch corpus the placenta must actually be able to supply; corpus sources are open corpora named in each growth contract (admitted through the placenta like any other corpus — provenance and tier rules do not bend for scale).

- [ ] **Step 1: Write the failing schema tests**

```python
def test_seed_config_validates()                  # F0 shape above validates; params_estimate within 10% of 12M
def test_vocab_is_fixed_32768()                   # any config with vocab_size != 32768 is invalid — growth never touches vocab
def test_learned_position_table_rejected()        # a config naming absolute/learned positions is invalid; positions are RoPE
def test_params_estimate_recomputed()             # author-supplied params_estimate that disagrees with the shapes is rejected, not trusted
def test_f4_f5_marked_hardware_unavailable()      # ladder entries above the ceiling carry requires_hardware_not_owned == true
```

- [ ] **Step 2: Run to verify failure**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_foundation_config.py -v`
Expected: FAIL — schema does not exist.

- [ ] **Step 3: Write foundation-architecture.md**

One section per decision in Interfaces, each ending with the growth consequence ("because of this choice, growth event X is possible / unnecessary / forbidden"). Include the scale ladder table verbatim from Interfaces and a paragraph on why function-preserving growth is the core mechanism: the child starts life *as* the parent, so every growth claim is measurable — preservation is verified numerically (Task 8) and improvement is measured against the parent's own sealed score (Task 9), never asserted.

- [ ] **Step 4: Implement config-schema.json + its validator**

JSON Schema for the config shape in Interfaces, plus a small validator function in the test's module path (`foundation/validate_config.py`): loads the schema, recomputes `params_estimate` from shapes, enforces vocab and RoPE invariants.

- [ ] **Step 5: Run to verify pass**

Run: same pytest command. Expected: PASS (5 tests).

- [ ] **Step 6: Checkpoint**

Copy to `backups/task-7/` + MANIFEST.sha256.

### Task 8: Growth operators — function-preserving expansion, verified numerically

**Files:**
- Create: `skills/womb-memory/scripts/expand.py`
- Create: `skills/womb-memory/scripts/verify-preservation.py`
- Create: `skills/womb-memory/scripts/train-foundation.py`
- Create: `skills/womb-memory/tests/test_womb_expansion.py`
- Test: `skills/womb-memory/tests/test_womb_expansion.py`

**Interfaces:**
- Consumes: Task 7's config schema + decisions; PyTorch (CPU-sized configs in tests; GPU only via the gated runner at real scale).
- Produces:
  - `expand.py` CLI: `expand.py --parent <parent.ckpt> --parent-config <json> --child-config <json> --out <child.ckpt>` — applies, per the child config's `growth.event`: widening (for every widened tensor: replicate units per a recorded replication map; divide outgoing weights by replication count — Net2Net), deepening (insert blocks whose output projections are zero-initialised so each inserted block computes the identity), or both (widen first, then deepen). Writes `<child.ckpt>.lineage.json`: `{parent_hash, child_hash_at_expansion, parent_config, child_config, replication_maps, inserted_blocks, expanded_at}` — hashes bound at the expansion point, before any further training (weight inheritance is ledgered lineage, spec amendment).
  - `verify_preservation(parent_ckpt, child_ckpt, probes: list[str]) -> {"max_logit_diff": float, "n_probes": int, "preserved": bool}` and CLI `verify-preservation.py --parent <ckpt> --child <ckpt> --probes <probes.txt>` printing that JSON. **Verification protocol (Review Focus #4):** both models in `eval()` mode, dropout disabled, no gradient, fixed probe set of **≥256 diverse prompts** (the test uses a generated 256-prompt fixture), bar `max_logit_diff < 1e-4` in fp32 comparison (comparison runs in fp32 even if training is fp16 — precision theatre is how preservation lies).
  - `train-foundation.py` CLI: `train-foundation.py --config <json> --corpus <dir> --out <ckpt-dir> [--init-from <ckpt>]` — plain PyTorch training loop (seed pretraining and growth continued-pretraining use the same runner; `--init-from` is the expanded child for growth). Checkpoints to the Data volume at contract intervals, hash-verified landed during the run (Global Constraint 9); plain process, no restart wrapper (Constraint 8). This runner is only ever invoked by Task 9's gated dispatch, never by hand outside a contract.

- [ ] **Step 1: Write the failing tests (tiny CPU config: d_model 64, 2 layers, vocab 512-fixture)**

```python
def test_widen_preserves_function()        # expand 64->96 wide: verify_preservation max_logit_diff < 1e-4 on the 256-probe fixture
def test_deepen_preserves_function()       # insert 1 identity block: same bar
def test_widen_plus_deepen_preserves()     # both operators composed: same bar
def test_lineage_record_binds_hashes()     # lineage.json parent_hash == sha256(parent.ckpt), child_hash_at_expansion == sha256(child.ckpt as written by expand.py)
def test_train_mode_child_fails_verification()  # negative control (Review Focus #4): a child left in train() mode with dropout active must NOT pass — proves the protocol's eval-mode step is load-bearing
```

- [ ] **Step 2: Run to verify failure**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_expansion.py -v`
Expected: FAIL — `expand.py` not found.

- [ ] **Step 3: Implement expand.py**

Widening and deepening exactly per Interfaces. The replication map must be persisted (random-but-seeded unit selection is fine; unrecorded randomness is not — the expansion must be replayable from the lineage record alone).

- [ ] **Step 4: Implement verify-preservation.py**

Protocol exactly per Interfaces: fp32, eval mode, ≥256 probes enforced (fewer probes = exit 2 with `probes_below_minimum`, not a quiet pass).

- [ ] **Step 5: Run to verify pass, including the negative control**

Run: same pytest command. Expected: PASS (5 tests). If the negative control (test 5) passes verification instead of failing, the protocol is broken — fix the protocol, not the test.

- [ ] **Step 6: Implement train-foundation.py (minimal, gated by design)**

Training loop with checkpoint-to-Data-volume + in-run hash verification + a `--selftest` mode that trains the tiny fixture config for 20 steps on CPU and exits 0 (this is the only mode tests exercise). Full-scale behaviour is contract-driven and untested by design — it runs only under Task 9's gates on the real GPU.

- [ ] **Step 7: Run the selftest + full suite**

Run: `python3 scripts/train-foundation.py --selftest && python3 -m pytest tests/ -v`
Expected: selftest exit 0; all womb tests PASS.

- [ ] **Step 8: Checkpoint**

Copy to `backups/task-8/` + MANIFEST.sha256.

### Task 9: Growth as a Womb event — growth gestations in the lifecycle

**Files:**
- Modify: `skills/womb-memory/scripts/gestation.py` (foundation growth contract validation, Step 2)
- Modify: `skills/womb-memory/scripts/birth-run.sh` (foundation dispatch branch, Step 3)
- Create: `skills/womb-memory/tests/test_womb_growth.py`
- Test: `skills/womb-memory/tests/test_womb_growth.py`

**Interfaces:**
- Consumes: Task 7's config + ladder; Task 8's `expand.py` / `verify_preservation` / `train-foundation.py`; Task 6's gate/pre-flight/certificate machinery (growth reuses it — a growth birth is a birth).
- Produces: a **growth gestation** is a gestation with `class == "foundation"` and a contract `growth` field: `{parent_gestation, parent_ckpt_hash, child_config, target_step: "F0"|"F1"|"F2"|"F3"|"F4"|"F5", corpus_sources[], readiness{...}, stillbirth{...}}`. Lifecycle rules:
  - Steps F4/F5 are **refused at contract validation** while the hardware ceiling stands (`requires_hardware_not_owned`) — designed-for, never scheduled (Task 7 ladder).
  - The growth culmination sequence, enforced by the birth dispatch branch in order: (1) `expand.py` produces the child + lineage record; (2) `verify-preservation.py` must report `preserved: true` **before any training** — a preservation failure is a stillbirth of the growth event with the parent untouched; (3) continued pretraining via `train-foundation.py --init-from <expanded child>` on the growth gestation's placenta-curated corpus, under Task 6's pre-flight (REAL_PC, GPU stability, Data volume, moratorium) and checkpoint discipline; (4) sealed eval the same way the parent's baseline was run: the child must **beat the parent's sealed-eval score** by the contract margin; (5) pass → birth certificate naming parent and child hashes, the child becomes the lineage head, registered in shadow like every newborn; fail → **growth stillbirth**: child archived read-only with its stillbirth certificate and diagnosis, **the parent remains the live lineage head**, ledgered — the lineage never advances on a failed growth.
  - Every growth event is a birth in the registry: `memory/womb-births/<child-gestation-id>.certificate.json` carries `birth_kind: "growth"`, `parent_ckpt_hash`, `child_ckpt_hash`, `preservation: {max_logit_diff, n_probes}`, and the sealed-eval pair (parent score, child score) with tier + caveat.

- [ ] **Step 1: Write the failing tests**

```python
def test_f4_growth_contract_refused()            # target_step F4 -> validate_contract returns the hardware-ceiling error
def test_growth_contract_requires_parent_hash()  # missing parent_ckpt_hash -> invalid
def test_preservation_failure_blocks_training()  # dispatch fixture with a corrupted expanded child: birth-run foundation branch exits before any train invocation (assert via a stub train-foundation that records invocations — zero recorded)
def test_growth_stillbirth_keeps_parent_head()   # fabricated failing eval for a growth birth: lineage head in womb-state.json is still the parent gestation
def test_growth_certificate_shape()              # fabricated passing eval: certificate has birth_kind growth, both hashes, preservation block, both scores with tier + caveat
```

- [ ] **Step 2: Run to verify failure; then extend gestation.py validation**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/test_womb_growth.py -v`
Expected: FAIL. Then: add the `growth` field validation to `validate_contract` (parent hash present, child config validates against Task 7's schema, target_step within the owned-hardware ladder).

- [ ] **Step 3: Add the foundation branch to birth-run.sh**

Branch on contract class: foundation gestations run the five-step culmination sequence in Interfaces instead of the Unsloth adapter path; every Task 6 refusal/pre-flight exit code applies unchanged (3 refused, 2 pre-flight, 0 dispatched). The preservation gate sits between expansion and training and cannot be skipped by flag.

- [ ] **Step 4: Run to verify pass**

Run: same pytest command, then the full suite. Expected: all PASS; the stub-training assertion proves no training happens on preservation failure.

- [ ] **Step 5: Checkpoint**

Copy to `backups/task-9/` + MANIFEST.sha256 (include both modified files).

### Task 10: Wiring — daemon row, flows, immune patrol, heartbeat bar 19→20

Order matters (contract §4e): organ files already exist (Tasks 2–9), so the pulse goes 20/20 on its next firing; the checker and card edits land in this same work cycle. **Expect exactly one check cycle of `organs_present` FAIL during this task and say so in the delivery report** — there is no atomic option.

**Files:**
- Modify: `brain-daemon.sh` (JOBS table, `brain-daemon.sh:92-122`)
- Modify: `core/gate/flows.json`
- Modify: `skills/immune-system-memory/scripts/immune-patrol.sh` (ORGAN_STATE, `:41-50`)
- Modify: `skills/immune-system-memory/scripts/immune-stations-update.py` (ASPECT_ORGAN, `:28-41`)
- Modify: `~/workspace/bin/heartbeat-check` (`:52-56` + new check functions)
- Modify: `~/HEARTBEAT.md` (`:6` + three new check lines)
- Create: `skills/womb-memory/tests/test_womb_wiring.sh`
- Test: `skills/womb-memory/tests/test_womb_wiring.sh`

**Interfaces:**
- Consumes: contract §3d/§4/§7 verbatim values.
- Produces: JOBS row exactly `womb_sweep|direct|0,4,8,12,16,20|29|womb-memory/scripts/gestation-sweep.sh` (minute **29**, contract §3d candidate 1); flows `womb-state` (contract §7a minimum object, producer `womb-memory/gestation-sweep.sh`), `womb-ledger` (kind log, semantics append, store `memory/womb-ledger.jsonl`), `womb-corpus` (store `memory/womb-corpus/`), `womb-births` (store `memory/womb-births/`); ORGAN_STATE entry `[womb]="womb-state.json"`; ASPECT_ORGAN entries `"womb face": "womb"`, `"placenta barrier": "womb"`, `"womb conservation": "womb"` (so the named aspects below station under organ `womb`; the generic `organ womb` aspect needs no entry, contract §7c); heartbeat-check `check_organs_present` bar `"20"/"20"` + `(bar 20/20)`; three new checks in heartbeat-check with matching HEARTBEAT.md lines, names exact:
  - `womb_face_fresh` — source: `WOMB_STATE.md` mtime | bar: <= 65 minutes old (the round rides the daemon cadence; its face must advance with it)
  - `placenta_barrier_leak` — source: `lastBarrierProbe.leaked` in `memory/womb-state.json` | bar: leaked == 0 on the most recent probe, probe no older than 26 hours
  - `womb_conservation_balanced` — source: `lastRound.conservation` in `memory/womb-state.json`, recomputed via `gestation-sweep.py`'s `conservation_balanced` | bar: conservation OK and recomputation agrees

- [ ] **Step 1: Write the failing wiring test**

```bash
# test_womb_wiring.sh — asserts:
# 1. brain-daemon.sh --check exits 0 and its table lists womb_sweep at minute 29
# 2. flows.json parses and contains ids womb-state, womb-ledger, womb-corpus, womb-births
# 3. immune-patrol.sh contains [womb]="womb-state.json"
# 4. heartbeat-check source compares organs against "20" and HEARTBEAT.md bar reads 20/20
# 5. HEARTBEAT.md contains check lines named exactly womb_face_fresh, placenta_barrier_leak, womb_conservation_balanced, and heartbeat-check implements all three (checker fails on unimplemented names — contract §4c)
```

- [ ] **Step 2: Run to verify failure**

Run: `bash ~/.atlas-brain/workspace/skills/womb-memory/tests/test_womb_wiring.sh`
Expected: FAIL at assertion 1.

- [ ] **Step 3: Add the daemon JOBS row**

Insert the row from Interfaces into the JOBS table (keep the table's grouping/comment conventions; minute 29 is unused — contract §3c). Run `~/.atlas-brain/workspace/brain-daemon.sh --check`: Expected: new row `ok`, exit 0, no minute collision reported.

- [ ] **Step 4: Register the flows**

Add the four flow objects to `core/gate/flows.json` following the glymphatic flow shapes (contract §7a); validate the file parses (`python3 -m json.tool`). Then run one glymphatic sweep: Expected: `memory/womb-state.json` is **not** reported as an orphan.

- [ ] **Step 5: Register with the immune patrol**

Add the ORGAN_STATE entry and the three ASPECT_ORGAN entries from Interfaces. Run one patrol: Expected: the patrol block shows `organ womb: fresh` (or a truthful stale verdict if the round has not run — never a missing-organ silence).

- [ ] **Step 6: Move the bar to 20/20 + add the three checks**

Edit `heartbeat-check:56` (`"19"`→`"20"` twice, bar text `20/20` — do not touch the `.pyc` or `.bak` copies, contract §4b), implement the three new check functions beside the other consulted/freshness checks, and edit `~/HEARTBEAT.md`: bar `19/19`→`20/20` on the organs_present line with the Dither-ruling parenthetical unchanged, plus the three new check lines in the same one-line format. Check names must match the checker exactly — the checker fails on any card name with no implementation.

- [ ] **Step 7: Run to verify pass**

Run: `bash ~/.atlas-brain/workspace/skills/womb-memory/tests/test_womb_wiring.sh && ~/workspace/bin/heartbeat-check`
Expected: wiring test PASS; heartbeat-check runs with the womb checks implemented (individual check verdicts may truthfully FAIL on freshness before the next pulse — what must not appear is an unimplemented-name error).

- [ ] **Step 8: Checkpoint**

Copy all modified files to `backups/task-10/` + MANIFEST.sha256.

### Task 11: Final verification — harness_verification enumeration with the Womb as organ 20

**Files:**
- Create: `docs_dev/womb/VERIFICATION.md` (the enumeration record)
- Test: the full womb suite + `brain-daemon.sh --check` + `heartbeat-check` + one live pulse cycle

**Interfaces:**
- Consumes: `~/workspace/custom-skills/harness_verification/SKILL.md` — follow it; criteria written **before** looking, every section enumerated, verdict drawn from the enumeration only.
- Produces: VERIFICATION.md recording, section by section with timestamps: processes/supervision (exactly one daemon, one keeper; no womb process is long-running — the round is a daemon job, births are plain processes), organs one by one (20 enumerated by name, womb's state face + `lastConsultedAt` freshness read live), pipelines/backlogs (womb ledger tail, conservation recomputed), schedules (daemon `--check` output; the womb row's last firing in `memory/daemon-job-output.log`), self-mod gate (no womb birth has bypassed Atlas's gate — from the ledger: every `birth_dispatched` has a matching gate signature record), language checks (no stock witness phrasing in womb-facing texts), and the throughput bar applied to the womb's own aspects (face fresh, barrier leak 0, conservation balanced).

- [ ] **Step 1: Write the pass criteria before running any check**

In VERIFICATION.md, before any output: the criteria list — pulse reads `organs 20/20 present`; `heartbeat-check` passes `organs_present`, `womb_face_fresh`, `placenta_barrier_leak`, `womb_conservation_balanced`; `brain-daemon.sh --check` exit 0; full womb test suite PASS; conservation recomputation agrees with state; zero womb material exists outside registered stores.

- [ ] **Step 2: Run the full enumeration**

Run: `cd ~/.atlas-brain/workspace/skills/womb-memory && python3 -m pytest tests/ -v; bash tests/test_womb_scaffold.sh; bash tests/test_womb_birth_gates.sh; bash tests/test_womb_wiring.sh; ~/.atlas-brain/workspace/brain-daemon.sh --check`
Expected: all PASS / exit 0.

- [ ] **Step 3: Verify one live pulse cycle**

Wait for (or hand-fire, per the doctor's authorised pattern) one helm pulse after the Task 10 wiring, then run `~/workspace/bin/heartbeat-check`.
Expected: the pulse line reads `organs 20/20 present`; heartbeat-check passes all four womb-relevant checks. Record the exact pulse timestamp in VERIFICATION.md — quote it, never say "recent".

- [ ] **Step 4: Adversarial second pass**

Re-read the spec §6 safeguard list and, for each safeguard, name the live evidence that it holds (test name, ledger line, or check) — hunting specifically for the failure least wanted: a path by which material reaches a corpus without a placenta decision, or a birth dispatches without a gate signature. Any gap found is a defect: fix it under the task that owns the code, re-run that task's tests, and record the fix in VERIFICATION.md. No gap may be smoothed over in prose.

- [ ] **Step 5: Write the verdict + checkpoint**

VERIFICATION.md ends with one overall verdict drawn from the enumeration: what runs, what is stale, what is missing, what remains unknown (at minimum: real-corpus spike status if still PARTIAL, and the first real birth — unattempted until a gestation is admitted and codypc routes are live). Checkpoint to `backups/task-11/` + MANIFEST.sha256.

---

## Self-Review (writing-plans checklist, run 2026-12-01)

**1. Spec coverage.** §6 duty/inputs/outputs/state/cadence → Tasks 2–4 (face, state, ledger, corpus store, signals are face sections + state fields; hormone *channels* are represented as state fields read by heartbeat/PFC, not a new signal bus — noted as the one deliberate simplification, consistent with §4's "no new machinery" constraint round). Placenta + barrier tests → Tasks 1, 4, 5. Trimesters → Task 3. §7a triggers → Task 4 Step 4. §7b tiering → Task 1 + Task 4 placenta pass. §7c procedure → Task 6 Steps 3–4 + the dispatched-job terms in Task 6 Interfaces. §7d birth criteria → Task 6 Steps 5–6. §7e stillbirth/fates/escalation → Task 6 Interfaces (certify) + Task 9 (growth stillbirth). §8 spike → Task 1, first, gating. Foundation amendment (Dither, 2026-12-01) → Tasks 7–9. Immune aspects + HEARTBEAT.md lines named in spec §9 → Task 10. Verification (§9) → Task 11. **Gap found and fixed during review:** the spec's §6 lists `readiness %` on the face — Task 2 Step 4's Gestations section carries it. **Remaining known gap:** no task builds a dashboard fragment (contract §1c: optional, glymphatic has none) — accepted, not an oversight.

**2. Step scan.** Every step names one action with a checkable result; code blocks appear only where the spec pins exact values (test names/assertions, the conservation law, exit codes, the ladder) or where an algorithm is not determined by a signature (Net2Net split rule, Task 8 Interfaces). No "handle edge cases" lines remain.

**3. Type consistency.** Decision record fields identical in Tasks 1/4. `at_term` triggers named identically in Tasks 4/5/6. Exit codes 0/2/3 used with the same meanings in Tasks 4 (0/2) and 6/9 (3/2/0 — refused/pre-flight/dispatched; Task 4's sweep has no refusal path, so no clash). State names identical in Tasks 3/4/6/9. `conservation_balanced` defined in Task 4, consumed by that name in Task 10. `verify_preservation` signature identical in Tasks 8/9.

**4. Review Focus.** All five lines are pinned: #1 → Task 1 Step 5; #2 → Task 6 Step 4 + Step 6; #3 → Task 4 Step 7; #4 → Task 8 Step 5 (incl. negative control); #5 → Task 4 Step 8.

**5. Proportion.** Spec: 478 lines. This plan: ~700 lines including the file map and ladder table — decisions and interfaces, not program text; script bodies are specified by signature + pinned values throughout, per the skill's transcript test.

## Execution Handoff

Plan complete and saved to `~/.atlas-brain/workspace/docs_dev/womb/plan.md`. Please review the plan. Which execution approach do you prefer?

- **Subagent-driven** — a fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** — I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end.

**For this plan I recommend Subagent-driven**, because the tasks chain tightly through shared interfaces (Decision record, state schema, exit codes) across eleven tasks, and a shipped mistake in the gate or preservation code would be a false birth certificate — the costliest error this organ can make. Does the plan capture what you want, and which approach should we use?
