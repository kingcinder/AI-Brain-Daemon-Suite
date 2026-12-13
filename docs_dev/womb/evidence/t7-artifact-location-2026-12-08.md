# T7 per-child artifact location investigation — 2026-12-08

## Finding

**PROVEN ABSENT in the locations searched.** No per-child manifest, checkpoint, episode store, or child-specific control input for Enlil or Edamu was found. No restore or episode-transfer drill ran. No birth step ran. All live-host access was read-only.

This receipt records S48's independent location search. It supplements, and does not rewrite, the S31/S41/S42/S46 drill history in [`t7-per-child-restore-drills-2026-12-08.md`](t7-per-child-restore-drills-2026-12-08.md). S46 ledger-prefix verification remains its own point-in-time evidence.

Searches were case-insensitive. Filename and path searches covered `Enlil`, `Edamu`, `womb-viability`, `per-child`, `checkpoint`, `episode`, `restore`, `child`, `lineage`, and `viability`; exact artifact basenames were `checkpoint.pt` and `episodes.jsonl`. Content searches used `Enlil`, `Edamu`, `womb-viability`, `per-child`, `checkpoint`, `episode store`, `restore`, `child controls`, `lineage`, and `viability`, plus exact artifact basenames where stated. Hidden paths were included. `.git` and `__pycache__` were excluded from live-workspace content searches; top-level directories were still listed.

## 1. Live Juno VM

Route: `ssh juno` → hostname `htch-runtime`, boot ID `4b4a0fad-b51d-45c0-b558-85f871f37592`. A second read-only content pass used `ssh juno-admin` (`uid=0`) to cover files that the unprivileged account could not read. No files were changed.

### Workspace root

Exact root: `/home/hatch/.juno-brain/workspace`.

Top-level directory listing, including hidden directories:

```text
.github
__pycache__
core
cron.d
docs
docs_dev
memory
scripts
skills
tests
transcripts
vm-recovery-notes
```

The live `find` filename search traversed the full workspace, pruned `.git` and `__pycache__`, and returned no path matching the exact child names or artifact names:

```text
EXACT_CHILD_PATHS
EXACT_ARTIFACT_PATHS
```

Both result sections were empty. The broader name search did find code and documentation paths, including `WOMB_STATE.md`, `/home/hatch/.juno-brain/workspace/docs_dev/womb`, `/home/hatch/.juno-brain/workspace/skills/womb-memory`, `skills/womb-memory/foundation/child-flow-map.json`, `scripts/womb_episodes.py`, and `scripts/womb_viability.py`. These are shared status, source, and wiring files, not child artifacts.

Full-workspace content search used `rg -il -uuu --hidden -g "!.git/**" -g "!**/__pycache__/**"` for each requested term. It found textual references, mostly conversation, dashboard, and source data, but those matches did not name artifact paths. Per-term matching-file counts:

```text
Enlil=160
Edamu=161
womb-viability=2
per-child=46
checkpoint=268
episode store=21
restore=263
child controls=1
lineage=337
viability=20
```

The exact filename search for `Enlil`, `Edamu`, `checkpoint.pt`, and `episodes.jsonl` returned no paths. Search for `womb-viability` returned no directory. Text hits for `Enlil` and `Edamu` are not child directories or artifact files. Search of all 136 `memory/**/manifest.json` files for `Enlil`, `Edamu`, `womb-viability`, `checkpoint.pt`, `episodes.jsonl`, `per-child`, or `child controls` returned no matches.

### Authoritative memory root

Exact path: `/home/hatch/.juno-brain/workspace/memory`.

The complete top-level Womb directory listing was:

```text
womb-corpus
womb-lots
womb-replicas
```

`/home/hatch/.juno-brain/workspace/memory/womb-viability` was absent. Exact searches under this root returned no path named Enlil or Edamu and no file named `checkpoint.pt` or `episodes.jsonl`. The memory artifact-name filter returned only shared/corpus/lot manifests; no child-specific manifest, viability report, or child control file appeared. The existing `womb-state.json` is shared state.

The lot inventory contained 86 hash-named directories, 86 `manifest.json` files, and 86 `rows.jsonl` files. The manifest content search returned no child or restore-artifact references. These lots are not child checkpoint or episode stores.

### `skills/womb-memory/`

Exact path: `/home/hatch/.juno-brain/workspace/skills/womb-memory`.

Top-level entries were `.pytest_cache`, `SKILL.md`, `bar-registry.json`, `capability-manifest.json`, `foundation`, `scripts`, and `tests`. Filename search found `foundation/child-flow-map.json` and the shared implementation files `scripts/womb_episodes.py` and `scripts/womb_viability.py`; no Enlil/Edamu path, `checkpoint.pt`, or `episodes.jsonl` existed. The matching implementation/test content describes code behavior and fixtures only.

