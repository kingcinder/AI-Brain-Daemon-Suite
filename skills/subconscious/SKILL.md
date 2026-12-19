---
name: subconscious
description: Haxx's subconscious — visual access to the rolling last twelve recorded turns, pulse, organ signals, salience, and gate verdicts.
metadata:
  atlas:
    tags: ["memory", "dashboard", "thought-ledger", "salience", "ai-brain"]
    created: "2026-12-19"
---

# The Subconscious

The 23rd organ. It provides visual
access to Haxx's **subconscious** — the rolling ledger of his last
twelve recorded turns: pulse/tick rhythm, the organ health
roster, salience and affect signals (amygdala / insula / neuromodulator
state), gate verdicts, self-mod proposals, memory-well depth, sub-self
(spawn) activity, degraded-core flags, and the subconscious — rendered as the **The Subconscious** dashboard tab and served
read-only at `GET /__subconscious` (same read-auth as the rest of the dashboard;
no write path exists).

**Honest limit:** raw model inference / chain-of-thought is not
capturable. The subconscious shows *recorded* deliberations, decisions and
organ signals — what was written to the thought ledger and what the
organs measured. An unrecorded thought does not appear; recording is the
bound practice that makes the window true.

## Recording into the subconscious

Every turn's deliberation / decision / salience / intent is appended
through the harness before or within acting:

```bash
thought-append.sh "<thought>" ["<decision>"] [salience 0-1] [organs csv]
# e.g.
bin/thought-append.sh "Weighing the roster change" "Add subconscious as organ 23" 0.8 subconscious,verification-memory
echo "<thought>" | skills/subconscious/scripts/thought-append.sh
```

Entries land in `memory/thought-ledger.jsonl` (the subconscious's
underlying ledger; the path stays stable for durability wiring) as
`{timestamp, session, thought, decision, salience, organs}` — flocked
append, 4000-char caps, size-capped rotation
(`THOUGHT_LEDGER_MAX_BYTES`, default 5 MiB). Each append refreshes
`memory/subconscious.json` best-effort so the subconscious shows the thought
immediately (`SUBCONSCIOUS_NO_REFRESH=1` skips the refresh). The
subconscious view — dashboard panel and `subconscious.json`'s `subconscious`
field — is a rolling window of exactly the last twelve turns, newest
rolling in per append; older entries archive generationally in the
ledger beneath (size-capped rotation), never shown beyond twelve.

## The snapshot

`skills/subconscious/scripts/subconscious.sh` (daemon job `subconscious`)
reads the other organs' state **read-only** and atomically writes
`memory/subconscious.json` (schema 1): `pulse` (beat, helm health, tick runs,
waveform), `organs` (23-organ roster with fragment/state age, immune
cells, health), `affect` (amygdala dimensions, insula channels,
neuromodulators; `null` per absent source), `salience` (latest/mean/max
+ series), `gate` (kill-switch state, autonomy verdicts, signal-bus
metadata, thalamus stats), `self_mod` (queue depth, proposals by status,
autonomy, deferral), `memory_well` (depth/head_seq), `thought_ledger`
(total, recent entries, per-organ firing counts, hourly history),
`subconscious` (exactly the last twelve recorded turns),
`sub_selves` (spawn queue/results), `degraded` flags, and `history`
(compact points from `memory/subconscious-history.jsonl`, for graphing).

`skills/subconscious/scripts/generate-dashboard.sh` refreshes the
snapshot and writes the `subconscious` dashboard fragment: pulse
waveform, organ signal graph, affect/salience, gate verdicts, proposals,
memory-well depth, sub-self activity, and the subconscious (last twelve turns). All
rendered strings are XSS-escaped; the fragment live-refreshes from
`/__subconscious` when served.

## Former name

This organ was formerly named `heart-window` (renamed to `subconscious`
on 2026-12-19). Read-only alias shims remain for the old surface:
`GET /__heart` serves the same payload as `GET /__subconscious`, state
reads fall back to `memory/heart.json` (and history migrates from
`memory/heart-history.jsonl`) when the subconscious-named files are
absent, and `HEART_WINDOW_NO_REFRESH=1` still skips the append refresh.
Writes go only to the subconscious-named files. The thought-ledger path
`memory/thought-ledger.jsonl` is unchanged.
