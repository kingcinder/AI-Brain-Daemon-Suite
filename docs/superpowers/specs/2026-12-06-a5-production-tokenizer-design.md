> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Design for the implemented tokenizer change; see the companion plan's banner. Present-tense 'current CLI silently uses fixture hash encoding' no longer describes the tree. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# A5 production-tokenizer training design

## Intent

Make production foundation training consume the hash-pinned founding byte-level BPE tokenizer. The current CLI silently uses fixture hash encoding, so a checkpoint trained by it would not meet the pinned-tokenizer contract.

## Goals and constraints

- Require a tokenizer file for real CLI training and validate it through the existing `womb_alphabet` contract.
- Use its encoder and pad ID for batches and exclude padded targets from language loss.
- Keep the tiny `--selftest` isolated on fixture encoding.
- Do not issue an A5 certificate or claim per-organ qualification; this patch supplies neither the missing held-out suites nor their acceptance rules.
- Keep corpus text and sealed items in their current private stores.

## Approaches

- Add a required tokenizer argument to the existing trainer and reuse its verifier and encoder. This is the chosen approach: it fixes the faulty path with few changes.
- Replace the training pipeline with a new production runner. Rejected because the existing runner already owns training and its encoder hook.
- Keep hash encoding and correct only its documentation. Rejected because it would still produce a checkpoint outside the tokenizer contract.

## Design

The non-selftest CLI accepts `--tokenizer`, loads the F0 config, validates the tokenizer against `tokenizer_sha256`, byte-level BPE, 32,768-entry vocabulary, and `pad_token`, then passes the verified encoder and pad ID through `train()` into batch encoding and loss masking. Direct fixture callers retain the current default behavior. Focused tests cover CLI refusal without the tokenizer, production encoder use, and padding-mask loss behavior.

## Acceptance

The production CLI refuses missing or mismatched tokenizer inputs before training; valid inputs reach the verified encoder; pad tokens contribute no loss; fixture selftest remains green; no certificate or organ score is generated.
