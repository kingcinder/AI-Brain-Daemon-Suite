# A5 owner live-read verification — 2026-12-08

## Result

**Live-read gap closed.** A fresh read through `juno-admin` found the authoritative owner package at `/home/hatch/workspace/a5-production/organ-suites.json`. VM-side SHA-256 is `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961`; size is 66,007 bytes. Both match the expected identity recorded by S50. No A5 scoring was performed; all 20 organs remain unmeasured.

## Route probes

Commands were run separately. Both passed:

```text
ssh juno-admin id
uid=0(root) gid=0(root) groups=0(root)

ssh juno-admin hostname
htch-runtime
```

## Source location and VM evidence

The first candidate existed and matched expected hash, so no search for other candidates was needed. Exact path read: `/home/hatch/workspace/a5-production/organ-suites.json`.

Commands and verbatim output:

```text
ssh juno-admin test -f /home/hatch/workspace/a5-production/organ-suites.json
exit status: 0

ssh juno-admin sha256sum /home/hatch/workspace/a5-production/organ-suites.json
92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961  /home/hatch/workspace/a5-production/organ-suites.json

ssh juno-admin wc -c /home/hatch/workspace/a5-production/organ-suites.json
66007 /home/hatch/workspace/a5-production/organ-suites.json
```

## Streamed copy and content comparison

Binary stream command on codypc:

```text
cmd /c "ssh juno-admin cat /home/hatch/workspace/a5-production/organ-suites.json > \"C:/Users/cody/AppData/Local/Temp/s60-a5-live-read-organ-suites.bin\""
```

Local received-copy measurements:

```text
Get-FileHash -Algorithm SHA256 -LiteralPath C:/Users/cody/AppData/Local/Temp/s60-a5-live-read-organ-suites.bin
SHA256  92EF377EDF409E832723E73CED89AC08AD0F128AF1E5207003FA6631E42D5961

(Get-Item -LiteralPath C:/Users/cody/AppData/Local/Temp/s60-a5-live-read-organ-suites.bin).Length
66007
```

Streamed hash equals VM-side hash; no transport conversion occurred. The streamed package parses as version `1.0.0`, 20 organs, 92 checks. Compared each organ ID, suite version, floor, and ordered check fields (`id`, `instrument`, `bar`, `measures`, `status`) to the v2 bundle fetched from the published S3 branch. Owner `suite_version` and `f0_floor` map to v2 `suite_version` and `floor`. Difference count: **0**.

| Comparison | Left value | Right value | Byte exact | LF-normalized |
| --- | --- | --- | --- | --- |
| Live VM bytes vs expected identity | SHA-256 `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961` | expected SHA-256 `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961` | match | match |
| Live stream vs local owner copy `C:/Users/cody/codex-launch/r2/organ-suites.json` | 66,007 bytes; SHA-256 `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961` | 66,007 bytes; SHA-256 `92ef377edf409e832723e73ced89ac08ad0f128af1e5207003fa6631e42d5961` | match | match |

For expected identity, byte-exact and LF-normalized comparisons are established by the exact SHA-256 match. For the local copy, explicit byte-array equality and explicit LF-normalized string equality both returned `True`.

## Acceptance-map baseline

This branch starts at main commit `d1344fa53778093508641172ef634900460b3c7b`. The A5 row was fetched by GitHub MCP from published branch `stream/2026-12-08-s3-a5-runner` and carried forward: “A5 implementation verified; measurement remains input-gated and unmeasured at 0/20. A6 remains open.” This update adds fresh live source verification while preserving the unmeasured status and open A6 dependencies.

## Scope

Read-only live endpoint access only. No live writes, scoring, score artifact, seed scoring, training, corpus acquisition, tokenizer retraining, signing, certificate, gate approval, or ledger/replica write occurred.
