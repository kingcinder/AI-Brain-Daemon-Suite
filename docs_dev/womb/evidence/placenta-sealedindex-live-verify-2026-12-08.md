# Placenta sealed-index live verification — 2026-12-08

## Live source read-back

- Host: `htch-runtime`, read as root through `ssh juno-admin`.
- Live path: `/home/hatch/.juno-brain/workspace/skills/womb-memory/scripts/placenta-filter.py`.
- Branch source: `skills/womb-memory/scripts/placenta-filter.py`.
- Branch SHA-256: `00634e6f5de4a7e713ae54396574b785b17450e4afd40718170ac4c099d61680`.
- Live SHA-256: `5cf46619f769e2c2721ad6fa2c62bdf6204aca0900100ddde23d6f66fd64d5d4`.
- Live `_SealedIndex` is present at line 103; per-call construction at line 152; indexed call at line 177. `_sealed_similarity` remains the reference implementation.
- Files are not byte-identical. The live copy has different comments/names and later `intake_rows` changes. This verification made no live writes. No backup was needed. No deployment was repeated.

## Live test attempts and results

Attempted full deployed suite:

```text
cd /home/hatch/.juno-brain/workspace/skills/womb-memory && python3 -m pytest -q tests
/usr/bin/python3: No module named pytest
```

Python was `/usr/bin/python3`, version `3.12.3` (GCC 13.3.0). `sys.path` was `['', '/usr/lib/python312.zip', '/usr/lib/python3.12', '/usr/lib/python3.12/lib-dynload', '/usr/local/lib/python3.12/dist-packages', '/usr/lib/python3/dist-packages']`. `pip3` exists; `python3 -m pip --version` returned pip 24.0 at `/usr/lib/python3/dist-packages/pip`. No pytest was installed. The deployed fixture runner requires pytest. Installing packages would mutate the live VM and was not necessary for this read-only verification, so no package was installed. Full live pytest suite: **not run; no pass claim**.

Read-only direct harness imported the live module by absolute path. It checked `_SealedIndex` results against `_sealed_similarity` for 150 deterministic query sets, then patched `_sealed_similarity` to raise and called live `filter_rows` on a matching sealed row.

```text
PASS parity all 150 queries
FILTER_DECISION quarantine
FILTER_REASON sealed_contamination
PASS live filter indexed path, reference patched to fail
```

This is focused live verification, not the full pytest suite. The branch's 292 passed / 6 skipped suite result remains branch-only.

## Live indexed/reference timing

Same live module, same host, same deterministic data for both paths: 2,400 sealed groups, 150 query sets, 3 repetitions per timing sample; five samples per path. All query results were checked for parity before timing.

```text
INDEXED_SECONDS 0.130889,0.130881,0.134321,0.127989,0.141450
REFERENCE_SECONDS 3.887814,3.871889,4.407105,3.973696,4.816211
MEDIAN_INDEXED 0.1308888660005323
MEDIAN_REFERENCE 3.9736964009989606
SPEEDUP 30.359315673059623
PASS parity all 150 queries
```

This measures indexed versus reference paths on the current live copy; it is not a before/after deployment comparison. A pre-restoration live baseline is unavailable because the live copy already contains the restoration. S7's separate branch synthetic result was 7.21x and is not substituted for this live measurement.

## Publication

GitHub MCP publication status is recorded in the companion `.out` log. Shell `git push` and SSH Git remotes were not used.

Authenticated GitHub MCP publication to stream/2026-12-08-s7-placenta is required for this receipt. MCP commit SHAs are recorded in the companion .out log after publication.
