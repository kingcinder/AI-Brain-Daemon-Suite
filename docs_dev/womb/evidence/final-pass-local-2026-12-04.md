# Final pass read-only gates and Windows verification

December 4, 2026 Pacific. Build `28233a87afb100c391b6542357f61486242e89de`. The Womb and CI tests below use local fixtures. The [Atlas reader record](final-pass-live-readers-2026-12-04.json) reports computations on the running workspace.

## Baseline and gate results

- `git ls-remote https://github.com/kingcinder/AI-Brain-Daemon-Suite.git refs/heads/main` initially returned `28233a87afb100c391b6542357f61486242e89de`. The Windows tracked tree matched that commit before this pass when Git ignored end-of-line differences and Windows executable modes. Later read-back returned `d03b643d2f55d497b25721ed429ef327146e7bf9`. `git diff --name-status 28233a87 FETCH_HEAD` reported only `A docs_dev/womb/finish-out-prompt.md`.
- `ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -o ConnectionAttempts=1 atlas 'hostname; date -u +%Y-%m-%dT%H:%M:%SZ'` first exited 255 with `channel 0: open failed: connect failed: Connection refused`, `stdio forwarding failed`, and `Connection closed by UNKNOWN port 65535`. After Atlas restored the listener, the login returned `htch-runtime` as `atlas`. Traversal first returned `Permission denied` for `/home/hatch/.atlas-brain/workspace`. After the owner set the ACL, the workspace read and traversal checks passed and the write-access check returned false.
- `git diff --name-only -z 61519ca6bdd09eb7e436407af68f9bd87b1d2080 28233a87afb100c391b6542357f61486242e89de` selected the 84 published build files. Hashing the corresponding Git blobs and hashing deployed files in place over SSH returned `84/84` byte-identical. The live daemon was present as PID `25737` during the check. `python3 -B -c 'import importlib.util; print("present" if importlib.util.find_spec("torch") else "absent")'` on Atlas printed `absent`. Womb wiring regression ran in the codypc CPU fixture venv.
- The deployed `womb_bars.py --state memory/womb-state.json` and `womb_conservation.py --state memory/womb-state.json` each exited 1 against live round `round_20261205T062926Z`, which preceded deployment. The first reported `bar_registry_reader_mismatch`. The second recomputed all six buckets as zero and refused the missing recorded quarantine count. The daemon schedules `womb_sweep` at minute 29. The [live evidence](final-pass-live-readers-2026-12-04.json) retains both snapshots and the direct command output.
- The first scheduled v2 round, `round_20261205T072906Z`, wrote its receipt at 11:29:09 p.m. Pacific. Both deployed commands then exited 0 and the live record matched the independently recomputed six zero buckets. A read-only SSH Python invocation removed `lastRound.quarantined` in memory from the actual live input and observed `in_memory_omission_accepted: false`. The source file and ledger stayed in place. The same live record reported `womb_paper_locations_unconfigured` and zero members.
- A5 supplied no live certificate or tokenizer pin. The v2 registry appeared during the live read window, but `memory/womb-gate/founding-alphabet-certificate.json` remained absent. The [structural probe](child-flow-phase-a-fixture.json) and [tokenizer fixture](tokenizer-verification-fixture.json) remain fixture evidence.
- `python skills/womb-memory/scripts/womb_wiring.py --require-frozen --memory <scratch-memory>` exited 3 with `founding_full_alphabet_verification_required` and v2 pin `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. This is the local founding-eligibility refusal before the per-child birth gate.
- `C:/Users/cody/womb/dml-venv/Scripts/python.exe skills/womb-memory/scripts/womb_factor_trace.py --directml --memory <scratch-memory> --trace <new-scratch-jsonl> --synchronize` exited 2 with `womb-factor-trace: founding_full_alphabet_verification_required`. The command stopped before selecting a DirectML device or dispatching an operator. The [historical v1 pass and reset](stability-2026-12-04/) and [CPU trace](low-rank-operator-trace-cpu.json) remain in the record.
- Reading Windows video-controller metadata and the DirectML virtual environment's package metadata found RX 5700 XT driver `32.0.21045.29003`, Python `3.12.10`, torch `2.4.1`, torch-directml `0.2.5.dev240914`, and tokenizers `0.20.3`. This is host inventory. The post-freeze runner must still measure its full device fingerprint and qualification.
- Counting the retained CPU trace's `started` events split its 865 operations into preparation 1–300, forward loss 301–408, backward 409–497, optimizer step 498–507, and tensor checks 508–865. The 89 backward entries establish the starting window for the eventual DirectML trace.

### Certification and admission inputs

- The A5 consumer is `womb_alphabet.py --config <evaluated-founder-config> --tokenizer <byte-bpe-tokenizer.json> --certificate <independent-lineage-certificate.json>`. The source records must bind the evaluated checkpoint, alphabet, tokenizer, child-flow map, v2 registry, and all 20 per-organ results. Each per-organ result carries its measured score, suite version, and evidence hash. The gate signature and verifier must identify the parties that issued and independently checked the record. The 32,768-entry byte-level tokenizer also needs its documented coverage audit.
- D1 uses `womb_admission.py --memory <live-memory> --member <contract-member> --contract <gate-contract.json> --manifests <lot-hash-list.json> counsel --reviewer <independent-counselor>`. The counselor checks the chosen lot hashes against the live sealed fingerprints and contract-named sources. A separate gate replay uses the same inputs with `admit --counselor-report <signed-counselor-report.json> --signature <gate-replay-signature.json>`. The manifests below supply the lot hash list after the contract identifies which lots it permits.

## Windows checks

PowerShell used the Windows CPU fixture venv and Git Bash. `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1` bound fixture compute. The shell fixture helpers supplied Windows temporary paths. The fake transport helper for the birth-gate tests was used only to exercise the existing shell fixtures. The two archived corpus tests ran and retained their original failures.

| Command | Observed result |
| --- | --- |
| `python -m pytest --basetemp <scratch>/pytest-all -q skills/womb-memory/tests` | Exit 1. `2 failed, 236 passed`. Failures were `test_no_tier_promotion_on_handchecked_50` and `test_manifest_count_matches_documented_count`, both requiring `/home/hatch/.atlas-brain/workspace/transcripts/corpus/atlas-conversation.jsonl`. |
| `python -m pytest --basetemp <scratch>/pytest-focused -q skills/womb-memory/tests/test_womb_wiring.py skills/womb-memory/tests/test_womb_blocks.py skills/womb-memory/tests/test_womb_twins.py` | Exit 0. `90 passed`. |
| `bash skills/womb-memory/tests/test_womb_birth_gates.sh` | Exit 0. `PASS=52 FAIL=0`. |
| `bash tests/test_action_selection.sh` | Before patch exit 1. Replaying the pinned action producer against an existing scratch habit file exposed `FileExistsError: [WinError 183] Cannot create a file when that file already exists`. Changed to `os.replace` on the same-volume temporary file. After patch exit 0 and `Results: 5 passed, 0 failed`. |
| `bash tests/test_autonomy_report.sh` | Before patch exit 1, `AssertionError: provenance events.jsonl written`. Tracing the producer's child revealed `Windows Subsystem for Linux has no installed distributions.` despite `shutil.which("bash")` finding Git Bash. The producer now launches that resolved executable with forward-slash paths. After patch exit 0 and `provenance events logged per autonomy-mode decision: ok`. |
| `bash -x tests/test_backfill_history.sh`, then `bash tests/test_backfill_history.sh` | Initial run completed with `15 passed, 2 failed`. Windows text output left CR bytes in timestamp and pass-rate lines. Python now emits LF for timestamps, jq emits binary output at the date and JSONL boundaries, and the pass-rate assertion uses jq binary output. After patch exit 0 and `Backfill History Tests: 17 passed, 0 failed`. The earlier stall did not reproduce. |
| `bash brain-daemon.sh --check` with the suite as `WORKSPACE` | Exit 1. Targets checked, followed by `openclaw: NOT FOUND — spawn-type jobs will be skipped with a warning until this is fixed` and `1 problem(s) found above`. This was the Windows schedule check. |
| `timeout 420s bash scripts/ci-gate.sh` | Manifest and job-table steps passed. Step 3 reached `Skill unit tests: 33 passed, 25 failed`, exit 25. Action selection, autonomy report, and backfill passed within the replay. Other failures included missing `flock`, missing `/proc/sys/kernel/random/boot_id`, and CR in numeric shell comparisons. |
| `bash skills/verification-memory/scripts/run-declared-tests.sh --timeout 60` | Exit 1. `verification: 49 declared test(s) — 23 passed, 26 failed`. The Womb scaffold, birth shell assertions, and 233 Python fixtures all passed. A repeat confined the Python transport shim to the birth fixture and returned the same counts. |
| GitHub API workflow-run lookup for the push event at `28233a87` and `d03b643d` | No runs returned for either commit. The published baseline has no hosted push result from this lookup. |
| `timeout 120s bash tests/run_phase1_harness.sh` | Exit 1. `19 passed, 7 failed`. Missing `flock` prevented PID lock, semaphore reacquisition, and reader/writer lock checks. The schema sample and closed-loop decision harness also failed. |
| `timeout 120s bash tests/run_phase2_harness.sh` | Exit 1. `10 passed, 11 failed`. `core/executive/propose-goals.sh: line 68: flock: command not found` prevented queue and promotion writes. |
| `timeout 120s bash tests/run_phase3_harness.sh` | Exit 1. `14 passed, 9 failed` with the Womb-only `PYTHONPATH` helper removed. A prior run with that helper inherited by Phase 3 could not import `pathguard`. The clean retry accepted the benign target, then reached `core/locks/rwlock.sh: line 134: flock: command not found` and failed deployment/rollback checks. |

### Failing entries in the Windows replays

The CI gate stopped at step 3 after emitting these failures. The manifest-driven runner executed separately and reported the entries in the second block.

```text
FAIL test_cerebellum_calibration.sh
FAIL test_cerebellum_prediction.sh
FAIL test_chaos_injection.sh
FAIL test_claustrum_binding.sh
FAIL test_closed_loop_ranking.sh
FAIL test_dashboard_fragments.sh
FAIL test_dashboard_learning_signals.sh
FAIL test_dashboard_serve.sh
FAIL test_files_map_gate.sh
FAIL test_gate_neuromod.sh
FAIL test_glymphatic_clearance.sh
FAIL test_heartbeat_get_state.sh
FAIL test_hippocampus_replay.sh
FAIL test_hypothalamus_regulation.sh
FAIL test_atlas_proposal_modes.sh
FAIL test_learning_signal_routes.sh
FAIL test_m5_proposal_linkage.sh
FAIL test_neuromod_state.sh
FAIL test_pfc_get_state.sh
FAIL test_proposal_arbitration.sh
FAIL test_semaphore_recovery.sh
FAIL test_social_spe.sh
FAIL test_thalamus_gate.sh
FAIL test_thalamus_relay.sh
FAIL test_workspace_broadcast.sh
```

```text
FAIL  acc-error-memory  tests/run_phase1_harness.sh  (exit 1, 16s)
FAIL  anterior-cingulate-memory  tests/test_learning_signal_routes.sh  (exit 127, 6s)
FAIL  cerebellum-memory  tests/test_cerebellum_calibration.sh  (exit 127, 0s)
FAIL  cerebellum-memory  tests/test_cerebellum_prediction.sh  (exit 127, 1s)
FAIL  claustrum-memory  tests/test_claustrum_binding.sh  (exit 1, 1s)
FAIL  executive-function  tests/run_phase2_harness.sh  (exit 1, 8s)
FAIL  executive-function  tests/run_phase5_harness.sh  (exit 1, 2s)
FAIL  executive-function  tests/run_phase6_harness.sh  (exit 1, 7s)
FAIL  executive-function  tests/run_phase10_harness.sh  (exit 1, 15s)
FAIL  glymphatic-memory  tests/test_glymphatic_clearance.sh  (exit 1, 2s)
FAIL  heartbeat-memory  tests/test_heartbeat_get_state.sh  (exit 127, 0s)
FAIL  hippocampus-memory  tests/run_phase7_harness.sh  (exit 1, 2s)
FAIL  hippocampus-memory  tests/test_hippocampus_replay.sh  (exit 1, 1s)
FAIL  hypothalamus-memory  tests/test_hypothalamus_regulation.sh  (exit 1, 1s)
FAIL  prefrontal-cortex-memory  tests/pfc_decide_harness.sh  (exit 1, 5s)
FAIL  prefrontal-cortex-memory  tests/test_pfc_get_state.sh  (exit 127, 1s)
FAIL  self-mod-runner  tests/run_phase3_harness.sh  (exit 1, 17s)
FAIL  self-mod-runner  tests/run_phase4_harness.sh  (exit 1, 17s)
FAIL  self-mod-runner  tests/run_phase8_harness.sh  (exit 1, 12s)
FAIL  self-mod-runner  tests/run_phase9_harness.sh  (exit 1, 24s)
FAIL  social-memory  tests/test_social_spe.sh  (exit 127, 0s)
FAIL  thalamus-memory  tests/test_thalamus_gate.sh  (exit 1, 5s)
FAIL  thalamus-memory  tests/test_thalamus_relay.sh  (exit 127, 0s)
FAIL  thalamus-memory  tests/test_neuromod_state.sh  (exit 127, 1s)
FAIL  thalamus-memory  tests/test_workspace_broadcast.sh  (exit 127, 0s)
FAIL  thalamus-memory  tests/test_gate_neuromod.sh  (exit 127, 1s)
```

## Real staged-lot recount

`python skills/womb-memory/scripts/womb_lots.py --store <feedstock-staging>/womb-lots recount <lot-hash>` ran separately for all four lot hashes below. The recount verified rows against the manifest hashes. It did not write an admission or change a tier.

| Lot SHA-256 | Observed rows | Result |
| --- | ---: | --- |
| `23f50c541db4017193fb9455520d9f3a416cc19f44bc603a6aaf81c89d71beb0` | 39,786 / 39,786 | `MATCH`, staged passages |
| `631a7fcab28aebdafdc046054c6f44ca214e5268d7336381e1e53282713d96a7` | 2,202 / 2,202 | `MATCH`, staged proposals |
| `9497192f3432e01cfd04cff9f5e1315e71ad5d88586bdd15facd66b32f19e931` | 1,540 / 1,770 | `SHORTFALL`, 230 unmatched remain outside candidate intake |
| `c519147e05c7d9c167f07c59ad8dd243c4486bb9eab278e314639a2bc85dd854` | 39,786 / 39,786 | `MATCH`, staged pending review |

D1 still requires a contract and the independent counselor report, followed by a separate gate replay. The approved live workspace acquired `memory/womb-sealed-fingerprints.jsonl` at `2026-12-05T07:12:37Z`. On Atlas, `stat -c '%y %s %n' memory/womb-sealed-fingerprints.jsonl` reported 99,538,066 bytes and `sha256sum memory/womb-sealed-fingerprints.jsonl` returned `58d55b755fead0e259c84e684ec6aa6cbea274d499329f8023fd71691e44bed4`. The check read only metadata and the digest. The counselor's screen and gate replay still require their independent owners.

## Independent paper and signatures

The pre-deployment ledger had 292 nonempty records and refused `ledger_chain_missing:/home/hatch/.atlas-brain/workspace/memory/womb-ledger.jsonl`. The first v2 sweep grew the ledger to 52,241 bytes. `stat` on the two state files showed mode `0640` for Womb state and `0600` for the replaced ledger. `getfacl` showed `user:atlas:r-x #effective:---` and `mask::---` for the ledger, while the state still showed effective read. The writer had published the mode inherited from its private temporary file. The approved endpoint therefore returned `Permission denied` for the new ledger. [Linux ACL mask semantics](https://man7.org/linux/man-pages/man5/acl.5.html)

