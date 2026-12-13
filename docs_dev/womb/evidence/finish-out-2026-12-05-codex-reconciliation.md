# Finish-out checkpoint — December 5 continuation

Recorded 2026-12-05 07:19 Pacific. This checkpoint supersedes earlier local-gate claims in [finish-out progress](../finish-out-progress.md) and records only evidence reproduced in this continuation. Source baseline: GitHub `main` at `92e4257250bd6beeb0705386b20bc3bea9c7a454`.
The branch advanced during verification to Dither-ordered backup commit `b416c0b62a72ef348ad81a3ff2c2bd40e18de7b9`; that commit is preserved in the reconciliation before these commits are published.

## Closed in this continuation

- Reproduced and fixed the seven Windows skill-test failures. Six came from POSIX `/tmp` paths crossing into native Windows Python. The remaining discrepancy-route failure came from `decide.sh` passing its MSYS temporary directory into native Python. Tests now hand off native paths; the decision scorer converts its temp path; the birth-gate test runner invokes its Bash transport through the discovered absolute Git Bash executable on Windows.
- Removed or corrected ShellCheck findings across the core shell surface. `--defer-gate`, `--yolo`, and ACC `--no-spawn` remain accepted compatibility switches and are explicitly ignored, as their established behavior specifies. Atlas proposal generation now records a nonzero ask status in stderr while retaining the raw response for diagnosis.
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

A fresh read-only SSH probe at this checkpoint reached `atlas` as uid 1000. Reads of `/home/hatch/.atlas-brain/workspace/WOMB_STATE.md` and `memory/womb-ledger.jsonl` both returned denied; `command -v openclaw` found no live shim. No root path or write path was available, so the deployed ACL, shim, replica, and daemon were not altered.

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

After publication, a new read-only `ssh atlas` probe succeeded as `uid=1000(atlas)`, but `stat` reported permission denied at `/home/hatch/.atlas-brain`; state and ledger are unreadable, and `command -v openclaw` returned no executable. `/home/hatch` is `drwxrws--- root:nogroup`, and atlas has no supplementary group shown by `id`. This confirms the live ACL repair described in earlier correspondence is not effective for this current session. No permissions or host state were changed. Re-run the root-owned ACL repair or provide a daemon-owner deployment route before C1/C8 and dependent live drills can proceed.

GitHub Actions lookup for the published documentation tip `d1c2d51cd75a24082000e4a2229ee76d7e2ca6d2` returned no push-triggered workflow runs. Local gate evidence remains the only run result available in this session.

## Live integration continuation — 2026-12-05 08:10 Pacific

The reported main update is present: tip `d21dbf146efaaa3b785f562230826cc6630a3861` adds `bin/openclaw`. Its SHA-256 (`3d048ee183c050768045e77ee46cb9fca4b1306d8fee944da17ac997f072fb8b`) matches the deployed `/home/hatch/.local/bin/openclaw`. The shim resolves through `/usr/local/bin/openclaw`, and `openclaw health` reported a live keeper, queue depth 0, dead letters 0, and merge latency 12.358 seconds (p90 18.924 seconds) at 16:09:53Z. The daemon process is active. The local build copy now includes the shim; main and local inventories match at 1,067 files with zero content differences.

SSH as `atlas` now reads `WOMB_STATE.md`, `womb-state.json`, and the hash-chained ledger. Independent recomputation passed: bar registry v2 hash `12d2cb86…8f5127`; conservation `0 born + 0 reabsorbed + 0 regestating + 0 archived + 0 quarantined + 1 still gestating = 1 admitted`; ledger chain 334 records, head `911f9abc6ef04e1c55c702121809c8ce3a32d13b6f57812f4f5f3106098c4fe3`; state member and obligation inventories match the ledger. The latest live sweep completed at 15:29:04Z with 40 barrier baits, zero leaks, and conservation `OK`. Heartbeat at 16:07:03Z reported all 20 organs present. A live audit's placenta and counselor negative controls passed.

