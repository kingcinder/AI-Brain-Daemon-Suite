# Correction 3 publish-chain audit — 2026-12-08

Branch: `stream/2026-12-08-s8-eval-trap`
Repository: `kingcinder/AI-Brain-Daemon-Suite`

## Remote head and ancestry

Primary read: authenticated GitHub MCP `github_fetch_commit(commit_sha="stream/2026-12-08-s8-eval-trap")` returned `c5ef17b60019808c1abed43222e9ab0c4c442822`, message `docs: record final correction 3 readback`. Branch-ref `github_fetch_file` returned all four file paths and blob SHAs. Read-only HTTPS `git fetch` into `FETCH_HEAD` independently returned the same head; no local branch ref was changed. GitHub REST commit metadata and the fetched Git graph establish this parent chain:

| Commit | Message | Parent |
| --- | --- | --- |
| `c5ef17b60019808c1abed43222e9ab0c4c442822` | `docs: record final correction 3 readback` | `f5c01480217fafb931e3388e2e87c56e39eb8fb5` |
| `f5c01480217fafb931e3388e2e87c56e39eb8fb5` | `test(self-mod): publish fail-closed timestamp assertions` | `8d77a73bc438ed3088f75426d56033657c39e8c0` |
| `8d77a73bc438ed3088f75426d56033657c39e8c0` | `docs: record correction 3 verification publish` | `72ac9e7aa1061823700dc6f598e0310ec5aae559` |
| `72ac9e7aa1061823700dc6f598e0310ec5aae559` | `test(self-mod): verify fail-closed age variants` | `b61788b3fb7a86ba5c9db3c26ed6f7963fe558b3` |
| `b61788b3fb7a86ba5c9db3c26ed6f7963fe558b3` | `docs(womb): record correction 3 publish proof` | `befa9d8ad13c4bbd9825496869dc4c366e940586` |

All three S29-claimed commits are in current remote ancestry: `72ac9e7a`, `8d77a73b`, and `f5c01480`. S29's claimed final head `f5c01480` is an ancestor of true current head `c5ef17b6`, not the head itself. The branch-name head read and branch-ref file reads agreed on the current state.

## Per-file reconciliation

Pre-reconciliation local hashes use Git blob SHA-1 after replacing CRLF with LF. Remote SHAs are current branch-ref blob SHAs. S29 recorded SHAs are copied from its receipt.

| File | Normalized local | Current remote | S29 recorded | Status and S29 match |
| --- | --- | --- | --- | --- |
| `docs_dev/womb/evidence/t1-t21-acceptance-map.md` | `2fd1d2770c255980f2483f1f147d8ac47eb71f45` | `ee49eac445f00f653893074cdacfdb3b9ca99b30` | `ed0d70e21ed40760cdb0808960c5b5054b917a8c` | DIFFERS-SUBSTANCE by EOF blank line only; S29 blob does not match current remote. Remote has one additional empty final line. |
| `tests/run_phase3_harness.sh` | `7a79f3ad14867e9e1ccd63213392bc492d78bb8b` | `be42a7d1547582db1263f43ab3977216fc3a8503` | `be42a7d1547582db1263f43ab3977216fc3a8503` | DIFFERS-SUBSTANCE; S29 recorded blob matches remote SHA, but remote content is truncated and lacks the complete local assertions. |
| `docs_dev/womb/evidence/evaluate-proposal-step6b-variants-env-2026-12-08.md` | `3dbf5c9ad67e63c5966a0d3a8aee893c8d0a6b7b` | `47605c556487fb77f097c043e6c7f97b1da20745` | `c1fe4e6f488d8b4dbe7812e96709cbaf046aeb02` | DIFFERS-SUBSTANCE by EOF blank line only; S29 blob does not match current remote. |
| `docs_dev/womb/evidence/evaluate-proposal-step6b-variants-env-2026-12-08.out` | `2292b51bea6d0040d36b02f04b4043855fa38d1d` | `73226f2ea61a2ce3138196f66e4977f623706d22` | `952dc2b8bbd7a2d5cd5982ca15d2db738a1f018c` | DIFFERS-SUBSTANCE by EOF blank line only; S29 blob does not match current remote. |

The full harness blob was obtained from the fetched Git object, and its blob SHA recomputed as `be42a7d1547582db1263f43ab3977216fc3a8503`. The MCP large-file response visibly included the same truncation text. This was not treated as file content inferred from a short excerpt; the Git object hash matched the branch tree entry.

Exact normalized harness diff (`-` is local S29 content; `+` is remote content):

