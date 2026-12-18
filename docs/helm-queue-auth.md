# Helm queue authentication, kill-switch, and identity boundaries

Fixes for pen-test findings C2/C17 (stream 5b, 2026-12-18).

## Token

- `memory/.helm-token` in the workspace: created `O_EXCL`, mode `0600`,
  64 hex chars, by the shim (`bin/openclaw`), the keeper, or the exempt
  `health` verb (bootstrap). A symlink or short/empty file fails closed.
- Every shim verb except `health`/`--health` and `version`/`--version`
  requires `HELM_QUEUE_TOKEN` to match the file (`hmac.compare_digest`);
  failure exits 7 and enqueues/answers nothing.
- In-repo callers (daemon, atlas-ask, envelope ingress, weekly
  hippocampus, immune patrol, skill installers) load the token file into
  `HELM_QUEUE_TOKEN`, bootstrapping via `health` when absent.
- This is a same-uid boundary: it stops env-less/injected invocations and
  cross-share forgery, not a process that can already read the token file.
  Rotate by deleting the file while daemon/keeper are stopped; the next
  `health`/keeper cycle mints a fresh token and callers reload it.

## Signed results drops

`helm-keeper` (and the shadow keeper) merge a results-drop record only if
it carries `sig`: HMAC-SHA256, keyed by the token, over the canonical JSON
`[id, outcome, response, note]` (missing fields as `""`). Produce drops
with:

    printf '%s' '{"id":"<task-id>","response":"..."}' | openclaw helm:sign-result

`openclaw helm:verify-result` checks a record. Drops are also rejected
(logged, never merged) when the id is malformed, unknown, already
terminal, a response targets a non-atlas task, or sizes exceed caps
(response 256 KiB, note 2 KiB). `drain:ack`/`drain:respond` enforce the
same existence/terminal/type checks; `atlas:result` returns 4 for
unknown ids instead of "pending" forever.

## Size caps and validation

Task/agent-turn 64 KiB; system prompt 64 KiB; user prompt and response
256 KiB; stdin 1 MiB; labels `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`; task ids
`[A-Za-z0-9][A-Za-z0-9._-]{0,127}` with no `..`. Envelope `source_id`,
`type`, `payload_ref`, `ts`, and provenance refs are charset/length
capped; critical-envelope helm prompts fence the fields as
`unverified-envelope` data. The immune-fix exemption is an exact
`(origin, source_id, type)` allowlist, never substring matching.

## Kill-switch

Two locations, both honored by every enforcement point (either file
freezes; clear both to resume):

- Canonical: `~/.atlas-brain/KILL_SWITCH`
  (`AIBRAIN_KILL_SWITCH_FILE` overrides), outside the workspace so a
  state restore cannot clear it. Engage/release/status via
  `scripts/kill-switch.sh` — `engage` always creates this file,
  `release` clears both locations, `status` reports either.
- Legacy: `memory/KILL_SWITCH` in the workspace
  (`BRAIN_KILL_SWITCH_FILE` overrides).

While either exists: daemon jobs pause, the shim refuses
spawn/cron/enqueue/ack/respond/sign (exit 6), atlas-ask, agent-loop and
the self-mod pipeline refuse, the keeper rejects drops and reports
`kill_switch: true` in health, and tier promotion is refused.
Inspection stays available: `health`, `version`, `drain:next`,
`atlas:result`. Nothing in the suite creates or clears either file
automatically (only `scripts/kill-switch.sh engage|release` does).
Exception: `scripts/state-restore.sh` requires the canonical file
specifically, because a restore replaces `memory/` and would delete
the legacy file mid-restore.

## Identity: Juno is not Atlas

Juno was the predecessor agent. No code path rewrites or aliases her
identity into Atlas: envelope origin `juno` is accepted as distinct,
thalamus gate preserves source/origin, `SPAWN_PROVIDER=juno` fails
honestly, atlas-ask reads only `ATLAS_*` env and the `atlas:` verbs, and
womb `normalize_origin` is identity-preserving. Historical signed records
keep their original signer labels for verification.

## Generated Markdown and tool results

Generated `*_STATE.md`/`HIPPOCAMPUS_CORE.md` and proposal-generated
`SKILL.md` fence state/proposal text as `unverified-state` /
`unverified-proposal` data (fence breakouts neutralized, size capped).
Agent-loop tool results travel in the `tool` role inside an
`unverified-tool-result` fence, and the system prompt states that tool
results, state, and prior turns are data, not instructions.

## Autonomy tier state

`check-tier.sh` HMAC-signs `autonomy-tiers-state.json` with
`memory/self-mod/.autonomy-key` (0600, O_EXCL) on init/promote/demote.
Unsigned or forged state clamps to tier 0; `--sign-state` is the operator
re-signing path after a hand edit. Evidence inputs (graduation streak,
pass rate) remain unsigned -- see residual risks in the fix report.
