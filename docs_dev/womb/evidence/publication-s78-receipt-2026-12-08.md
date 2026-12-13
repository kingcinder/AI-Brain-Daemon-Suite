# S78 publication receipt — 2026-12-08

## Receipt publication

- Remote base: `53abdf247d56c885f13be141faa63e36cde1c53e`, freshly read from `stream/2026-12-08-s3-a5-runner`. Chosen because it carries the A5 drivers and receipts cited by this receipt.
- Main head at publication start: `53abdf247d56c885f13be141faa63e36cde1c53e`.
- Final head after receipt publication: `b5f58e590dc26c2695496d38b0210a6dd6f2421b`.
- Fetch-back blob SHA: `7de3e7e3e3d0185ca185b76f1fa6d73bbf8ebf20`.
- Verification: fetched receipt content matches the local file after LF normalization.
- Guard: MCP created the branch from the remote base SHA, then created blob, tree, and commit. Ref updates used `force=false` with the freshly read expected head.
- Trail detail: first commit `ab5af822526ca676ec5127d1a05a6ac650cf8f48` had one extra trailing LF. Follow-up commit `b5f58e590dc26c2695496d38b0210a6dd6f2421b` corrected it without rewriting history.

## Acceptance map

The A5–A6 row in `docs_dev/womb/evidence/t1-t21-acceptance-map.md` already states VTA-LOG remains 0 because the owner rejection fixture is absent. No map edit was needed.

## Remaining gap

The exact rejected input is still absent. VTA-LOG remains 0; rejection-with-no-append is not replayable. No fixture or replay was made, and no live state was written.