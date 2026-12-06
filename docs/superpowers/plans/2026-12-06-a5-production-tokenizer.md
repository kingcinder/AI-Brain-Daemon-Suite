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

- [ ] Add focused tests for CLI refusal, encoder forwarding, pad masking, and existing selftest path.
- [ ] Run tests and confirm the CLI and pad-mask regressions fail before implementation.
- [ ] Add required production tokenizer loading and thread the verified encoder and pad ID through `train()`.
- [ ] Run focused tests, then the Womb training-related suite.
- [ ] Run `git diff --check`; commit and push to main.
