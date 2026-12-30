# Security

[Repository documentation](docs/README.md)

The repository's security and disclosure guidance is part of its engineering discipline. It complements the [immutable-core contract](core/self-mod/IMMUTABLE.md), [Recovery runbook](RECOVERY.md) and [verification architecture](docs/ADVANCED_SYSTEMS.md#verification--bounded-self-improvement).

## Reporting

Report suspected credential exposure or gate bypasses to the repository
owner directly. Do not open a public issue containing a secret value, and
never paste a credential into a commit, issue, PR, or CI log.

## Known historical exposure — owner action required

A proxy credential in userinfo URL form was committed in two systemd tunnel
units on 2026-12-04 and scrubbed from HEAD on 2026-12-12. Scrubbing HEAD
does not remove it from git history: every clone can still extract it, so it
must be treated as compromised regardless of what HEAD contains. The value
is deliberately not reproduced here.

Owner-only remediation, in order:

1. **Rotate the credential at the provider** and update the out-of-repo
   `proxy.env` (mode 0600) on the deployment host. This is the only step
   that actually closes the exposure; rotation status cannot be verified
   from this repo.
2. Confirm GitHub secret scanning + push protection are enabled for this
   repository (Settings → Code security). CI now runs gitleaks on the HEAD
   tree in both workflows, but push protection stops a secret before it
   lands and is a repository setting, not something this repo can set.
3. History rewrite (e.g. git filter-repo) is optional cosmetic cleanup
   *after* rotation. It invalidates the archive tags and every existing
   clone, so it is not worth doing for an already-rotated credential.

## Gates in this repo

- Both CI workflows run a pinned, checksum-verified gitleaks scan of the
  HEAD tree with `--redact` (`.gitleaks.toml` holds the narrow allowlists).
- Actions are pinned to full commit SHAs; Dependabot proposes bumps.
- Checkouts use `persist-credentials: false`; workflow permissions are
  `contents: read`.
- `core/self-mod/immutable-paths.list` (mirrored in
  `core/runtime/contract.py` and `core/runtime/self_mod/tiers.py`) is the
  set of paths automated self-modification must never target, including
  `.github/*`, `bin/*`, `scripts/*`, the root daemon/kernel/installer, and
  the verification/self-mod-runner entry points.
