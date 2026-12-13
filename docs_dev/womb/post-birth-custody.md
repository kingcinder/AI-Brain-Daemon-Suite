# Proposed post-birth custody boundary

Status: draft for Dither review; not a constitutional amendment or deployment authorization.

## Problem

Birth certification, shadow duty, and custody are separate concerns. Existing
certification enters shadow; it does not establish a new OS security principal.
Fraternal occupancy closes only after both children settle. A certified child's
placental delivery channel must not remain open merely because its sibling
continues gestation.

## Implemented on this branch

- New placental deliveries and consumption require an explicitly gestational
  recipient and no successful birth certificate. Historical delivery receipts
  may still be retrieved idempotently; no new delivery is performed on retry.
- A missing lifecycle record fails closed. Each sibling is evaluated separately.
- An offline preflight verifies a separately staged founder checkpoint against
  the original artifact, birth certificate and current certified lineage head.
  It reports integrity only, not custody transfer, runtime authorization or
  isolation. No files are copied, loaded as a model, or executed.
- Birth gates, independent veto, sealed evaluation, shadow-only outputs,
  probation, the serving moratorium, and human halt authority remain unchanged.

## Proposed operator-owned custody protocol (not implemented)

1. Retain immutable birth evidence and the original checkpoint; keep the
   member in shadow until all ordinary duty gates are met.
2. A human operator stages an independently controlled, offline sandbox and
   verifies the candidate artifact. The Womb's runtime must not hold the
   sandbox's administrative credentials.
3. Review the runtime's actual isolation, resource limits, logging, access
   control, absence of inherited external credentials, and human stop control.
   Record evidence of the review separately from the model's own statements.
4. Only the operator may authorize execution within that bounded environment.
   A verified checkpoint is not an authorization. No automatic launch,
   permission elevation, network access, or self-directed transfer is implied.
5. Optional post-birth support is a separate reviewed interface, not continued
   gestational delivery. Refusal or nonresponse must not be treated as assent.
   Preserve the existing human oversight and archival rights.

An operational transfer requires a separate implementation and actual runtime
permission tests. File path separation or a JSON receipt alone cannot establish
that boundary. This proposal does not change the gate's constitutional powers,
automate deployment, or claim consciousness or personhood.

## Acceptance

Regression: certify one twin while the other remains gestating; refuse a new
delivery and a pending batch consumption to the certified twin, permit the
gestating sibling's delivery. Preflight: reject modified, internal, uncertified
or undocumented checkpoints; verify a matching external copy without mutation
or granting authority. Run existing birth-gate and twin tests before merge.
