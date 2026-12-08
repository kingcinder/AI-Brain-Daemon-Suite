# Placenta suite-count discrepancy — 2026-12-08

## Base verification

Branch ref: `stream/2026-12-08-s7-placenta`. The three files were fetched by GitHub MCP with base64 encoding and compared to local bytes after CRLF-to-LF normalization. Every normalized diff is empty; normalized character positions do not differ. Raw SHA-256 and tails also match:

| File | Local/remote raw SHA-256 | Tail bytes (hex) | Result |
| --- | --- | --- | --- |
| `placenta-index-regression-2026-12-06.json` | `c7458d599207d8d8174fe137533808c85b9af72b4bd5930908cd530ef9e0b9a8` | `74-22-3A-20-66-61-6C-73-65-0A-7D-0A` | Identical bytes; no changed character |
| `placenta-live-verification-2026-12-08.md` | `738a1c87f81dd4ae67843fe19566f05a8483c73c9fb0088ad516a05f51d654b3` | `2D-73-63-72-61-74-63-68-5C-60-2E-0A` | Identical bytes; no changed character |
| `placenta-sealedindex-live-verify-2026-12-08.md` | `e05cc92656be687a31e6e853b8004beba8d5d6eb4ee1c4f212134b466fc3cd5e` | `62-6C-69-63-61-74-69-6F-6E-2E-0D-0A` | Identical bytes; no changed character |

Full normalized diff for each file: empty. The suspected newline and one-character discrepancies are not present in the current local copies. The live SHA was read with `ssh juno` and matched: `5cf46619f769e2c2721ad6fa2c62bdf6204aca0900100ddde23d6f66fd64d5d4`.

## Reproductions

Clean archive command for the named commit:

```powershell
$tree='C:\Users\cody\codex-launch\r2\s58-counts\commit-b2a7a84'
New-Item -ItemType Directory -Force -Path $tree | Out-Null
git archive b2a7a84348a83173fa8a94443ae9d9ce6ffb3790 | tar -x -C $tree
python -m pytest --basetemp (Join-Path 'C:\Users\cody\codex-launch\r2\s58-counts' 'base-exact') -q (Join-Path $tree 'skills/womb-memory/tests')
```

Output:

```text
268 passed, 6 skipped in 21.81s
```

The JSON command, run from the extracted commit directory:

```powershell
python -m pytest --basetemp C:\Users\cody\codex-launch\r2\s58-counts\exact-command -q skills/womb-memory/tests
```

Output:

```text
268 passed, 6 skipped in 20.68s
```

Current HEAD `fdbcf3dabeb97ee8ba0eeea75d05ca9e7d5b82` was archived to `C:\Users\cody\codex-launch\r2\s58-counts\current-fdbcf3` and run with:

```powershell
python -m pytest --basetemp C:\Users\cody\codex-launch\r2\s58-counts\current-run -q C:\Users\cody\codex-launch\r2\s58-counts\current-fdbcf3\skills\womb-memory\tests
```

Output:

```text
292 passed, 6 skipped in 21.62s
```

All trees and basetemps are outside the worktree. No test source was changed.

## Test-by-test discrepancy

The two runs against commit `b2a7a84348a83173fa8a94443ae9d9ce6ffb3790` produced identical outcomes. There are no differing test identities between those reproductions. The JSON claims 262 passed / 4 skipped (266 outcomes); both reproduced runs report 268 passed / 6 skipped (274 outcomes), an eight-outcome collection-total gap. The JSON contains no per-test output, collected-test list, pytest version, or run artifact from which eight names or their outcomes can be recovered. Therefore the eight test identities and pass/skip/not-collected reasons cannot be named honestly. No selector or environment cause is evidenced.

## Finding and implication

The 262/4 entry is a recording error relative to its named commit and stated command/environment: two direct clean-scratch runs produced 268/6. The particular original cause is unknown; do not assign a fabricated selector, torch condition, or test list. The current 292/6 result is independently reproduced from current HEAD and remains a separate current-tree result. The 8-outcome historical discrepancy does not explain or invalidate 292/6.

No birth step, live write, ledger write, replica write, or live test run occurred.
