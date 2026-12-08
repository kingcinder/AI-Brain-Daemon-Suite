# A5 VTA rejected-input preservation — 2026-12-08

## Result

The preservation recorder is implemented in scratch-capable code at `skills/vta-memory/scripts/preserve-rejected-input.py`. It is an integration seam, not a deployed semantic judge hook. VTA-LOG remains **0** until a genuine rejected input is preserved by the live judgment path.

No historical rejected input was inferred or reconstructed. The 11 historical rejection outcomes remain fixture-less. No live file or ledger was written. No scoring, training, checkpoint, tier adoption, signing, or birth action occurred.

## Design

A judgment caller supplies the exact UTF-8 input file and complete judged-record JSON only after `verdict` equals `rejected`. The recorder appends one JSONL record to `WORKSPACE/memory/vta-rejected-inputs.jsonl`. Each row stores the exact decoded text, SHA-256 of its original UTF-8 bytes, SHA-256 of canonical judged-record JSON, prior-row hash, and SHA-256 entry hash over canonical row fields. It verifies the existing chain before append, refuses malformed/tampered rows, flushes and fsyncs the append, and does not rewrite existing rows.

The helper has no live default execution path in this checkout. The S78 receipt establishes `log-reward.sh` has no rejection branch, and `encode-pipeline.sh` skips empty reward detections before calling it. Therefore live deployment must modify the actual judge/drain path on the VM to retain each input through judgment and, immediately after writing each rejected judged record, invoke this recorder with that exact input and that exact record. The writer integration must deploy both this helper and the call site together. Until that wiring exists, the next real rejection will still not be captured. No live deployment was attempted.

## Scratch proof

Scratch directory: `.scratch/vta-rejected-proof` inside this worktree. Synthetic input bytes were the UTF-8 encoding of `  Not a reward: work directive. Ω ` followed by CRLF, then `keep spacing.  ` (no final newline). Synthetic judged record: `{"id":"scratch-rejection-001","verdict":"rejected","timestamp":"2026-12-08T21:00:00Z"}`. Both were explicitly synthetic; neither came from the live ledger or any historical outcome.

Command run from repository root:

```powershell
$scratch=Join-Path (Get-Location) '.scratch/vta-rejected-proof'; New-Item -ItemType Directory -Force -Path $scratch | Out-Null
$input=Join-Path $scratch 'input.txt'; $judge=Join-Path $scratch 'judged.json'; $store=Join-Path $scratch 'vta-rejected-inputs.jsonl'
[IO.File]::WriteAllText($input,"  Not a reward: work directive. Ω `r`nkeep spacing.  ",[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText($judge,'{"id":"scratch-rejection-001","verdict":"rejected","timestamp":"2026-12-08T21:00:00Z"}',[Text.UTF8Encoding]::new($false))
python skills/vta-memory/scripts/preserve-rejected-input.py --input-file $input --judged-record $judge --store $store
python -c "import hashlib,json,pathlib,sys; inp=pathlib.Path(sys.argv[1]).read_bytes(); row=json.loads(pathlib.Path(sys.argv[2]).read_bytes().splitlines()[0]); out=row['input_text'].encode('utf-8'); print('source_sha256='+hashlib.sha256(inp).hexdigest()); print('stored_sha256='+hashlib.sha256(out).hexdigest()); print('byte_equal='+str(inp==out)); print('input_sha256_field_matches='+str(row['input_sha256']==hashlib.sha256(inp).hexdigest())); print('entry_hash='+row['entry_hash'])" $input $store
```

Result: source and stored input SHA-256 both `cf66dd0fd8cb0e486a5d07acbfbee3e1b488f1138805acd6ccc953dfb7fd6282`; byte equality `True`; stored input-hash field matched `True`. Chain entry hash: `8f3add6caa417545a3f6d219d9980d1925818a871a3c0fab5a2a88c341524c3f`.

## S78 evidence

S78 receipt `a5-vta-log-fixture-2026-12-08.md` (published on `stream/2026-12-08-s78-a5-vta`, receipt blob `7de3e7e3e3d0185ca185b76f1fa6d73bbf8ebf20`) established the live judged ledger retained rejection outcomes without input text or stable source IDs. Its fixed ledger SHA-256 is `981c32770577f84b2c29a31eb265a3c9b5231c341539579447bf868b418f45c9`, with 88 rows and 11 rejected outcomes. This work did not reread that ledger. S78 found no semantic rejection branch in `log-reward.sh`; `encode-pipeline.sh` skips signals with no detected reward before calling that writer. Its conclusion left all 11 outcomes fixture-less and VTA-LOG at 0.

## Acceptance status

The A5 acceptance map receives an S92 addendum only; all existing lines remain verbatim. Status is **implemented-in-scratch**. VTA-LOG remains **0** until deployed integration captures a genuine rejected input. This scratch proof does not satisfy the live rejection-with-no-append acceptance bar.