Both admitted D3 lots recount `MATCH`: `9ce2cba…ef378f5` (39,391 rows) and `4f2e36a…3a563a` (2,193 rows), total 41,584. Four of ten lot directories are readable; six historical lot directories remain unreadable because their access ACL masks are `---`, despite inherited default ACLs. Affected directory IDs: `222cc0ded5cb5c48611853d1b2f1f2f70539d6bbd4842f84bb2a65045fe561f8`, `60107032e04528abc1d7f831add24c556718cb0535c9e51f8efcb7a9f2d90a45`, `6bb158cc623394c1d42ce7654fa1e7cddb95df85711f32f32cccbcaca775c0a1`, `74296666a59b508286574e9733a64c9f4d9a03039dc661c95c830ce9f510aa7f`, `832d1b348ef360b84b7cec8671873007d41ce9e7fc046cb3a1f449a007d5d248`, and `fd3fcf668aa3023398ab4bcc57d8992b9ba0e11cb7e3f65adbdd6b5aec95ee77`. `atlas` is read-only and cannot repair these masks.

`brain-daemon.sh --check` passes all 30 jobs when run with `WORKSPACE=/home/hatch/.atlas-brain/workspace`; OpenClaw resolves. Without that override, SSH login `HOME=/home/atlas` makes the check inspect the wrong workspace and report 30 missing targets. The deployed daemon itself runs from the `/home/hatch` workspace.

Items that advanced: C1 readers and C2 external conservation passed; C3 has a fresh live sweep receipt; C4 has a fresh latency measurement. C4 member restore, C5 on-duty parity, and C6 lineage producer metrics still lack a born/lineage member (state has one T1 gestation and zero births). C7 has no deployed Loin skill or live counterpart. E1 remains open: `memory/womb-paper-locations.json` is absent, so there are no configured off-machine or versioned-remote ledger copies to compare. The live audit confirmed both replica paths missing. Six historical lot ACLs also need owner repair. No live-workspace writes or new live rounds were made by this read-only verification; its negative-control fixture used disposable temporary storage.

## Lot-directory ACL root cause and regression fix

The six unreadable historical lots are a separate failure from the repaired `/home/hatch` traversal. `womb_lots.write_lot()` created each staging directory with `tempfile.mkdtemp()` mode `0700`; the parent default ACL copied Atlas's `r-x` entry, but the temporary mode set the access mask to `---`. The directory ACLs on the live six lots confirm this mechanism.

Initial fix `7fea07f` was refined in `1a0fc312bb5754ba53c117496569c42557ab9906`: the writer now reads the staged directory's inherited default ACL and restores that exact effective mode. If no default ACL exists, the staged directory remains private at `0700`. This preserves named-reader access without widening group or other access. The Windows focused suite passed 2 tests and skipped 2 POSIX-only cases. On Atlas, a disposable Linux fixture passed both checks: the named reader remained `r-x` while `group::---`, and a directory without a default ACL stayed `0700`. Atlas's system Python has no pytest, so the equivalent assertions ran directly without installing packages. No live Womb data changed.

This code fix does not alter existing lots. The six current directories still need the root-owned owner repair; only atlas can read four of ten current lot directories. The repository fix must also be deployed to the live Womb workspace before future lots inherit the corrected mode.

GitHub Actions returned no push run for `1a0fc31`. The earlier local Windows CI results and the focused ACL proofs are the available verification.

## Post-deployment live round — 2026-12-05 09:30 Pacific

GitHub `main` is at `4a93d6bd26b173f0c3faac5e8746e648692a1b9c`. The live `womb_lots.py` SHA-256 is `ca84aaafd92f4e26571e9cc955ae9b1cdd9311e8f722bb1f98bc6ec92d51fad4`, matching the main build. `brain-daemon.sh --check` passes all 30 job rows with `WORKSPACE=/home/hatch/.atlas-brain/workspace`; OpenClaw resolves, and the daemon runs from that workspace.

The first scheduled sweep after the 17:03:15Z daemon restart completed at 17:29:20Z (`round_20261205T172917Z`). It recorded 40 barrier probes, zero leaks, and conservation `OK`. Independent current checks pass bar registry v2 hash `12d2cb86…8f5127`, conservation, ledger/member inventory agreement, and obligation agreement. The hash-chained ledger has 345 records and head `28c890ceaceb6f95100cc0aaee9284f4627494d124038097be1d50bbbee70c89`. The live audit's placenta and counselor negative controls pass.

A new lot created after deployment, `f65f7c0f7214b55238145e0fb50a9e54bcb3cfd548acd29dcbd45d083f36e913`, was born at 17:29:19Z with mode 0750, effective `user:atlas:r-x`, and mask `r-x`. Atlas recounted its 555 rows against 555 expected. The deployed writer also passed disposable ACL and private-mode checks.

