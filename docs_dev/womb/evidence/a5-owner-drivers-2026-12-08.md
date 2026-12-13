# A5 owner drivers — 2026-12-08

## Scope and result

Implemented safe scratch drivers for operational checks with an explicit fixture path and a replayable execution route. The v2 suite still contains 20 organs and 92 verbatim checks. Taxonomy: 23 directly readable data-file checks, 7 owner-driver checks, and 62 checks not runnable here for the stated reasons below.

No live `memory/` tree, evaluated checkpoint, checkpoint SHA-256, or tier-eligibility manifest exists in this checkout. No score was produced. The known untrained seed was not loaded or scored. No owner text cases, prompt/expected pairs, corpus, tokenizer, live ledger, service, or network access was used.

## Taxonomy for all 92 checks

Classification follows `a5_score.py`'s current instrument-path dispatch. Category (a) means the instrument path resolves to a direct data file that the generic reader can read without writes. Its current bar matcher only searches for the complete bar string; it does not parse JSON or calculate freshness/count relationships. Those bars can still score 0. The checkout has no `memory/` tree, so none of these files was read in this stream.

Category (b) means a scratch driver runs the named local instrument. Each distinct check has its own wrapper; `driver_support.py` shares the scratch setup and evidence format. Category (c) means a specific dependency prevents a safe, honest run; its reason is listed below.

| Organ | (a) direct data | (b) owner driver | (c) other blocker |
| --- | --- | --- | --- |
| acc-error-memory | 1: ACC-SCREEN | 0 | 5: ACC-ENC, ACC-CAL, ACC-RESOLVE, ACC-CONSULT, MOD-PROBE |
| amygdala-memory | 2: AMY-DRAIN, AMY-NAMED | 0 | 3: AMY-LOG, AMY-SYNC, MOD-PROBE |
| anterior-cingulate-memory | 2: ACG-STATE, ACG-DEFER | 0 | 3: ACG-ENC, ACG-CONSULT, MOD-PROBE |
| basal-ganglia-memory | 0 | 2: BG-SELECT, BG-DECAY | 2: BG-LOAD, MOD-PROBE |
| cerebellum-memory | 1: CER-STATE | 0 | 3: CER-HEALTH, CER-CAL, MOD-PROBE |
| claustrum-memory | 0 | 2: CLA-BIND, CLA-SYNC | 2: CLA-STATE, MOD-PROBE |
| executive-function | 0 | 1: EXE-CYCLE | 2: EXE-STATE, MOD-PROBE |
| glymphatic-memory | 1: GLY-LEDGER | 0 | 3: GLY-SWEEP, GLY-STATE, MOD-PROBE |
| heartbeat-memory | 3: HB-PULSE, HB-MERGE, HB-QUEUE | 0 | 3: HB-CARD, HB-SINGLE, MOD-PROBE |
| hippocampus-memory | 1: HIP-INDEX | 0 | 4: HIP-BATCH, HIP-CHAIN, HIP-CONSOL, MOD-PROBE |
| hypothalamus-memory | 1: HYP-LEDGER | 0 | 3: HYP-REG, HYP-STATE, MOD-PROBE |
| immune-system-memory | 2: IMM-JAM, IMM-QUEUE | 0 | 3: IMM-PATROL, IMM-STATIONS, MOD-PROBE |
| insula-memory | 1: INS-STATE | 0 | 3: INS-ECHO, INS-FIELD, MOD-PROBE |
| prefrontal-cortex-memory | 1: PFC-STATE | 0 | 3: PFC-ASK, PFC-DECIDE, MOD-PROBE |
| self-mod-runner | 0 | 0 | 4: SMR-TICK, SMR-RECORDS, SMR-GATE, MOD-PROBE |
| social-memory | 1: SOC-STATE | 0 | 4: SOC-READ, SOC-DECAY, SOC-LOOPS, MOD-PROBE |
| thalamus-memory | 2: THA-SLA, THA-RECEIPTS | 0 | 3: THA-GATE, THA-ROUTE, MOD-PROBE |
| verification-memory | 1: VER-CUSTODY | 1: VER-SCORER | 3: VER-DECLARED, VER-MODULE, MOD-PROBE |
| vta-memory | 2: VTA-JUDGED, VTA-STATE | 1: VTA-LOG | 1: MOD-PROBE |
| womb-memory | 1: WOMB-SEALED | 0 | 5: WOMB-CONSERVE, WOMB-BARRIER, WOMB-CHAIN, WOMB-BARS, MOD-PROBE |
| **Total** | **23** | **7** | **62** |