The local ledger writer now preserves ownership, mode, and the exact existing POSIX access ACL when replacing an existing ledger. It clears a temporary file's inherited access ACL when the source lacks one. It applies access metadata before `os.replace`. New ledgers still begin private. The anonymous Linux fixture via `ssh atlas 'python3 -B -'` exercised the patched helper using `memfd_create`. The authorized real-file test then ran both writers in a disposable `/tmp` directory on Atlas using `setfacl`. With the source ACL explicitly masked to read-only, the baseline changed from `0640` to `0600` and lost the effective ACL. The patch kept `0640` and the original ACL. Both writers produced valid two-record chains. The patched writer removed the inherited-only ACL in a separate case. The scratch directory was removed and the deployed ledger was untouched. The Windows suite retained 236 passes and two expected archived failures, with one new Linux-only skip. Focused wiring, blocks, and twins returned 90 passes and the shell birth tests returned 52/52 again. [Python Linux extended-attribute API](https://docs.python.org/3.12/library/os.html#linux-extended-attributes)

- E1 requires the owner to restore the existing read-only ACL and deploy the patch. After read access returns, check the chain with `womb_ledger.py --ledger <live-ledger> --off-machine <Dither-controlled-copy> --versioned-remote <private-versioned-copy>`. The two replica paths are still unconfigured. The deliberately diverged file belongs in the isolated reconciliation check after the three live heads agree.
- E2 requires the separate auditor to run `womb_audit.py --memory <live-memory> --locations <approved-locations.json> --findings-owner <independent-auditor>`. The existing [empty-factory record](empty-factory-audit-fixture.json) is fixture evidence. The live ledger chain refused before that phase could be audited.
- E3 requires `womb_mode.py --memory <live-memory> --act <gate-act.json>` under the gate owner. The act binds the v2 registry, invalidated ladder gate, failure evidence, act ID, time, and gate signature. Returning to DirectML requires a fresh matching gate pass for the current fingerprint. The gate owner has to supply the act.
