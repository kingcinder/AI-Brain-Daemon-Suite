# Placenta sealed-index live deployment check — 2026-12-08

## Result

The live deployment already contained the `_SealedIndex` restoration before this stream acted. No live file was changed, so no backup was created. This is a verified no-op deployment, not a claim that this stream copied or wrote the file.

## Target and source

- Live host: `htch-runtime`, reached as root through `ssh juno-admin`.
- Live file: `/home/hatch/.juno-brain/workspace/skills/womb-memory/scripts/placenta-filter.py`.
- Branch source: `skills/womb-memory/scripts/placenta-filter.py`.
- Branch SHA-256: `00634e6f5de4a7e713ae54396574b785b17450e4afd40718170ac4c099d61680`.
- Live SHA-256: `5cf46619f769e2c2721ad6fa2c62bdf6204aca0900100ddde23d6f66fd64d5d4`, matching S7's recorded known-fast source hash and live pre-repair hash in `placenta-index-regression-2026-12-06.json`.

S7 restored three pieces in the branch source: `_SealedIndex`, one index construction per `filter_rows` call, and `sealed_index.similarity(...)` for candidate rows. Branch lines are 103–140, 146, and 171. Live source has the equivalent index class at lines 103–149, construction at line 152, and indexed call at line 177. The live class uses different comments and local names; the full files are not byte-identical. Both preserve `_sealed_similarity` as the brute-force reference. Live also contains later `intake_rows` changes absent from this branch, so replacing the whole live file would discard live-only behavior. The live accelerated code was retained.

The exact live hash and `_SealedIndex` presence are consistent with the S7 receipt's reported fast-source hash. No branch-region hash was imposed on the live file because its implementation predates this branch's wording and includes independent live changes. Runtime proof below verifies the operative behavior.

## Live verification

Focused live index-use proof executed with Python 3.12.3, importing the live file by its full path. It patched `_sealed_similarity` to raise, called live `filter_rows` with a matching sealed row, and confirmed `quarantine / sealed_contamination`:

```text
PASS live filter_rows used _SealedIndex; reference scan patched to fail; matching sealed row quarantined
```

The first shell wrapper printed that PASS but then exited nonzero because of an extra here-document terminator (`NameError: name 'PY' is not defined`). The proof was rerun using a clean piped script and passed; only the clean result above counts.

The live suite command was attempted:

```text
cd /home/hatch/.juno-brain/workspace/skills/womb-memory && python3 -m pytest -q tests
/usr/bin/python3: No module named pytest
```

The deployed `tests/run_womb_fixture_tests.sh` requires pytest. No pytest executable or package was found under the live `.juno-brain` paths searched. Therefore, the full live filter suite is unmeasured and not claimed as passed. The S7 branch suite result remains 292 passed, 6 skipped; focused branch index-use test passed 1. Its local synthetic benchmark measured 7.21x; no live timing was taken.

## Backup and publication

Backup path: none. The live file was not modified because it already had the indexed path.

This receipt records the live state and verification. Commit and authenticated GitHub MCP publication status are recorded in the accompanying `.out` log.
