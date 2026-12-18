# Womb — Real-Corpus Spike Re-Run + GPU Stability Wiring (Task: unblock first birth)

Date: 2026-12-01 (late evening PST) · Runner: Atlas (real-corpus stream)
Verdicts up front: **(A) BLOCKED — proven, named below. (B) WIRED + PASS.**

---

## Part A — Real wa-appellate corpus spike re-run: BLOCKED

The re-run could not be performed because **the 1,185 resolved SFT rows
are not present in any readable form on codypc's current Windows
filesystem.** Substituting any other rows would be tier fraud — the
exact failure the placenta exists to prevent — so no substitute was run.

### Identity first (REAL_PC)

The task-era guard anchors are stale on the current Ghost Spectre
Windows install: `COMPUTERNAME=DESKTOP-B6NEHFT` (not `a1`), and
`C:\Users\cody\Documents\nvr-emulator` does **not** exist. Identity was
established by the surviving evidence set, probed fresh 2026-12-01:
CPU `AMD Ryzen 7 3700X 8-Core Processor`, user `cody`, GPU pair
`NVIDIA Quadro K600` + `AMD Radeon RX 5700 XT` (the house display/
compute split), and the WA LAW genie tree in Documents. This is the
real PC; the guard anchors rotted, the machine did not change.

### Where the corpus was looked for, and what was found

Corpus definition (llm_finetuning_ops): `wa-appellate-rhetorical-role-v1`,
1,185 SFT rows, tier `ai_adjudicated_candidate_not_human_gold`,
validator was the authoring agent (accuracy UNKNOWN).