```diff
--- LOCAL S29
+++ REMOTE c5ef17b
@@ -1,3 +1,6 @@
+Warning: truncated output (original token count: 5575)
+Total output lines: 552
+
 #!/bin/bash
 # run_phase3_harness.sh — Phase 3 self-mod pipeline regression.
 # Covers: immutable reject, registry gate, rank, evaluate, deploy, rollback, monitor.
@@ -257,61 +260,7 @@
 json.dump(d,open(sys.argv[2],"w"))
 PY
   BAD_TIME_OUT=$(TMPDIR="$EVAL_TMP" WORKSPACE="$WORKSPACE" bash "$SM/evaluate-proposal.sh" --proposal "$BAD_TIME_PROP" --suite-root "$SUITE" --workspace "$WORKSPACE")
-  if echo "$BAD_TIME_OUT" | jq -e '.accepted==false and .stage=="age-gate" and .route=="manual-review"' >/dev/null; then
-    pass "step 6b $bad_time_case timestamp fails closed to manual review"
-  else
-    fail "step 6b $bad_time_case timestamp route: $BAD_TIME_OUT"
-  fi
-  rm -f "$BAD_TIME_PROP"
-done
-if ! find "$EVAL_TMP" -mindepth 1 -maxdepth 1 -name 'aibrain-*' -print -quit | grep -q .; then
-  pass "evaluate success removes baseline and sandbox temp dirs"
-else
-  fail "evaluate success removes baseline and sandbox temp dirs"
-fi
-
-EV_FAIL=$(EVAL_TRAP_FAIL=1 TMPDIR="$EVAL_TMP" WORKSPACE="$WORKSPACE" bash "$SM/evaluate-proposal.sh" \
-  --proposal "$LEGAL" --suite-root "$SUITE" --workspace "$WORKSPACE")
-if echo "$EV_FAIL" | jq -e '.accepted==false and .regression_exit!=0' >/dev/null; then
-  pass "evaluate rejects failing regression gate"
-else
-  fail "evaluate rejects failing regression gate ($EV_FAIL)"
-fi
-if ! find "$EVAL_TMP" -mindepth 1 -maxdepth 1 -name 'aibrain-*' -print -quit | grep -q .; then
-  pass "rejected evaluation removes baseline and sandbox temp dirs"
-else
-  fail "rejected evaluation removes baseline and sandbox temp dirs"
-fi
-
-# Fail the first suite copy after SB has been allocated. The EXIT trap must
-# remove the sandbox while preserving the failing command's exit status.
-FAIL_CP="$EVAL_TMP/fail-cp"
-mkdir -p "$FAIL_CP"
-cat > "$FAIL_CP/cp" << 'EOF'
-#!/bin/sh
-exit 97
-EOF
-chmod +x "$FAIL_CP/cp"
-if PATH="$FAIL_CP:$PATH" TMPDIR="$EVAL_TMP" WORKSPACE="$WORKSPACE" bash "$SM/evaluate-proposal.sh" \
-  --proposal "$LEGAL" --suite-root "$SUITE" --workspace "$WORKSPACE" >"$EVAL_TMP/error.out" 2>&1; then
-  fail "evaluate hard error preserves failure status"
-else
-  ERROR_RC=$?
-  if [ "$ERROR_RC" -eq 97 ]; then
-    pass "evaluate hard error preserves failure status"
-  else
-    fail "evaluate hard error preserves failure status (rc=$ERROR_RC)"
-  fi
-fi
-if ! find "$EVAL_TMP" -mindepth 1 -maxdepth 1 -name 'aibrain-*' -print -quit | grep -q .; then
-  pass "evaluate hard error removes baseline and sandbox temp dirs"
-else
-  fail "evaluate hard error removes baseline and sandbox temp dirs"
-fi
-
-# Interrupt while the baseline harness is running, before sandbox allocation.
-SIGNAL_MARKER="$EVAL_TMP/signal.started"
-echo '{"task_success":0.7,"memory_kv_norm":1.0}' > "$WORKSPACE/memory/self-mod/baseline-metrics.json"
+  if echo "$BAD_TIME_OUT" | …575 tokens truncated…metrics.json"
 EVAL_TRAP_SLEEP=1 EVAL_TRAP_MARKER="$SIGNAL_MARKER" TMPDIR="$EVAL_TMP" WORKSPACE="$WORKSPACE" \
   bash "$SM/evaluate-proposal.sh" --proposal "$LEGAL" --suite-root "$SUITE" --workspace "$WORKSPACE" \
   >"$EVAL_TMP/signal.out" 2>&1 &
@@ -549,3 +498,4 @@
   exit 1
 fi
 exit 0
+
```

Exact EOF-only changes on the other files: remote byte content ends `\n\r\n`; normalized remote ends `\n\n`, while normalized local ends `\n`. No textual lines differ.

## Authority and reconciliation

Case 2 applies. The remote ancestry is newer and legitimate for the chain, map context, variants receipt, and run log. Those three files were restored from `FETCH_HEAD`; only the existing Correction 3 row was edited afterward. The remote harness blob contains the literal prefix `Warning: truncated output (original token count: 5575)`, `Total output lines: 552`, and a replacement line `  if echo "$BAD_TIME_OUT" | …575 tokens truncated…metrics.json"`. It omits the complete fail-closed assertion block and evaluator cleanup/error checks present locally. The verified local S29 harness therefore restores the authoritative content.

The local audit publish will create a new commit directly on true head `c5ef17b60019808c1abed43222e9ab0c4c442822`, guarded by that expected head with `force=false`. No evaluator or `autonomy.window_days` code changed. No shell `git push`, SSH remote, or credential entry was used.

## Publish and final state

Stage 1 published complete local S29 harness plus this receipt and the Correction 3 map row. Commit: `2be72358fa0220745c49289374c97e65069cef90`, parent `c5ef17b60019808c1abed43222e9ab0c4c442822`. `github_update_ref` used expected head `c5ef17b60019808c1abed43222e9ab0c4c442822`, `force=false`, and returned success. A new branch-name `github_fetch_commit` returned `2be72358fa0220745c49289374c97e65069cef90`; branch-ref reads verified map blob `a9fac81ee660d851ae1933f2ee2494e1d3aa930b`, harness blob `7a79f3ad14867e9e1ccd63213392bc492d78bb8b`, and this receipt blob `743d72c60a932e8e0cc19a8c2ddca44a20c97503`. This is the verified content head recorded by this receipt. A follow-up receipt commit records these readback values. A commit cannot contain its own SHA; the terminal follow-up head is recorded in the companion `.out` completion log.

Local HEAD before handoff was `ac42a7812b7090fe1b28130b124ce1b6d4f8c120`, which is not an ancestor of the verified remote chain. After final publish verification, the local branch will be fast-forwarded to the remote receipt head; no rebase will be used. The original local HEAD remains recoverable by its commit SHA.