Eleven of twelve current lots now recount `MATCH` as atlas. The only remaining unreadable lot is `2f834f980e12bb592746122daaceac01a315db7b5e19fd7aa153a38f720bcdab`; it was created at 16:29:07Z, before the daemon restart, with mode 0700 and effective ACL mask `---`. It is a pre-deployment artifact, not a failed post-deployment lot. The owner still needs to grant atlas read/traverse on that one existing directory.

The live Womb paper check still reports `womb_paper_locations_unconfigured`; `memory/womb-paper-locations.json` is absent. C1/C2 pass and C3 now has a post-restart live receipt. C4 has current merge-latency measurements (12.526 seconds, p90 18.815 seconds at 17:29:45Z), but the last environment record still says `merge_latency_bar_unavailable` and denies dispatch. A member restore, two-evaluation parity, and H3–H13 lineage evidence remain unavailable with one T1 gestation and zero births. No live Loin endpoint exists for C7. A5, D3 adjudication, and GPU/freeze gates remain open.

The Codex GitHub Actions lookup returned no run for commit `4a93d6b`; focused Windows and live POSIX ACL proofs remain the available code verification. The local build tree is synchronized with main: 1,067 files, zero differences.

## Paper reconciliation and fresh audit — 2026-12-05 09:39 Pacific

Selected `kingcinder/womb-ledger` as the versioned remote; it is private. Snapshot commit `ab357a15806c3caa20c987ffb08ddfb51ba409bb` stores only `paper/womb-ledger.jsonl` and `paper/bar-registry.json`. A separate off-machine snapshot now lives under `%LOCALAPPDATA%/BiometronicHarness/paper-replicas/off-machine/`. Snapshot ledger SHA-256 is `3adfe6a79209d25f5430a7034efda2b5da42327dc97ea4f7c496742b2667e8d6`; registry SHA-256 is `2881c11af476f725a4036a2084d154929a040a76c260ad04110c7db70bc7a4de`.

The copies were staged in Atlas's writable home at `/home/atlas/.local/share/womb-paper/{off-machine,versioned-remote}/` from those two sources. `womb_ledger.reconcile()` ran against live ledger plus both mirrors on Windows and again on Atlas: all three heads match at `28c890ceaceb6f95100cc0aaee9284f4627494d124038097be1d50bbbee70c89`; all three registry identities match v2 hash `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. A fresh `womb_audit.py` process on Atlas returned `ok: true`, matching state/ledger member and obligation inventories, balanced conservation, 40 barrier probes / 0 leaks, and counselor negative control `source_quarantined`. Tampering with a disposable versioned copy by appending an unchained `{}` was refused with exit 1 and `ledger_unchained_tail`.

This proves a reconciled snapshot and independent audit. The live sweep still reports `womb_paper_locations_unconfigured`: `/home/hatch/.atlas-brain/workspace/memory/womb-paper-locations.json` remains absent. A prepared location file is at `/home/atlas/.local/share/womb-paper/prepared-womb-paper-locations.json`, pointing to the staged mirrors. The approved workspace mount is read-only to `atlas`, so Codex could not install it at the consumed path. Snapshot sync must also recur as the live ledger advances; the staged files are a point-in-time copy, not an automatic replication service. The owner must place the prepared config and establish/authorize its refresh path before later daemon rounds can reconcile paper automatically.

A5 input audit of the supplied `a5-production` directory found 20 organ inventory rows but no score, held-out suite version, or evidence hash on any row; no `.pt`, `.pth`, `.ckpt`, `.safetensors`, or `.bin` evaluated checkpoint exists in that directory. The certificate remains a draft. The 20 GB RAM budget cannot replace those absent inputs, so no qualification score was synthesized.

## Owner-designated E1 paths and GPU preflight — 2026-12-05 09:48 Pacific

The owner supplied the approved locations: off-machine `/home/ubuntu/womb-ledger/` on Oracle VPS `141.148.152.198`, and private versioned remote `kingcinder/womb-ledger`. Both replica directories must contain `womb-ledger.jsonl` and `bar-registry.json`. The owner reported the VPS directory empty and the private repository README-only before this continuation.

The private repo is now populated on `main` at `ab357a15806c3caa20c987ffb08ddfb51ba409bb`; it contains the 345-record ledger and v2 registry snapshot. A local checkout now exists on Atlas at `/home/atlas/.local/share/womb-ledger`, with the GitHub private URL as `origin`; the replica directory is `/home/atlas/.local/share/womb-ledger/paper`. The prepared config in `/home/atlas/.local/share/womb-paper/prepared-womb-paper-locations.json` points `versioned_remote` there and `off_machine` to the owner-approved VPS path.

