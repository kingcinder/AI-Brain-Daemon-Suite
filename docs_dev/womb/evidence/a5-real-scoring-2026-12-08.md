# A5 real-scoring attempt — 2026-12-08

## Result

Real scoring is blocked. This stream produced no suite bundle, no score artifact, and no certificate entry. Juno's live state supplied with this task reports 20/20 suites defined, 0/20 measured scores, 0 tier-eligible tokens, no evaluated F0 checkpoint, and an unsigned DRAFT2 certificate. The live suite definitions could not be read from this host, so the organ IDs and floors in that report cannot be independently enumerated here.

## Suite bundle provenance

- Expected authority: `juno:~/workspace/a5-production/organ-suites.json` (`/home/juno/workspace/a5-production/organ-suites.json`).
- Read attempt: `ssh.exe -o BatchMode=yes -o ConnectTimeout=8 juno 'cd ~/workspace/a5-production && sha256sum organ-suites.json && cat organ-suites.json'`.
- Result: exit 1; `bash: line 1: cd: /home/juno/workspace/a5-production: No such file or directory`.
- Follow-up: SSH identified `/home/juno` as home; `find "$HOME" -maxdepth 5 -name organ-suites.json -type f` found no file. No remote file was read or written.
- Source SHA-256: unavailable; the file could not be read.
- Values taken from source: none. No organ IDs, `suite_version`, or floors were copied.
- Missing owner input: authoritative definitions were inaccessible. The supplied live summary reports 20 suites at v1.0.0 and floor distribution, but does not enumerate organ IDs and is not the source file. No IDs or floors were inferred from it.
- Cases: no owner prompt/expected cases were available. No cases were invented. No partial bundle was written because even its organ IDs and floor values could not be sourced.
- Local D3 package evidence says its `lineage-measurements.json` contains package inventories, no per-organ score fields, and no approved per-organ suite runner. See `a5-input-availability-and-route-2026-12-06.json` (`lineage_measurement_source.per_organ_score_fields_present: false`, `included_approved_per_organ_suite_runner: false`).

## Inputs and dry-run

Tokenizer exists outside the checkout at `C:/Users/cody/Documents/The Biometronic Harness/feedstock-staging/a5-production-tokenizer-2026-12-05/verified-run/founding-tokenizer.json`, 934,105 bytes, SHA-256 `848196f8e6417e8337db36b9ce63772297261662c929d1a6ae19c539935b51b3`. The scorer read and hashed this file during dry-run; no tokenizer hash was supplied as a trusted CLI value.

No evaluated F0 checkpoint exists in this checkout. The staged file `C:/Users/cody/Documents/The Biometronic Harness/feedstock-staging/a5-offline-seed-preflight/f0-untrained-prequalification.pt` is 54,422,378 bytes, SHA-256 `4df8d0db35c1373453a5b6b762b68fdc16a3f5a41d3618bf23bad8d1115d1fd1`; its inventory labels it `untrained_offline_seed_not_a_founder`. It was not passed to the scorer.

The training inventory reports 9,128,680 candidate tokens, all `unreviewed_candidate`, and `tier_eligible_tokens_established: 0`. No positive eligibility manifest can be sourced, so none was written. Input inventory: `a5-training-input-inventory-2026-12-06.json`.

Dry-run command:

```text
python.exe skills/womb-memory/scripts/a5_score.py --checkpoint F0.pt --tokenizer C:/Users/cody/Documents/The Biometronic Harness/feedstock-staging/a5-production-tokenizer-2026-12-05/verified-run/founding-tokenizer.json --organ-suites organ-suites.json --tier-eligibility tier-eligibility.json --output a5-scores.json --dry-run
```

Complete stdout:

```text
checkpoint: missing file
organ_suites: missing file
tier_eligibility_manifest: missing file
checkpoint_sha256: missing or malformed expected hash
```

Exit code: `2`.

## Per-organ disposition

| Organ disposition | Count | Reason |
| --- | ---: | --- |
| Measured | 0/20 | No scoring inputs passed validation; no runner output exists. |
| Blocked | 20/20, organ IDs unavailable | Authoritative live definitions could not be retrieved; no evaluated F0; no positive eligibility manifest. |
| Unmeasured | 20/20 | No per-organ score was produced. This is not a floor failure or a score of zero. |

The 20-organ count is from the supplied Juno live-state record. Individual organ names cannot be honestly listed without the authoritative file.

## Run and artifact status

- Runner `--dry-run`: completed; refusal output is recorded above.
- Real scoring command: **UNRUN**. No evaluated F0 exists; the task says to stop the scoring attempt there. The dry-run is the only scorer invocation.
- Score artifact: absent. `a5-scores.json` was not created.
- Tier-eligibility manifest: absent. No positive token count was fabricated.
- Independent score replay, DRAFT2 certificate validation/signing, and A6 freeze: **UNRUN**; these require measured output and remain outside this stream's authorized scope.
- Training, corpus acquisition, and birth-gate actions: **UNRUN** and out of scope.
- MCP publication: the receipt and A5 acceptance-map update are published on `stream/2026-12-08-s3-a5-runner` through authenticated GitHub MCP.

## Exact unblock list

1. Restore read access to the authoritative `juno:~/workspace/a5-production/organ-suites.json` from this stream's SSH route; preserve its exact bytes and hash.
2. Obtain owner-supplied nonempty prompt/expected cases and all 20 organ IDs, versions, and floors in the documented contract shape. The live definitions alone may not contain cases.
3. Produce an evaluated F0 checkpoint through the separately authorized training process; do not substitute the untrained seed.
4. Establish positive tier-eligible token volume in an authoritative manifest bound to the evaluated checkpoint, runtime-measured tokenizer, and exact suite-bundle bytes.
5. Rerun `--dry-run`; invoke real scoring only after all inputs validate. Then obtain separate independent review and authorized A5/A6 decisions.

No S3 survey or S3 completion receipt was overwritten. No signature or score was created.

