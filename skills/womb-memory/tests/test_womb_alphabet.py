import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_alphabet


ORGANS = ("acc-error-memory", "amygdala-memory")
ALPHABET = "a" * 64
TOKENIZER = "b" * 64
FLOW_MAP = "c" * 64
CHECKPOINT = "d" * 64
EVIDENCE = "e" * 64
BARS = {"version": 2, "sha256": "f" * 64}


def certificate():
    return {
        "scope": "lineage",
        "signed_by": "atlas-gate",
        "signed_at": "2026-12-05T00:00:00Z",
        "verified_by": "independent-verifier",
        "builder": "codex",
        "evaluated_checkpoint_hash": CHECKPOINT,
        "alphabet_hash": ALPHABET,
        "tokenizer_sha256": TOKENIZER,
        "child_flow_map_hash": FLOW_MAP,
        "bar_registry": BARS,
        "per_organ_measurements": {
            name: {"score": 0.75, "suite_version": "heldout-v1",
                   "evidence_hash": EVIDENCE}
            for name in ORGANS
        },
    }


def validate(value):
    womb_alphabet.validate_certificate(
        ALPHABET, TOKENIZER, FLOW_MAP, ORGANS, value, evaluated_bars=BARS
    )


def test_certificate_requires_sha256_evidence_for_each_organ():
    validate(certificate())
    for bad_hash in ("short", "g" * 64, ""):
        value = certificate()
        value["per_organ_measurements"][ORGANS[0]]["evidence_hash"] = bad_hash
        with pytest.raises(ValueError, match="founder_independent_organ_measurements_required"):
            validate(value)


def test_certificate_requires_nonblank_suite_version_and_valid_checkpoint_hash():
    for path, invalid in (
        (("per_organ_measurements", ORGANS[0], "suite_version"), "  "),
        (("evaluated_checkpoint_hash",), "z" * 64),
    ):
        value = certificate()
        target = value
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = invalid
        with pytest.raises(ValueError, match="founder_independent_organ_measurements_required"):
            validate(value)


def test_certificate_requires_exact_organ_measurement_set():
    value = certificate()
    value["per_organ_measurements"].pop(ORGANS[0])
    with pytest.raises(ValueError, match="founder_independent_organ_measurements_required"):
        validate(value)