The 09:39 reconciliation above was a staging-mirror rehearsal. The `off-machine` input in that pass was a codypc backup mirrored into Atlas home; it did not verify `/home/ubuntu/womb-ledger` on the VPS. Current SSH identity `hub` gets `Permission denied` traversing that path; noninteractive sudo requires a password; direct `ubuntu@141.148.152.198` access is not authorized by the available key. Atlas has no `/home/ubuntu` mount. So the approved VPS copy remains unpopulated and inaccessible. The live workspace still lacks `memory/womb-paper-locations.json`, and its ACL is intentionally read-only to this account. E1 is not closed; the owner must populate/expose the VPS path and install the prepared config before an automatic live round can reconcile it.

The PC now reports hostname `DESKTOP-D5EBT8P` with the same Ryzen 7 3700X, Quadro K600, RX 5700 XT, driver `32.0.21045.29003`, and paired DirectML stack as the prior fingerprint. The old guard rejected it only on hostname. Commit `f40845e` updates the exact expected hostname and adds regression checks; the focused test passes 2/2, and `directml_stack()` now returns fingerprint `ccb4a07ed5cf57485202e3df6c87bf940fce3e18d8342f1ac7e51f20431d6419` for device 1. The official `womb_factor_trace.py --directml` still exits 2 with `founding_full_alphabet_verification_required` before device selection/operator dispatch. Thus B1 remains gated by A5/A6; no diagnostic bypass or DirectML operator run was made. The supplied A5 folder still has no evaluated checkpoint and no measured scores for its 20 inventory rows.

## Replica layout correction and access state — 2026-12-05 09:51 Pacific

The user clarified the consumer format: `off_machine` and `versioned_remote` each name a directory; the reconciler appends `womb-ledger.jsonl` and `bar-registry.json` at that directory's root. There is no separate registry path. The approved off-machine location is `/home/ubuntu/womb-ledger` on the Oracle VPS. The versioned-remote value must name a local checkout directory.

To match that contract, the private `kingcinder/womb-ledger` `main` was corrected in commit `62b064248392dd80346802c8aff91b9611b1309f`; ledger and registry now sit at repository root. An Atlas checkout had been created at `/home/atlas/.local/share/womb-ledger`, but it is still at older commit `ab357a1` with the files under `paper/`. Refresh via a new Git bundle was attempted after the repo-layout fix. It failed because the VPS jump listener on `127.0.0.1:2223` refused the SSH/SCP connection. At 17:50:49Z, the VPS listener check showed 2222 listening and no 2223 listener. Atlas cannot be reached to update the checkout or prepared config at this time. The prepared config in Atlas home still points to the old `/paper` directory and must be updated to `/home/atlas/.local/share/womb-ledger` after refresh.

The approved VPS copy remains empty per the owner's readback. The current hub SSH identity cannot traverse `/home/ubuntu/womb-ledger`; noninteractive sudo prompts for a password, and the available key is not authorized as `ubuntu`. Atlas has no `/home/ubuntu` mount. Codex cannot populate or reconcile the approved off-machine path from this session. The earlier three-location result used a staging mirror and is not E1 closure. Do not install the prepared config in the protected live workspace until the VPS copy and an Atlas-readable path are available.

The fresh independent audit and 2/2 DirectML identity guard tests remain valid at their recorded timestamps. No device-1 operator ran: after the host guard update, the official runner still refused with `founding_full_alphabet_verification_required` before dispatch because A5/A6 remain unqualified.

## Atlas replacement invalidated current live access — 2026-12-05 09:54 Pacific

At 17:53:45Z the VPS hub listener was back on both 2222 and 2223 and `ssh atlas` connected. The Atlas VM home had been replaced at about 17:52Z: `/home/atlas/.local` and the staged checkout/config were gone. The next read-only checks as `atlas` failed with `Permission denied` for `brain-daemon.sh`, deployed `womb_lots.py`, deployed `womb_stability.py`, `womb-state.json`, and the one old lot directory. Do not treat the 17:39Z audit or previous lot counts as current post-replacement evidence.

