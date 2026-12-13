# A5 suite JSON contract v2

Tooling contract for `skills/womb-memory/scripts/a5_score.py`. This schema carries the owner's operational checks without converting them into text cases.

## Organ suites file

UTF-8 JSON object with exactly these top-level fields:

```json
{
  "schema_version": 2,
  "suites": [
    {
      "organ": "<unique owner organ id>",
      "suite_version": "<owner suite version>",
      "floor": 0.0,
      "checks": [
        {
          "id": "<owner check id>",
          "instrument": "<verbatim owner instrument>",
          "bar": "<verbatim owner bar>",
          "measures": "<verbatim owner measure>",
          "status": "<verbatim owner status>"
        }
      ]
    }
  ]
}
```

There must be exactly 20 unique organs. `suite_version`, `floor` (`f0_floor` in the owner source), and every check object are copied verbatim from the authoritative owner package. Every suite has at least one check. Check IDs are unique within each organ. Shared owner IDs such as `MOD-PROBE` may recur across organs. Checks have exactly `id`, `instrument`, `bar`, `measures`, and `status`; do not add prompts, expected text, or derived cases.

## Measurement

For each organ, `score = (checks passed) / (checks in battery)`. Each check is binary: 1 only when the named instrument runs and its own output provides observable evidence that the named bar holds; otherwise 0. A check that is not runnable at scoring time scores 0 and remains in the denominator. Floors are the owner's floors. A score is a measurement only; the runner does not claim floor passage, independent review, or certification.

`MOD-PROBE` is part of every battery. No score can be recorded until an evaluated checkpoint exists and its SHA-256 is verified and bound to the run. The untrained F0 prequalification seed is not an evaluated checkpoint. The runner refuses that known seed hash.

## Tier-eligibility manifest

UTF-8 JSON object with exactly:

```json
{
  "tier_eligible_tokens": 1,
  "checkpoint_sha256": "<lowercase SHA-256>",
  "tokenizer_sha256": "<lowercase SHA-256>",
  "organ_suites_sha256": "<lowercase SHA-256 of exact suite bytes>"
}
```

`tier_eligible_tokens` must be a positive integer. The tokenizer hash remains required as provenance because the evaluated checkpoint and eligibility authorization are pinned to that tokenizer. It is not an input to the battery-fraction calculation and never affects check outcomes. The checkpoint hash is supplied independently on the CLI and must match both the file and manifest. The suite hash binds the exact owner check definitions.

## Output

Output is written only after every input validates and all 20 scores are finite. It uses DRAFT2's `per_organ_measurements` entry shape (`score`, `suite_version`, `evidence_hash`), binds checkpoint/tokenizer/suite/eligibility hashes, and sets `signed_by`, `signed_at`, and `verified_by` to null. The output also carries `per_check_evidence`, keyed by organ. Each `evidence_hash` covers every check's binary outcome plus execution disposition, command/output evidence, observed bar text, and the owner's bar. The embedded evidence permits check-by-check replay. It is not a signed certificate.

CLI keeps the v1 shape. `--contract-version` accepts only `2`; v1 is refused because it measures a different quantity. `--dry-run` lists missing, malformed, or mismatched inputs and never scores or writes an artifact.

```text
python skills/womb-memory/scripts/a5_score.py --contract-version 2 --checkpoint F0.pt --checkpoint-sha256 <sha256> --tokenizer tokenizer.json --organ-suites organ-suites-v2.json --tier-eligibility tier-eligibility.json --output a5-scores.json
```
