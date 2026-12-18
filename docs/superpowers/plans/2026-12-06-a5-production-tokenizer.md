> **⚠️ SUPERSEDED / HISTORICAL — do not follow as current instructions (banner added 2026-12-13, fix crew F9).** Implemented plan (tokenizer end-state verified in code by inspector P8); cited commit SHAs are unverifiable in this 2-commit clone. Current tree verified 2026-12-13: 22 skill dirs under `skills/` (608 skill files, 213 skill `.sh`; 374 `.sh` / 201 `.py` tree-wide excl. `.git`), 63 `tests/test_*.sh`, capability manifests 20/22 (missing: `immune-system-memory`, `mnemonic-membrane`), `memory/` 59 files in-tree. Counts/paths/status below are as of this document's date and are superseded where they conflict. Body below is preserved as dated evidence and was not rewritten.

# A5 Production Tokenizer Training Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make real F0 training use the hash-pinned production tokenizer and mask its pad ID in loss computation.

**Architecture:** Reuse `womb_alphabet.verified_encoding()` from the existing trainer CLI, pass its encoder and pad ID through batch creation and training, and leave fixture selftest unchanged.

**Tech Stack:** Python 3, PyTorch, tokenizers.

**Spec:** `docs/superpowers/specs/2026-12-06-a5-production-tokenizer-design.md`

## Global Constraints

- Production F0 uses the verified 32,768-entry byte-level BPE tokenizer.
- Its hash must match the config pin; padding is excluded from token loss.
- Fixture encoding remains limited to `--selftest` and direct fixture tests.
- This patch cannot issue A5 certification or substitute for missing per-organ suites.
- Do not persist private corpus text or sealed evaluation inputs.

## Review Focus

- Missing tokenizer on production invocation must fail before training.
- Wrong tokenizer bytes must fail the existing hash check.
- Padding ID must not affect the loss denominator or numerator.
- Fixture selftest must retain its existing behavior.
- Corpus contents and held-out items must not enter receipts.

---

### Task 1: Bind production tokenizer into foundation training

**Files:**
- Modify: `skills/womb-memory/scripts/train-foundation.py`
- Test: `skills/womb-memory/tests/test_womb_training.py`

**Interfaces:**
- Consumes: `womb_alphabet.verified_encoding(path, config) -> (encode, pad_id)`.
- Produces: CLI `--tokenizer`; `train(..., encode=None, pad_id=None)`; padded-target masking in `language_loss`.

- [x] Add focused tests for CLI refusal, encoder forwarding, pad masking, and existing selftest path.
- [ ] Run tests and confirm the CLI and pad-mask regressions fail before implementation. Baseline-red output was not captured; do not claim it.
- [x] Add required production tokenizer loading and thread the verified encoder and pad ID through `train()`.
- [x] Run focused tests, then the Womb training-related suite. Focused A5 tests: 5 passed; full Womb suite: 250 passed, 6 explicit platform/data skips.
- [x] Run `git diff --check`; commit and push to main (`aee571f` trainer fix; `b78c6b6` Windows birth-gate portability regression fix).

Implementation note: production calls now require `--tokenizer`, verify its configured hash through `womb_alphabet.verified_encoding()`, and pass the resulting encoder and pad ID into training. Direct full-vocabulary `train()` calls refuse fixture encoding. The Windows birth-run harness rejects the WSL launcher, selects real GNU Bash, and converts paths for MSYS/native-Python execution. No production training or certificate was issued: the admitted data remains candidate-tier and A5 per-organ suites and acceptance rules are absent.
