# Finish-out checkpoint — December 5 continuation

Recorded 2026-12-05 07:19 Pacific. This checkpoint supersedes earlier local-gate claims in [finish-out progress](../finish-out-progress.md) and records only evidence reproduced in this continuation. Source baseline: GitHub `main` at `92e4257250bd6beeb0705386b20bc3bea9c7a454`.
The branch advanced during verification to Dither-ordered backup commit `b416c0b62a72ef348ad81a3ff2c2bd40e18de7b9`; that commit is preserved in the reconciliation before these commits are published.

## Closed in this continuation

- Reproduced and fixed the seven Windows skill-test failures. Six came from POSIX `/tmp` paths crossing into native Windows Python. The remaining discrepancy-route failure came from `decide.sh` passing its MSYS temporary directory into native Python. Tests now hand off native paths; the decision scorer converts its temp path; the birth-gate test runner invokes its Bash transport through the discovered absolute Git Bash executable on Windows.
- Removed or corrected ShellCheck findings across the core shell surface. `--defer-gate`, `--yolo`, and ACC `--no-spawn` remain accepted compatibility switches and are explicitly ignored, as their established behavior specifies. Juno proposal generation now records a nonzero ask status in stderr while retaining the raw response for diagnosis.
- The PFC uncertainty route now measures nonzero damping in the Windows harness; regression assertion compares the baseline score with the damped score.

## Local verification

| Check | Result |
| --- | --- |
| `scripts/ci-gate.sh` | all five steps green |
| Manifest validation | passed |
| Daemon job-table check | passed; live OpenClaw shim is warned as absent when host check is skipped |
| Skill unit suite | 58 passed, 0 failed |
| Manifest-declared sweep | 49 passed, 0 failed |
| ShellCheck 0.11.0, core shell surface | clean, 0 files with findings |
| Phase 1 harness | 27 passed, 0 failed |
| Phase 2 harness | 19 passed, 0 failed |
| Phase 3 harness | 21 passed, 0 failed |
| Womb birth-gate fixture | 54 passed, 0 failed |
| Learning-signal route fixture | 12 passed, 0 failed |

The CI log is in the task temp directory as `biometronic-ci-gate-shellcheck-green-2026-12-05.log`; shell output itself was not committed. No GPU training or live birth was attempted.

## A5 and downstream gates — still open

The staging tree contains a production tokenizer trained against 41,584 admitted texts: SHA-256 `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3`. Its pin says “founding alphabet certificate pending.” The only checkpoint file in the A5 preflight directory is named `f0-untrained-prequalification.pt`. No evaluated F0 checkpoint was found in the staged A5 directories. The supplied lineage measurement manifest has 20 named organs but each held-out row is `not_measured`, with score, suite version, and evidence hash null. The added `a5_batch.py` validates public flow transport and structure only; it does not compute held-out organ scores and cannot issue A5 certification.

Therefore A5 remains blocked pending an evaluated checkpoint, twenty versioned held-out organ measurements, independent review, and the required gate signature. A6 and all freeze, GPU requalification, and later foundation rungs that depend on A5 remain blocked. No scores or checkpoint evidence were synthesized.

## Live state and items still open

A fresh read-only SSH probe at this checkpoint reached `juno` as uid 1000. Reads of `/home/hatch/.juno-brain/workspace/WOMB_STATE.md` and `memory/womb-ledger.jsonl` both returned denied; `command -v openclaw` found no live shim. No root path or write path was available, so the deployed ACL, shim, replica, and daemon were not altered.

| Item | Current record |
| --- | --- |
| C1 live readers | Earlier readers passed against the v2 registry, but the current SSH read path is denied; refresh evidence remains unavailable. |
| C2–C7 live drills | Still open. The last supplied readback had one gestating member and zero lineages; quarantine exit, preservation, checkpoint/episode restore, duty sequence, H1–H13 receipts, negative controls, and reciprocal dispatch need real live inputs and receipts. |
| C8 OpenClaw | Local Windows CI is green. Live OpenClaw shim is absent; deployment needs the host's root or daemon-owner path. |
| D1/D2 | Prior supplied counsel/gate/admission and public-source recount remain in the evidence packet. Current denial prevents an independent fresh live read. |
| D3 resolved tier | Regenerated lots remain `unreviewed_candidate`; the original 1,185 resolved rows remain unrecoverable. Independent adjudication of a new resolved tier is still required. |
| D4/D5 | Open; no eligible G1 lineage or live recall member/certificate/descendant is readable. |
| E1 replica reconciliation | Open. Last supplied readback says paper locations are unconfigured and the VPS replica is denied. Current state and ledger are also denied to this reader. The private ledger repository was previously observed with only its README, not the live chain. |
| E2/E3/E5 | Open behind E1 and upstream gates; no independent audit, signed mode act, or birth decision is due until prerequisites pass. |
| F-series and GPU | Open behind A5 and hardware gates. No local run can substitute for the required qualified-device receipts. |

The code and regression fixes in this checkpoint were pushed directly to `main` as `c6fe253`, `eb6ad26`, and `e17f735`. Live-only items above remain unchanged because this session lacks the host write authority, a current read path, evaluated checkpoint, measured suites, independent signatures, or active lineage required to close them.

## Publication and independent tokenizer replay

The Windows and Womb fixes in this checkpoint were pushed directly to GitHub `main` in three commits: `c6fe253`, `eb6ad26`, and `e17f735`. The resulting main tip was `e17f735ec9410bdd739a77aa92ff628eb0dd07dd`. The user's local build tree was synchronized from that tip and compared by normalized file inventory: 199 files, zero remote-only, zero local-only, zero modified (generated Python cache files excluded).

A fresh production-tokenizer verification was then run in a disposable temp copy with the exact D3 trainer source and `tokenizers==0.20.3`. It accepted all 41,584 admitted texts, confirmed tokenizer SHA-256 `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3`, vocab size 32,768, `[PAD]` id 0, and matched the existing trainer audit. Modified artifact hash was refused; padded and unpadded loss matched; the CPU fixture produced finite loss `10.397208213806152` over six valid targets. Runtime audit SHA-256: `137c2cfbf2ed62237270dc11d794f7ef63248553cc8f1c405cbe4a98622c2eb0`. Scratch outputs were not copied into the staged supply. The verifier itself labels certification pending; this replay does not close A5 without an evaluated checkpoint, twenty held-out measurements, independent review, and gate signature.

No post-push GitHub Actions run was returned for the implementation tip. Local gates above are the verified CI evidence for this continuation.

## Latest live access check

After publication, a new read-only `ssh juno` probe succeeded as `uid=1000(juno)`, but `stat` reported permission denied at `/home/hatch/.juno-brain`; state and ledger are unreadable, and `command -v openclaw` returned no executable. `/home/hatch` is `drwxrws--- root:nogroup`, and juno has no supplementary group shown by `id`. This confirms the live ACL repair described in earlier correspondence is not effective for this current session. No permissions or host state were changed. Re-run the root-owned ACL repair or provide a daemon-owner deployment route before C1/C8 and dependent live drills can proceed.

GitHub Actions lookup for the published documentation tip `d1c2d51cd75a24082000e4a2229ee76d7e2ca6d2` returned no push-triggered workflow runs. Local gate evidence remains the only run result available in this session.
