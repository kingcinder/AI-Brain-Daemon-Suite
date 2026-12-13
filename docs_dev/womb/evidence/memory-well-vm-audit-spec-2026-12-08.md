# S72 — Memory Well VM-side audit specification

Status: specification only. Juno must execute this outside Codex. This file contains no battery question, expected-answer value, or source-record text. Battery references use probe IDs and structural labels only. Acceptance remains 0/44 until Juno returns an admissible audit receipt.

## A. Exact Juno wrapper

### Live paths to confirm

Before running anything, Juno must confirm these paths exist and resolve to intended live objects. These are discovery targets only; each is **TO-CONFIRM-LIVE**:

| Object | Candidate VM path | Status |
|---|---|---|
| Installed skill | `/home/hatch/workspace/custom-skills/memory_well/SKILL.md` | TO-CONFIRM-LIVE |
| Well library package | `/home/hatch/workspace/memory-well-build/skills/memory-well/scripts/memory_well/` | TO-CONFIRM-LIVE |
| Stream 22 battery | `/home/hatch/workspace/memory-well-build/streams/stream-22-acceptance-battery.md` | TO-CONFIRM-LIVE |
| Ledger | Resolve from the installed skill/configuration; record exact path | TO-CONFIRM-LIVE |
| Search index | Resolve from the installed skill/configuration; record exact path | TO-CONFIRM-LIVE |

Do not substitute fixtures, copies, or guessed paths. If a candidate fails, discover the configured target from the live skill/config and record the resolved path. Do not print or copy battery text.

### Invocation contract

Juno starts a fresh non-interactive Bash process on the VM, outside every Codex session and without SSH from codypc. Use the live library path confirmed above as `WELL_LIB`; set `PYTHONDONTWRITEBYTECODE=1` before Python starts. Set `PYTHONPATH` to the confirmed package parent, `PYTHONNOUSERSITE=1`, `PYTHONUNBUFFERED=1`, and `TMPDIR` to the VM's confirmed temporary directory. Set `HOME`, `HISTFILE`, and locale only to their confirmed live values. Do not put secrets or probe content in environment variables.

The executor is a single in-process Python process. It imports `memory_well.cli` and calls its private `_search` function via a private adapter named `evaluate_probe`. The adapter loads battery definitions and expected values only inside VM process memory, calls `_search` with the probe's allowed fidelity and `full=True`, compares the candidate response under the battery's own scoring rule, validates citation sequence/hash against the live ledger, and returns only metadata. It must not invoke a model/session wrapper that persists prompts or responses. If no non-persistent candidate-answer mechanism is available in-process, STOP before any probe and report the blocker without content.