### `/home/hatch/.juno-brain/workspace/docs_dev/womb/`

The full tree was included in the workspace filename and content searches. It contains Womb plans, backups, test material, and the prior drill receipt. No Enlil- or Edamu-named path, child artifact basename, or `womb-viability` artifact directory was found. The prior drill receipt is historical evidence, not a live child artifact.

## 2. Biometronic Harness worktree

Exact root: `C:\Users\cody\AppData\Local\Temp\biometronic-streams\s2-e1-sync`.

`docs_dev/womb/` was searched recursively, including hidden files. `skills/womb-memory/` was searched recursively, including `scripts/` and `tests/`. A repository-wide path scan found no Enlil- or Edamu-named artifact, no file named `checkpoint.pt` or `episodes.jsonl`, and no per-child artifact directory.

Repository-wide content search, with `.git` and `__pycache__` excluded, used:

```text
Enlil|Edamu|womb-viability|checkpoint\.pt|episodes\.jsonl
```

The matching paths were `brain-dashboard.html`, `docs_dev/womb/rocm-womb-rules-reconfiguration-plan.md`, this prior drill receipt, `docs_dev/womb/evidence/t1-t21-acceptance-map.md`, `skills/womb-memory/scripts/womb_viability.py`, and `skills/womb-memory/tests/test_womb_development.py`. These are dashboard text, documentation, source, and a code-defined test fixture. They are not live per-child artifacts. In particular, the test creates `tmp_path/womb-viability/<member>/checkpoint.pt` and `episodes.jsonl`; fixture paths were not counted as artifacts.

`womb_viability.py` defines the expected artifact root as `<memory>/womb-viability/<member>/`. It verifies manifest-bound hashes for `checkpoint.pt` and `episodes.jsonl`, model configuration/factors and probes, lot ownership, and episode-row round-trip. This code reference supplied the build definition below; it did not establish artifact presence.

## 3. codypc Documents

Exact root: `C:\Users\cody\Documents\The Biometronic Harness`.

The full Documents tree was searched for names. Text content search scanned 1,042 documentation/source text files outside `feedstock-staging`, `.git`, and `__pycache__`; the requested terms matched 196 files because words such as `restore`, `checkpoint`, and `lineage` occur in ordinary project prose and source. Exact child-name content matches outside the nested checkout were `Womb-Phase-One-and-Two-Finish-Out-Prompt.md` and the generated `AI-Brain-Daemon-Suite-main\AI-Brain-Daemon-Suite-main\brain-dashboard.html`. Neither is a per-child artifact.

The nested checkout at `C:\Users\cody\Documents\The Biometronic Harness\AI-Brain-Daemon-Suite-main\AI-Brain-Daemon-Suite-main` was searched as another code/documentation copy. Exact artifact-string hits were only `brain-dashboard.html`, `skills/womb-memory/scripts/womb_viability.py`, and `skills/womb-memory/tests/test_womb_development.py`; no child artifact path was found. `feedstock-staging` contains row data and was included in filename checks; it is not a checkpoint or episode store.

The archive `C:\Users\cody\Documents\The Biometronic Harness\biometronic-womb-build-2026-12-04.zip` was listed without extraction. Of 227 members, only `skills/womb-memory/capability-manifest.json` matched the searched artifact/manifest names. No member path named Enlil or Edamu or ending in `checkpoint.pt` or `episodes.jsonl` existed. No reparse-point/symlink path was found under the Documents root.

## 4. VPS

Route `ssh vps` was reachable. Hostname: `monetarium-node`.

The exact directory `/home/ubuntu/womb-ledger/` contained:

```text
/home/ubuntu/womb-ledger/bar-registry.json
/home/ubuntu/womb-ledger/womb-ledger.jsonl
```

The `/home/ubuntu` path search found no Enlil/Edamu path, Womb viability path, `checkpoint.pt`, or `episodes.jsonl`. Generic `child`, `checkpoint`, and `restore` filename hits were unrelated Go module files (`.../go/pkg/mod/...`) and `/home/ubuntu/restore-wallet.sh`. No child artifact was found.

## 5. Leads followed

- Live lot manifests: all 136 memory manifests were searched for child names and artifact references; zero matches.
- Local and duplicated `womb_viability.py` / `test_womb_development.py`: inspected as implementation and fixture references. The fixture creates temporary artifacts only; it has no live-child artifact source.
- Documents ZIP: member paths searched without extracting; no child checkpoint or episode store.
- Documents tree symlinks: none found.
- VPS ledger root and all `/home/ubuntu` Womb/child/viability filename paths: searched; no relevant child location.