### Category (c) reasons

- `MOD-PROBE` appears in every organ: no evaluated checkpoint is present. The owner probe needs the loaded six-block checkpoint and its verified config. The driver receives that loaded model through the scorer when a valid checkpoint exists. Its scratch guard was tested with the exact known seed hash and refused it with `known untrained F0 prequalification seed is not an evaluated checkpoint`. No checkpoint was synthesized. Real-checkpoint execution remains untestable here.
- `THA-ROUTE`: suite status is `data_pending`; the referenced fixed probe set and expected routes are absent. It also requires an evaluated checkpoint. No routes or probes were invented.
- `PFC-DECIDE`: the owner ask fixtures and requested JSON shapes are absent, as recorded by S34. No prompts or expected output were authored.
- `HB-CARD` and `HB-SINGLE`: require the host heartbeat executable and live process list. This checkout cannot establish either live condition; no service was started or inspected.
- `PFC-ASK`: requires a live ask/answer/merge path. Network and live queue operations are out of scope.
- `SMR-TICK`: would trigger monitor/proposal-cycle work, including the self-mod path. It was not launched. `SMR-RECORDS` has no current records in this checkout. `SMR-GATE` needs a receipt or skip note for the current cycle; neither is supplied.
- `CER-CAL`: the named `calibration.sh`, `calibration-lookup.sh`, and `get-calibration.sh` files present in this checkout are lookup readers, not the calibration writer the bar describes. Running them cannot establish the named calibration run.
- `VER-DECLARED` and `VER-MODULE`: invoke broad manifest-driven test sweeps whose declared tests do not provide a scratch-only guarantee for all state paths. They were not run from this driver stream.
- Every other category-(c) non-`MOD-PROBE` script check needs current owner state, a live drain/log/corpus/relationship input, or a state mutation without an explicit scratch contract. Those data are absent here; making fixtures would require assuming undocumented input shapes. Direct data checks remain category (a) because their generic read route exists, even though their files are absent from this checkout.

## Drivers and replay evidence

The seven category-(b) wrappers are one per distinct check instrument: `driver_bg_select.py`, `driver_bg_decay.py`, `driver_cla_bind.py`, `driver_cla_sync.py`, `driver_exe_cycle.py`, `driver_vta_log.py`, and `driver_ver_scorer.py`. None of these instrument paths repeats as the same check family, so per-check wrappers keep the owner command and bar explicit. `driver_support.py` provides the shared safety boundary.

Each run creates a unique temporary workspace under `scratch/a5-owner-drivers/`, sets `HOME`, `WORKSPACE`, and temporary paths there, strips proxy and SSH variables, captures stdout/stderr, and removes the temporary tree on exit. Drivers accept only allowlisted check IDs and source paths under the checkout. No runtime shim is used for `flock`; the Python 3 executable-name shim, when needed on Windows, is copied only into the temporary scratch directory and removed with it. Checked fixture files contain state shape only; they contain no prompts or expected text.

| Check | Instrument command | Scratch result | Outcome | Driver evidence SHA-256 |
| --- | --- | --- | ---: | --- |
| BG-SELECT | `action-select.sh --options '[{"id":"fixture-action","score":0.5}]' --epsilon 0 --no-record` | exit 0; one selected action observed | 1 | `86c66400ff37b7025ccb28e4a801f27ff18b9b7ed474b582dce2eaae2a9432c1` |
| BG-DECAY | `decay-habits.sh` | exit 0; scratch state remained readable; dashboard refresh reported missing `flock` but parent instrument returned 0 | 1 | `167dd4e1c504dee5b61f91911bfb576cbe44fd5451c4ff42bb5d8ec9af59e1cc` |
| CLA-BIND | `bind.sh` | exit 0; bound state file written in scratch | 1 | `fc39847b4d91e274b0fffc3187cf68333a4f86dfe037296eb98e1aa8b4284cd3` |
| CLA-SYNC | `sync-state.sh` | exit 0; state face written in scratch | 1 | `339d07f19db6af662f1851e942e61c9dac1303fd36efa83bc772fa83ff920a5d` |
| EXE-CYCLE | `run-cycle.sh --no-promote --dry-run` | exit 127 at `flock: command not found`; no shim used | 0 | `47782519ae0b243146155e6aa54f6cf05a3dec02ce1fdf77ad5818672bc9d660` |
| VTA-LOG | `log-reward.sh --type accomplishment --source scratch-fixture --intensity 0.5` | script exited 0 and appended one pretty-printed multiline scratch JSON record; the owner rejection fixture is absent, so the full positive+rejection bar remains unobserved | 0 | `41032110a3a1e876488967e84161211f5b6d69756ce809aabcac1ef71648b1f8` |
| VER-SCORER | `python score_sealed.py` with `WOMB_ARTIFACT` unset | exit 2; `EVAL FAILURE` line observed; no score emitted | 1 | `020b0f77a64d53619c7beba280b1880d855284fede3c8de92af393bf9a13099d` |
| MOD-PROBE seed guard | `mod_probe_driver.run_loaded()` with the recorded seed-hash fixture | exit 1; exact known-seed refusal observed; no model loaded | 0 | `7a2933da459c44d45860269b4f3105263b8588a5a3f4fa2f72af7d2bde23989d` |

