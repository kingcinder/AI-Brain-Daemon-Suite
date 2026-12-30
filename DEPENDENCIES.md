# Dependencies

[Repository documentation](docs/README.md)

This is the software dependency reference for reproducing runtime and verification environments: declared version floors, exact package pins, test tooling and platform-specific numerical profiles. See [Getting started](docs/GETTING_STARTED.md) for the reading and setup path.

Declared 2026-12-18 (pen-test C18: previously no manifest existed at all —
torch/tokenizers/pytest were imported but declared nowhere, and the
installer checked only that `jq` and `python3` existed).

## Python

Floor: **Python ≥ 3.11** (`hashlib.file_digest` in
`skills/womb-memory/scripts/womb_alphabet.py`, `zoneinfo` in
`bin/invariant-patrol.py`). CI uses 3.12. `install.sh` enforces the floor.

| Package | Pin | Where | Manifest |
|---|---|---|---|
| torch | `2.15.0` (`+cpu` wheel from the PyTorch CPU index in CI) | womb-memory (53 import sites) | `requirements.txt` |
| tokenizers | `1.0.0` | `skills/womb-memory/scripts/womb_alphabet.py` | `requirements.txt` |
| torch + torch-directml | `2.4.1` + `0.2.5.dev240914` (paired, own venv) | womb DirectML path, Windows only | `requirements-windows-directml.txt` |
| pytest (+ transitive) | `9.2.0`, hash-locked | 23 test files | `requirements-dev.txt` |

Everything else in the tree is Python stdlib or in-tree code. The core
daemon/keeper/gate/self-mod path needs **no** third-party packages.

### Hash-locking

`requirements-dev.txt` is fully hash-locked (pure-Python wheels).
`requirements.txt` is exact-pinned but not hash-locked: torch/tokenizers
wheels differ per platform and index, and pip's hash mode requires hashes
for the entire transitive closure, so no single file can be both portable
and hash-locked. Per deployment host, generate and keep a hashed lock:

```bash
python3 -m pip install pip-tools   # or use uv pip compile
pip-compile --generate-hashes --output-file=requirements.lock.txt requirements.txt
python3 -m pip install --require-hashes -r requirements.lock.txt
```

Update procedure: bump the pin in the manifest, regenerate the lock,
run the womb/turn-boundary suites, commit manifest + lock together.
There is no auto-updater; nothing downloads code at runtime or install
time (verified in the pen-test — keep it that way).

## System tools

Enforced by `install.sh` `check_prerequisites` (hard fail):

| Tool | Floor | Why |
|---|---|---|
| bash | ≥ 4 | associative arrays in `brain-daemon.sh` |
| python3 | ≥ 3.11 | above |
| jq | ≥ 1.6 | dashboard builder, manifest validation, job dispatch |
| bc | any (presence) | dozens of skill scripts compute with it; previously unchecked and supplied by an unverified cached `.deb` — install from the OS package manager instead |
| flock | any (util-linux) | install/pipeline single-instance guards |
| sha256sum | any (coreutils) | state backup/restore manifests |

Assumed present on a systemd Linux host (not installer-enforced):
`systemctl`, `curl` (loopback health probes only), `ssh` (tunnels),
`timeout`, `pgrep`, `ss`, `dpkg`/`setfacl` (host repair scripts).

Optional, fail-open: `vulkaninfo` / `nvidia-smi` / `rocm-smi` (VRAM
pressure path in `deep-brain-kernel.py`), `hermes` (legacy shape only),
`openclaw` (in-tree shim at `bin/openclaw`; spawn jobs skip with a
warning when absent).

## Model artifacts

The Qwen2.5-7B-Instruct safetensors shards used by womb-memory are
SHA-256-pinned and verified before use in
`skills/womb-memory/scripts/birth-run.sh`; the tokenizer file is likewise
hash-pinned in `womb_alphabet.py`. No `from_pretrained`/hub download
exists in the tree.