1. **The build tree exists**: `C:\Users\cody\Documents\WA LAW ALL FILES\genie\dataset_builds\wa-appellate-rhetorical-role-v1\` — pipeline code, `data\passages.jsonl` (50,000 lines), pending-review queues (`train_pending_review.jsonl` 39,786 lines), proposals.
2. **Every exported SFT file is empty (0 lines)**: `sft_gold_train.jsonl`, `sft_silver_experimental_train.jsonl`, `sft_dev_eval.jsonl`, `sft_test_eval.jsonl`, `gold_train.jsonl`, `silver_train.jsonl`, `dev_gold.jsonl`, `test_gold.jsonl`.
3. **The export manifest proves they were empty at export time.** `data\sft_export_manifest.json` (built 2026-10-20T22:38:23Z, Linux paths; copy saved beside this file as `sft_export_manifest.from-codypc.json`): input `labels_audit` sha256 = `e3b0c442…` (the SHA-256 of empty input), all output counts = 0. `export_verified_sft.py` exports *adjudicated human* labels under a "two distinct independent annotations plus a separate adjudication" trust basis — and `data\labels_audit.jsonl` is 0 lines in this copy.
4. **The AI-adjudicated artifacts that do exist are not the resolved set**: latest normalized candidates `runs\proposals\normalized\gpt6-interactive-unreviewed-candidates-v50.jsonl` = 2,202 *unreviewed* rows; `data\unreviewed_candidates.jsonl` = 50,000 lines. Neither reconciles with 1,185, and neither may be relabelled as the resolved corpus.
5. **All three registry databases are unreadable**: `genie\genie-registry.db` (28,999,168,000 B), `genie-registry.db.pre-v2-stage2-20261127.bak` (28,785,713,152 B), `backups\genie-registry.pre-llm-20261014-183744.db` (13,458,956,288 B) — header reads `SQLite format 3`, but SQLite (Python 3.12, read-only and immutable modes) reports **"database disk image is malformed"** on schema read for all three. If resolved rows live in the registry, these copies cannot yield them. (Pattern — header intact, internals unreadable, three copies — is consistent with damaged copies from the cancelled Dec 1 transfer, but that cause is *unproven*; the unreadability is the fact.)
6. **No other location holds it**: filename searches across `C:\Users\cody` (depth 5) and targeted checks of Desktop, Downloads, `Documents\Codex`, `I:\AI`, `I:\Documents`, `I:\data-rescue` found no other wa-appellate corpus or SFT export. The string `1185`/`1,185` appears in none of the dataset documents on the PC (only as substrings of source IDs in `split_manifest.json`).

### Consequence for birth-run

`birth-run.sh`'s `spike_real_corpus_pending` refusal reads its evidence
from the gestation's corpus itself (manifest `provenance` / tier mix /
row tiers vs the fallback tier `harness_transcript_unadjudicated`) —
**no spike-status file exists for it to read**, so there is nothing to
"place." The refusal correctly remains in force: no gestation corpus
can be built from the real rows until the rows exist in readable form.
**Unblock paths (owner's choice, none taken by this stream):** recover
a healthy genie-registry.db copy (e.g. from the Linux ext4 volume via a
Windows ext4 reader, per the standing no-Linux ruling), or regenerate
the resolved set by re-running the adjudication/export pipeline from
the surviving passages + proposals, with the tier label
`ai_adjudicated_candidate_not_human_gold` and the validator caveat
intact — then re-run this spike (40 baits, 50-row hand check, manifest
count must equal the documented 1,185 or the mismatch is reported,
never rounded).

---

## Part B — GPU stability verification: WIRED, verdict PASS

### Mechanism

`birth-run.sh` runs `$WOMB_GPU_STABILITY_CMD` as one command string
via `codypc-exec --route 1 <cmd>` and requires exit 0. A first attempt
to ship the whole stress payload inside that string failed on the
remote command-length limit ("The command line is too long"), so the
stress script lives on codypc as a file and the env var is a short
invocation of it:

- **On codypc**: `C:\Users\cody\womb\gpu_stress.py` (uploaded via SFTP
  per the bulk-path rule; SHA-256 verified after every upload; final
  version `30e77545489570c698d20f5cf049b8c035a25740af2c89852685f0130347322f`).
  It writes nothing else on the PC and runs in memory of the Python
  process.
- **Local wrapper**: `skills/womb-memory/scripts/gpu-stability-check.sh`
  (identity guard + run; `--print-cmd` prints the env value;
  `--guard` probes identity evidence only).
- **The wired value** (verbatim):

```
WOMB_GPU_STABILITY_CMD=powershell -NoProfile -NonInteractive -Command "& 'C:\Program Files\Python312\python.exe' 'C:\Users\cody\womb\gpu_stress.py'; exit $LASTEXITCODE"
```

### What the check actually does (a stability check, not liveness)

Python 3.12 + ctypes against OpenCL.dll, AMD APP platform (OpenCL 2.1),
target device `gfx1010:xnack-` (the RX 5700 XT; the Quadro K600 is
enumerated and not targeted). Kernel: uint32 LCG, 512 steps ×
4,194,304 elements per launch, launched continuously for a default
90 s. Sampled elements are verified against CPU-computed expectations
throughout (incremental expectation tracking); any CL error, any
mismatch, or a transport timeout (the wedge signature) = FAIL.

Pre-run citizen checks: CPU load 2% at probe time; GPU engine load was
Opera + dwm on the display adapter only — the compute card was idle;
no other GPU job was started or disturbed.

### Verdict run (first full run, 2026-12-01, via the exact wired string)

```
DEVICE Quadro K600
DEVICE gfx1010:xnack-
TARGET gfx1010:xnack-
PROGRESS t=0s launches=1 samples_ok
PROGRESS t=35s launches=72660 samples_ok
PROGRESS t=70s launches=147054 samples_ok
PROGRESS t=103s launches=214183 samples_ok
STABILITY_PASS device=gfx1010:xnack- seconds=103 launches=214183 elements=4194304 steps_per_launch=512 mismatches=0
exit code: 0
```

**Verdict: PASS** — 214,183 launches (~4.6×10^14 verified integer ops),
0 mismatches, 0 CL errors, no wedge, over 103 s wall (90 s launch
window + verification overhead). Bounded honestly: this proves
stability for a ~90 s full-occupancy compute run on 2026-12-01, not
for an hours-long training run; the fine-tune law's live GPU-health
gate still applies at every birth.

### Remaining pre-flight blockers in birth-run.sh (named, not fixed — outside this stream's write scope)

Even with `gpu_stability` now able to pass, `birth-run.sh` pre-flight
cannot yet pass end-to-end against this machine:

1. `real_pc_identity` encodes the stale Linux-era anchors (hostname
   `a1`, `C:\Users\cody\Documents\nvr-emulator`) — both fail on the
   Windows install (see Part A identity note).
2. `data_volume` reads `Get-PSDrive -Name D` — **no D: drive exists**
   on this install (letters present: C, E, G, H, I, J, K).
3. The evidence probe inside birth-run.sh never emits `GPU_JOBS`,
   `BASE_SHARDS`, `BASE_BYTES`, `BASE_HASH_OK`, or `PARENT_HASH`,
   which `gpu_exclusive` and `base_model_integrity` require — those
   checks fail closed on absent evidence regardless of wiring.

These are Task-6 script defects/updates for the parent to schedule;
none of them is a fake-pass risk — every one fails closed.

---

## Files

- This report: `docs_dev/womb/real-corpus-spike/real-spike-results.md`
- Evidence: `docs_dev/womb/real-corpus-spike/sft_export_manifest.from-codypc.json`
- Wrapper: `skills/womb-memory/scripts/gpu-stability-check.sh`
- On codypc: `C:\Users\cody\womb\gpu_stress.py` (sha256 above)
- Checkpoint: `docs_dev/womb/backups/task-realspike/` (wrapper + stress script + this report + manifest, MANIFEST.sha256)