The private repository remains populated on GitHub at `kingcinder/womb-ledger` main `62b064248392dd80346802c8aff91b9611b1309f`, with `womb-ledger.jsonl` and `bar-registry.json` at the repository root. The updated Git bundle could not be transferred while 2223 was refused; after the route returned, Atlas could no longer traverse/read the workspace; the exact lost permission component is not independently established. Before replacement, the live Womb paper config was absent. The current login cannot restore it or read the current state. The owner must restore `/home/hatch` traversal and workspace read ACLs, recreate a persistent local checkout at a readable path, expose/populate the approved VPS copy, then install exactly the two-key config. The current source state and daemon health require a fresh read after ACL repair.

## Private checkout rebuilt; live workspace still unavailable — 2026-12-05 09:55 Pacific

After the hub recovered, a new bundle from private repo main `62b064248392dd80346802c8aff91b9611b1309f` was copied to Atlas. The checkout now exists at `/home/atlas/.local/share/womb-ledger`; its root contains `womb-ledger.jsonl` and `bar-registry.json`, with the expected snapshot hashes. The staged two-key file at `/home/atlas/.local/share/womb-paper/prepared-womb-paper-locations.json` now points `versioned_remote` to that checkout root and `off_machine` to the user-approved `/home/ubuntu/womb-ledger`.

This checkout is in Atlas's home, which was wiped during the 17:52Z replacement. It is rebuilt but not durable. The approved off-machine directory is not visible from Atlas (`/home/ubuntu` absent) and the hub login cannot read/write it on the VPS. The live workspace remains unreadable as `atlas`; the 17:54:25Z `brain-daemon.sh --check`, code hashes, state read, and lot stat all failed with `Permission denied`. Its current daemon/state condition is unknown. The prepared config remains outside the protected workspace and must not be reported as installed.

A codypc file named `trainer-out/checkpoint-2/model.safetensors` was found during the 20 GB host preflight. Its metadata is a two-layer BERT classifier, hidden size 64, vocabulary 128, with a two-step training state; it is not the evaluated 12.7M F0 checkpoint. The supplied `a5-production` folder still contains no model checkpoint, and all 20 entries in `lineage-measurements.json` are package inventories without scores, suite versions, or evidence hashes. Current PC headroom is about 22.3 GB, but the official qualification remains gated on the missing A5 evidence and therefore did not dispatch GPU operators.

## ACL repair restored live reads — 2026-12-05 10:01 Pacific

After the owner's ACL repair, Atlas could again read live state and code. At 17:59:28Z all 12 lot directories were readable, including the pre-deployment `2f834f...` lot; its mode was 0750 and the named-reader ACL mask effective `r-x`. The previous 11/12 exception is closed.

A fresh `womb_audit.py` process at 17:59:28Z returned `ok: true` using the Atlas-home staging mirror and the versioned checkout at `/home/atlas/.local/share/womb-ledger`. It matched live/state/ledger member and obligation inventories, conservation (one T1 gestation, zero births), ledger head `28c890ce…70c89`, and registry v2 hash `12d2cb86…8f5127`; the 40-probe barrier and counselor negative control passed. This is a staging-source audit, not proof of the approved VPS replica.

The daemon's default-login `--check` still reports `openclaw: NOT FOUND`: `/usr/local/bin/openclaw` was lost in replacement, and the SSH login PATH omits `/home/hatch/.local/bin`. The shim remains intact at `/home/hatch/.local/bin/openclaw`, SHA-256 `3d048ee183c050768045e77ee46cb9fca4b1306d8fee944da17ac997f072fb8b`. With `PATH=/home/hatch/.local/bin:$PATH`, all 30 daemon checks pass. `openclaw health` with the explicit workspace at 18:00:21Z reported queue depth 0, dead letters 0, keeper alive, last merge latency 15.064s, p90 18.815s. Recreating the `/usr/local/bin` symlink requires root, unavailable to this login.

As of 18:01:34Z, Atlas still has no `/home/ubuntu` path, the hub SSH user still receives `Permission denied` on the owner-approved VPS directory, and `memory/womb-paper-locations.json` remains absent. The private repo and VM checkout contain current versioned snapshots, but the owner-designated off-machine source is not visible to the reconciler. E1 remains open pending access to the actual VPS copy and installation of the two-key config. The checkout is under volatile `/home/atlas`; a persistent location or restore hook is also needed.

## Current route contradicts latest ACL confirmation — 2026-12-05 10:23 Pacific

