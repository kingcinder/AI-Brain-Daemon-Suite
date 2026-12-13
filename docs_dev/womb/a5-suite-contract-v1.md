# A5 suite JSON contract v1

Tooling contract for `skills/womb-memory/scripts/a5_score.py`. This is a schema/interface specification, not a suite bundle or evidence. Owner suite IDs, floors, cases, and actual values must come from the authoritative A5 instrument owner.

## Organ suites file

UTF-8 JSON object with exactly these top-level fields:

```json
{
  "schema_version": 1,
  "suites": [
    {
      "organ": "<unique organ id>",
      "suite_version": "<owner version>",
      "floor": 0.0,
      "examples": [
        {"id": "<globally unique case id>", "prompt": "<input text>", "expected": "<target text>"}
      ]
    }
  ]
}
```

There must be exactly 20 unique organ entries. Every suite needs a nonblank version, finite numeric floor, and at least one case. Case IDs must be unique across the bundle. Prompt and expected text must be nonblank strings.

Metric is equal weighting per target token: tokenize prompt and expected text without special tokens, run the pinned CPU checkpoint on concatenated IDs, and average target-token log probabilities. Higher is better. No truncation or padding is applied. Empty encodings and non-finite outputs refuse the run. A score is a measurement only; the runner does not claim floor passage, independent review, or certification.

## Tier-eligibility manifest

UTF-8 JSON object with:

```json
{
  "tier_eligible_tokens": 1,
  "checkpoint_sha256": "<lowercase SHA-256>",
  "tokenizer_sha256": "<lowercase SHA-256 measured by runner>",
  "organ_suites_sha256": "<lowercase SHA-256 of exact suite file bytes>"
}
```

`tier_eligible_tokens` must be a positive integer. This field reports eligibility of the evaluated checkpoint's training inputs; it does not classify held-out suite examples as training-eligible. Hash fields bind the eligibility authorization to exact input bytes; checkpoint hash is also supplied independently on the CLI. The tokenizer hash is always computed by the runner and compared, never accepted as a CLI value.

## Output

Output is written only after all inputs validate and all 20 scores are finite. It uses DRAFT2's `per_organ_measurements` entry shape (`score`, `suite_version`, `evidence_hash`), binds checkpoint/tokenizer/suite/eligibility hashes, and sets `signed_by`, `signed_at`, and `verified_by` to null. Evidence hashes cover each suite's per-case token counts and mean log probabilities. The output is not a signed certificate.

CLI:

```text
python skills/womb-memory/scripts/a5_score.py --checkpoint F0.pt --checkpoint-sha256 <sha256> --tokenizer tokenizer.json --organ-suites organ-suites.json --tier-eligibility tier-eligibility.json --output a5-scores.json
```

Add `--dry-run` to list missing, malformed, or mismatched inputs without scoring or writing an artifact.