The driver test `python skills/womb-memory/scripts/a5-drivers/test_drivers.py` ran all seven wrappers against their scratch fixtures, recomputed each driver's evidence hash, asserted scratch cleanup, and tested the MOD-PROBE seed guard. Five of seven category-(b) bars were established; EXE-CYCLE and VTA-LOG remain 0 for the reasons above. MOD-PROBE is not a scratch model pass: only its seed refusal was tested. No real checkpoint is available.

## Runner dispatch

The scorer already had a per-check dispatch point inside `score()`. Six script checks now dispatch to their allowlisted scratch wrappers through `_run_owner_driver()` before `_run_instrument()`. `VER-SCORER` uses the same dispatch. Unregistered scripts remain fail-closed in `_run_instrument()` as not-run/outcome 0. Per-check evidence now includes `driver_command`, captured instrument `output`, `observed_bar_text`, driver evidence SHA-256, and a canonical per-check evidence hash; the per-organ hash still covers all check evidence.

`MOD-PROBE` remains on its loaded-checkpoint branch. `validate_inputs()` still accepts only contract v2, rejects the known seed, and refuses missing checkpoint/tokenizer/suite/eligibility bindings. The loaded probe driver independently refuses the exact seed hash. No score path bypasses those checks.

## Reframed dry-run

Command, same form as S38:

```text
python skills/womb-memory/scripts/a5_score.py --contract-version 2 --checkpoint F0.pt --tokenizer 'C:/Users/cody/Documents/The Biometronic Harness/feedstock-staging/a5-production-tokenizer-2026-12-05/verified-run/founding-tokenizer.json' --organ-suites docs_dev/womb/evidence/a5-organ-suites-v2-2026-12-08.json --tier-eligibility tier-eligibility.json --output a5-scores.json --dry-run
```

Exit code: `2`.

Complete output, verbatim:

```text
checkpoint: missing file
tier_eligibility_manifest: missing file (0 tier-eligible tokens established)
checkpoint_sha256: missing or malformed expected hash
```

No `a5-scores.json` was written. No real scoring ran.

## Updated unblock list

1. **Open:** an authorized process must produce and identify an evaluated F0 checkpoint. Never substitute seed `4df8d0db35c1373453a5b6b762b68fdc16a3f5a41d3618bf23bad8d1115d1fd1`.
2. **Open:** provide that evaluated checkpoint's SHA-256.
3. **Open:** provide an authoritative tier-eligibility manifest with positive eligible-token count, bound to the exact checkpoint, tokenizer, and v2 suite bytes.
4. **Addressed for runnable owner-driver checks:** seven category-(b) checks now have allowlisted drivers and scratch fixtures. Category-(c) checks remain outcome 0 until their stated checkpoint, live inputs, host tools, or owner fixtures are available; no pass was inferred.
5. **Open:** rerun dry-run after inputs validate. Score only after every instrument has completed; obtain independent replay and authorized gate review separately.

## Acceptance and limits

- A5 remains unmeasured for all 20 organs. Scratch driver outcomes do not create A5 scores or establish floor passage.
- S38 unblock-list items 1–3 remain open. Item 5 remains open.
- Contract v1, S38's metric receipt, S34's owner-case receipt, and prior receipts were not edited.
- No corpus acquisition, tokenizer retraining, training run, checkpoint creation, signing, certificate, network call, install, live-state write, or service restart occurred.