The user reported that ACLs, VPS files, and `memory/womb-paper-locations.json` were restored. A fresh SSH read at 18:22:56Z used host `htch-runtime`, identity `uid=1000(atlas) gid=1000(atlas)`, `HOME=/home/atlas`. It could list `/home/hatch`, but `getfacl -cp /home/hatch` showed only owner/group/other entries and no named `user:atlas` grant. `/home/hatch/.atlas-brain`, the workspace, scripts, and `memory/womb-paper-locations.json` all returned `Permission denied`; `/home/atlas/.atlas-brain/workspace` does not exist on this host. Therefore the advertised config and VPS paths could not be read or reconciled from this route, and the claimed current E1 pass is not independently verified here. This may be a host/route mismatch or a grant applied elsewhere. A second read at 18:23:47Z as VPS user `hub` also received `Permission denied` for `/home/ubuntu/womb-ledger`, including both expected files. The current live route cannot validate either user-reported repair. No live file writes were attempted.

## Fresh live reconciliation — 2026-12-05 18:29Z

A fresh read-only connection as `uid=1000(atlas)` reached `htch-runtime`. The live configured two-directory reconciliation passed at 18:29:03Z: local, `off_machine`, and `versioned_remote` ledger heads all equal `3aedac67335772024100a3bac8e62fb501dcef96023c36c3d4fcdd8ffa45d9e8` (349 records), and all registry identities equal v2 `12d2cb862a20fc4d01bbef43b2a7483d510e470a1bc28762e588edb5cf8a5127`. The full `womb_audit.py` returned `ok: true`: state and ledger member/obligation inventories agree; conservation is 0 born, 0 reabsorbed, 0 regestating, 0 archived, 0 quarantined, 1 still gestating; the 40-bait placenta control leaked zero; counselor negative control refused the quarantined source.

The configured directories are `/home/hatch/.atlas-brain/workspace/memory/womb-replicas/off-machine` and `.../versioned-remote`, both on the Atlas host. Their ledger bytes match the local file (SHA-256 `76c681a9fc5a49506a92ed82be22b99f3268bd343f78c56f74a3dfb1c7e7772a`); registry files match the canonical hash above. The private GitHub `kingcinder/womb-ledger` main snapshot also contains the current 349-record ledger and root-level registry. This proves current content agreement, but the configured `off_machine` location is an Atlas-local mirror, not the approved Oracle VPS directory. The reported `vps.py` read path was not discoverable in Atlas PATH, the workspace, or the checked local harness/download directories, so the VPS copy itself was not independently read in this pass. E1 content reconciliation passes; off-machine location proof remains open until that reader/route is available.

`brain-daemon.sh --check` initially produced 30 false failures when invoked with SSH login defaults (`HOME=/home/atlas`, empty PATH). Re-run with `WORKSPACE=/home/hatch/.atlas-brain/workspace`, `SKILLS_DIR=/home/hatch/.atlas-brain/workspace/skills`, and `PATH=/usr/bin:/bin:/home/hatch/.local/bin` passed all 30 rows and found OpenClaw. This is a caller environment requirement; no live host files were changed.

The latest supplied status remains: A5/A6, evaluated checkpoint and measured organ suite, GPU qualification/freeze, D3 independent adjudication, lineage-dependent C4-C7/D4-D5, E3 signed mode act, and E5 birth decision remain blocked by their recorded input/gate requirements. This read-only pass did not fabricate evidence or change live Womb state.


## Windows failure closeout reverified — 2026-12-05 20:45Z

The current Windows run started from the repository root with the CI fixture Python 3.12 environment and MSYS2 utilities. It exposed one genuine harness defect: test_womb_birth_gates.sh selected a Bash python3 shim and passed it to subprocess.run() as a native executable, which failed with WinError 193. The test now prioritizes WOMB_TEST_PYTHON, allowing the fixture runner to use the native venv executable. Focused birth-gate regression passed 54/54.

The full scripts/ci-gate.sh then passed all five steps. Manifest validation passed, daemon job table passed, unit tests passed 58/58, declared tests passed 49/49, and ShellCheck passed. Live Atlas brain-daemon.sh --check had already passed 30/30 with explicit workspace and system PATH. Fix is on main at fa794ca6fa2994c8b80b1c757b4a460f4a018cf2. The earlier 26-failure replay included invalid caller context: wrong working directory, missing MSYS2 utilities, and Python encoding/interpreter setup.