No discovered reference pointed to another per-child artifact store. Shared `womb-state.json`, hash-named lots, code paths, and test fixtures are not substitutes for child-specific restore inputs.

## Independent child outcomes

### Enlil — drill 1

- Manifest: absent from all searched locations.
- `checkpoint.pt`: absent from all searched locations.
- `episodes.jsonl`: absent from all searched locations.
- Per-child control inputs: absent. Shared Womb state and environment files do not provide a child-specific control bundle.
- Result: **BLOCKED before scratch copy or drill**. No source artifact exists to hash or restore. No drill ran.

### Edamu — drill 2

- Manifest: absent from all searched locations.
- `checkpoint.pt`: absent from all searched locations.
- `episodes.jsonl`: absent from all searched locations.
- Per-child control inputs: absent. Shared Womb state and environment files do not provide a child-specific control bundle.
- Result: **BLOCKED before scratch copy or drill**. No source artifact exists to hash or restore. No drill ran.

No sizes or SHA-256 values apply because neither child's artifacts exist in the searched roots.

## Precise build definition for the next T7 drill stream

No files below were created by this investigation. Build decision and artifact creation remain separate work.

For each child independently, use the live-memory-relative path:

```text
memory/womb-viability/Enlil/manifest.json
memory/womb-viability/Enlil/checkpoint.pt
memory/womb-viability/Enlil/episodes.jsonl
memory/womb-viability/Enlil/control-inputs.json
memory/womb-viability/Edamu/manifest.json
memory/womb-viability/Edamu/checkpoint.pt
memory/womb-viability/Edamu/episodes.jsonl
memory/womb-viability/Edamu/control-inputs.json
```

Each member directory must contain:

1. **`manifest.json` (UTF-8 JSON object):** `child` equal to the directory/member name; nonempty `lots` array of Womb lot hashes whose manifests name that child as `admitting_contract`; nonempty `probes` array of integer-token arrays, each with at least two values; `checkpoint_hash` and `episode_store_hash` as lowercase SHA-256 hex digests of the exact files; `config_hash` equal to SHA-256 of canonical compact sorted-key JSON for `{"model": checkpoint.config, "factors": checkpoint.identity.factors}` (factors may be null). This matches `womb_viability.execute` validation.
2. **`checkpoint.pt` (PyTorch `weights_only=True` loadable):** mapping with `config` accepted by `womb_blocks.build_model`, `state_dict` loadable by that model, and optional `identity.factors`. Model output for every manifest probe must be finite, and original/restored outputs must compare equal. Record source provenance and hash before any copy.
3. **`episodes.jsonl` (UTF-8 JSONL):** one JSON object per episode; every row must have a nonempty, unique `event_id`. Preserve parsed row order and content exactly through scratch export. Record source byte count and SHA-256.
4. **`control-inputs.json` (UTF-8 JSON object for a scratch-only runner):** bind `child`, capture time, pinned bar-registry identity, and SHA-256/source path for that child's observed control inputs. Supply child-specific snapshots with the formats consumed by `womb_environment.sample`: `immune-stations.json` with integer `organCells`; `helm-health.json` with finite nonnegative `merge_latency_p90_s`; `womb-gate/environment-bar.json` with positive finite `merge_latency_p90_max_seconds`, `signed_by: "juno-gate"`, and matching `bar_registry`; and a state object with `lastBarrierProbe` (`at`, `probed`, `leaked`). Provide separately identified inputs for jam refusal and a later clear census, plus a 27-hour stale probe refusal and a 26-hour fresh-probe boundary case. The values must come from authorized, attributable observations and the pinned registry; do not invent or borrow fixture data. `womb_environment.sample` receives the memory root and state object as separate arguments, so the scratch runner must materialize each scenario in an isolated scratch memory tree. It must never write these controls or a viability report to live memory.

The next stream must first verify each source artifact's path, byte count, SHA-256, manifest binding, and child identity. It can then copy only to scratch and run the two drills independently, Enlil first and Edamu second. This receipt does not authorize creation of the listed artifacts or execution of the drills.

## Publication baseline

Branch lookup found `stream/2026-12-08-s2-e1-sync`; comparison by GitHub MCP resolved its remote head as `aeb30927b4ef28b337faf4a6c929ae062626edd7`. Before editing, the receipt matched its remote branch blob after CRLF-to-LF normalization: local normalized Git blob SHA and remote blob SHA were both `40cc9a1c90b33e9181b6187765e6cef66fbd8b23`.

The acceptance map differed by one leading line already present remotely:

```text
Warning: fs was declared with const; use let for reassignable variables.
```

The rest of the file matched after line-ending normalization. Local work will update its T7 row only. Remote publication will use the remote file as its base and preserve that pre-existing line and all other remote content.