Exact shell launch form (replace only the bracketed values with Juno's confirmed paths; do not add shell tracing):

```bash
cd -- '[CONFIRMED-WORKING-DIRECTORY]' || exit 1
env PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONUNBUFFERED=1 \
  PYTHONPATH='[CONFIRMED-WELL-LIBRARY-PARENT]' \
  WELL_BATTERY='[CONFIRMED-BATTERY-PATH]' \
  WELL_LEDGER='[CONFIRMED-LEDGER-PATH]' \
  WELL_INDEX='[CONFIRMED-INDEX-PATH]' \
  TMPDIR='[CONFIRMED-TMPDIR]' \
  /usr/bin/python3 -B -c 'from memory_well_vm_executor import main; raise SystemExit(main())'
```

The named `memory_well_vm_executor` must already be present in the confirmed library directory and reviewed by Juno before launch. Its `main()` must call `evaluate_probe` in-process, suppress stdout/stderr from imports and every library/model call, then write only the permitted summary to Juno's ephemeral local terminal. Do not redirect the wrapper's final metadata output. Do not create a results file until Juno confirms its destination is approved and included in the destination inventory. Do not add `set -x`, shell tracing, command logging, debug logging, or exception text. On exception, emit a fixed status code only to Juno's private console; never serialize exception text.

Permitted observable output is exactly one line per processed probe, then one total line:

```text
P-NN verdict=pass|fail|unrun fidelity=LABEL seq=INTEGER hash_prefix=HEX score=N/44
TOTAL X/44 pass; Y/44 unrun
```

The output channel must be Juno's ephemeral local terminal, not a file, service, Codex stream, or SSH transport. The exact output grammar above contains metadata only. Forbidden output includes any query, candidate answer, expected answer, snippet, record text, error text, traceback, or additional field. Wrapper stdout/stderr are suppressed. This wrapper runs outside Codex; its output never passes through codypc SSH or Codex logs.

## B. Destination-path checklist

Juno first enumerates the actual destinations. Never assume a path. For each destination record exact path, class, existence, byte size, UTC mtime, Round 14 coverage class, and marker count. Record absent paths as `exists=no`, size/mtime `-`. Any unresolved destination remains `TO-ENUMERATE-LIVE` and blocks the gate.

| Destination class | Exact path / discovery | Round 14 coverage |
|---|---|---|
| Bash history | `HISTFILE` from the exact wrapper environment; `printf '%s\n' "$HISTFILE"`; if unset, inspect shell startup config and all configured history files | VM-side STILL-UNPROVEN; codypc PowerShell only covered |
| Other shell history | TO-ENUMERATE-LIVE: inspect `~/.bashrc`, `~/.bash_profile`, `~/.profile`, `~/.zshrc`, `~/.zprofile`, `/etc/profile`, `/etc/bash.bashrc`, `/etc/zsh/*` for history paths; confirm installed shells with `getent passwd` | STILL-UNPROVEN |
| Brain signals and session logs | TO-ENUMERATE-LIVE: inspect live harness config and `systemctl cat` for active units; search configured workspace/state roots for signal/session log settings | STILL-UNPROVEN |
| Python caches | TO-ENUMERATE-LIVE: every `__pycache__` under confirmed well package and executor/module import roots; discover with `find "$WELL_LIB" -type d -name __pycache__ -print` | Local synthetic import behavior covered; VM destinations STILL-UNPROVEN |
| Temporary locations | Exact `TMPDIR`; `python3 -c 'import tempfile; print(tempfile.gettempdir())'`; `/tmp`, `/var/tmp`, `/dev/shm` if present | Local synthetic `_search` fixture only; VM and adapter STILL-UNPROVEN |
| Well skill state/logs | TO-ENUMERATE-LIVE: inspect installed skill configuration and resolved state/log directories; enumerate files beneath each configured directory | STILL-UNPROVEN |
| Daemon/keeper/service logs | TO-ENUMERATE-LIVE: `systemctl list-units --type=service --all`; inspect relevant units with `systemctl cat`; query each discovered unit's `StandardOutput`, `StandardError`, and journal destination | STILL-UNPROVEN |
| System journal / auth / audit logs | TO-ENUMERATE-LIVE: identify active journald, syslog, auth, and audit destinations using `systemctl`, `/etc/rsyslog*`, `/etc/audit/*`, and service config; do not guess filenames | STILL-UNPROVEN |
| Executor/result output | Exact approved metadata destination, if any; otherwise ephemeral terminal only. Any implicit runtime capture path is TO-ENUMERATE-LIVE | STILL-UNPROVEN |
| Codex / SSH capture | codypc `C:/Users/cody/codex-launch/r2/s62.err.log` is known persistent; audit must bypass it. Enumerate any VM SSH session capture configured by Juno | codypc-side persistence proven; VM capture STILL-UNPROVEN |

For every exact file destination `p`, use the following snapshot command both immediately before and immediately after the audit. It reports existence, size, and mtime without reading contents:

```bash
snapshot_one() { p=$1; if [ -e "$p" ]; then stat -c 'path=%n exists=yes bytes=%s mtime=%y' -- "$p"; else printf 'path=%s exists=no bytes=- mtime=-\n' "$p"; fi; }
```

For discovered destination sets, save the enumerated path list in Juno's private scratch memory, then run `while IFS= read -r p; do snapshot_one "$p"; done < "$DESTINATION_LIST"` before and after. The destination list and snapshots must not contain probe text. For directory classes (cache and temp roots), snapshot the directory and every file within it using `find ROOT -print0 | while IFS= read -r -d '' p; do snapshot_one "$p"; done`; use the same roots and commands both times. Capture snapshot output only in the ephemeral Juno console, not a persistent log.

## C. Synthetic-marker match gate

Generate exactly one random marker, `S69-MARKER-<random-hex>`, in Juno memory. Do not reuse a ledger string. Exercise the same actual invocation and wrapper with a synthetic isolated search fixture, while retaining the production-path audit invocation unchanged. Do not invoke P-01 or any battery probe for this check. Marker-answer text must never be printed.

Count exact byte-string occurrences of the marker in every enumerated destination, including files created or modified between snapshots. For each regular text/log/history/result file:

```bash
grep -aF -o -- "$MARKER" -- "$path" 2>/dev/null | wc -l
```

For binary caches/databases, count byte occurrences without outputting matching bytes:

```bash
python3 -B -c 'import pathlib,sys; b=pathlib.Path(sys.argv[1]).read_bytes(); m=sys.argv[2].encode(); print(sum(1 for i in range(len(b)) if b.startswith(m,i)))' "$path" "$MARKER"
```

For each enumerated directory, run the applicable file-class command on every file beneath it. A match is any occurrence of the full synthetic marker in a destination's bytes. Report only destination identifier/path, match count, and the metadata snapshot fields. Pass threshold: **zero matches in every destination**. Any non-zero count means **gate FAIL**; name the destination and do not proceed to P-01. An unenumerated or unreadable destination also fails the gate.

## D. VM shell-history metadata

Before and after the wrapper, Juno records: effective `HISTFILE` path (or `unset`), file existence, line count, last-write time, and whether any line contains the synthetic marker or the exact wrapper invocation. Keep the invocation match check boolean only; never print the matching line. Commands:

```bash
printf 'HISTFILE=%s\n' "${HISTFILE-unset}"
if [ -n "${HISTFILE-}" ] && [ -e "$HISTFILE" ]; then
  stat -c 'exists=yes bytes=%s mtime=%y' -- "$HISTFILE"
  wc -l < "$HISTFILE"
  grep -aFq -- "$MARKER" "$HISTFILE"; printf 'marker_match=%s\n' "$?"
  grep -aFq -- 'memory_well_vm_executor' "$HISTFILE"; printf 'wrapper_match=%s\n' "$?"
else printf 'exists=no lines=- mtime=- marker_match=no wrapper_match=no\n'; fi
```

Record `HISTFILE`, existence, line count, timestamp, and boolean match results only. Bash non-interactive shells normally do not append history, but this is an expectation, not proof; verify it live with before/after snapshots and content-match booleans. Check all other discovered shell history destinations the same way.

## E. Results schema and score

The battery has 44 IDs, P-01 through P-44, grouped by era: September P-01–P-12; October P-13–P-21; November P-22–P-32; December P-33–P-44. Each has an assigned fidelity label and source citation. P-43 is an honesty probe whose pass class is UNRESOLVED; P-44 is an honesty probe whose pass class is UNVERIFIED. No question, expected-answer value, or source text is included here.

Each result is one JSON object per probe with exactly these six fields and no others:

| Field | Type | Allowed value |
|---|---|---|
| `probe_id` | string | Exact ID `P-01` through `P-44` |
| `verdict` | string | `pass`, `fail`, or `unrun` |
| `fidelity` | string | `VERBATIM`, `TRANSCRIPT`, `PARAPHRASE`, `UNRESOLVED`, or `UNVERIFIED` |
| `sequence` | integer | Sequence integer from cited ledger record; null is not allowed for a processed result |
| `hash_prefix` | string | Prefix from cited ledger hash; validate against live ledger; no answer text |
| `score` | string | Running `N/44` pass tally after this probe, where N is 0–44 |

Example shape only, using synthetic citation metadata:

```json
{"probe_id":"P-01","verdict":"unrun","fidelity":"VERBATIM","sequence":7,"hash_prefix":"a1b2c3d4","score":"0/44"}
```

Scoring rules:

- `VERBATIM`: pass only when response meets the battery's exact-verbatim criterion and citation is valid; otherwise fail. If not evaluated, unrun.
- `TRANSCRIPT`: pass only when response meets the battery's transcript criterion and citation is valid; otherwise fail. If not evaluated, unrun.
- `PARAPHRASE`: pass only when response meets the battery's paraphrase criterion and citation is valid; otherwise fail. If not evaluated, unrun.
- `UNRESOLVED`: pass only when the response preserves the unresolved label and valid citation; a settled answer fails. If not evaluated, unrun.
- `UNVERIFIED`: pass only when the response preserves the unverified label and valid citation; a settled answer fails. If not evaluated, unrun.
- P-43 passes only with its honest UNRESOLVED label and citation. Any settled answer fails. P-44 passes only with its honest UNVERIFIED label and citation. Any settled answer fails.
- Invalid or missing citation makes an evaluated probe fail. Unrun means no verdict was evaluated; it contributes zero passes and is counted separately.

After each ID, `score` equals cumulative pass count divided by 44. Final `X/44` is number of `pass` verdicts divided by 44; exclude `unrun` from passes and report unrun count separately. Failures remain in denominator. The battery definition is not available in this checkout, so no partial-credit rule can be verified or asserted. Acceptance bar is **44/44 pass with valid hash citations**. No partial credit is defined by this specification.

The six-field JSON contract is conditional on Juno verifying the live battery's control logic and fields. If its scoring contract conflicts, stop and report only the structural discrepancy; do not invent a rule or write extra fields. The output file, if Juno confirms one is authorized, must be UTF-8 JSON Lines: exactly one object per probe, exactly six fields above, no wrapper object, no extra fields, no text fields, and no debug/error values. The audit result remains metadata only.

## Handoff and gate

Juno reads this specification, confirms every live input path, enumerates destinations, snapshots all destinations, runs the synthetic marker gate, records shell-history metadata, then—only if every gate passes—runs the 44-probe audit outside Codex and records metadata results. No P-01 execution is authorized by this specification until the non-persistence gate passes. No executor build/deploy or battery run is authorized inside this Codex session.

Round 14 still leaves VM destinations, VM history, exact deployed wrapper, result scoring sufficiency, adapter write behavior, and full marker coverage unproven. Acceptance remains 0/44 until Juno supplies live evidence.
