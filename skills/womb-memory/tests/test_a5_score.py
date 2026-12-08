"""Synthetic-only fixtures for A5 scoring-runner plumbing; never evidence."""
import json
import sys
from pathlib import Path

import pytest
import torch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import a5_score


def write_fixture(tmp_path):
    checkpoint = tmp_path / "synthetic-checkpoint.pt"
    checkpoint.write_bytes(b"synthetic checkpoint fixture")
    tokenizer = tmp_path / "synthetic-tokenizer.json"
    tokenizer.write_text('{"synthetic_fixture":true}', encoding="utf-8")
    suites = tmp_path / "synthetic-suites.json"
    rows = [{"organ": f"organ-{i}", "suite_version": "synthetic-v1", "floor": -5.0,
             "examples": [{"id": f"synthetic-case-{i}", "prompt": "synthetic prompt",
                           "expected": "synthetic expected"}]} for i in range(20)]
    suites.write_text(json.dumps({"schema_version": 1, "suites": rows}), encoding="utf-8")
    suite_hash = a5_score.file_hash(suites)
    eligibility = tmp_path / "synthetic-eligibility.json"
    eligibility.write_text(json.dumps({"tier_eligible_tokens": 20,
        "eligible_example_ids": [f"synthetic-case-{i}" for i in range(20)],
        "checkpoint_sha256": a5_score.file_hash(checkpoint),
        "tokenizer_sha256": a5_score.file_hash(tokenizer), "organ_suites_sha256": suite_hash}), encoding="utf-8")
    return {"checkpoint": checkpoint, "checkpoint_sha256": a5_score.file_hash(checkpoint),
            "tokenizer": tokenizer, "suites_path": suites, "eligibility_path": eligibility}


def test_missing_checkpoint_refused_and_dry_run_names_input(tmp_path):
    args = write_fixture(tmp_path)
    args["checkpoint"] = tmp_path / "absent.pt"
    assert any("checkpoint: missing file" in item for item in a5_score.dry_run(**args))
    with pytest.raises(ValueError, match="checkpoint: missing file"):
        a5_score.score(**args)


def test_hash_mismatch_refused(tmp_path):
    args = write_fixture(tmp_path)
    args["checkpoint_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="checkpoint_sha256: hash mismatch"):
        a5_score.score(**args)


def test_refusal_does_not_write_scores_file(tmp_path, capsys):
    args = write_fixture(tmp_path)
    output = tmp_path / "scores.json"
    argv = ["--checkpoint", str(args["checkpoint"]), "--checkpoint-sha256", "0" * 64,
            "--tokenizer", str(args["tokenizer"]), "--organ-suites", str(args["suites_path"]),
            "--tier-eligibility", str(args["eligibility_path"]), "--output", str(output)]
    assert a5_score.main(argv) == 2
    assert not output.exists()
    assert "hash mismatch" in capsys.readouterr().err


def test_dry_run_reports_every_missing_input(capsys):
    assert a5_score.main(["--dry-run"]) == 2
    output = capsys.readouterr().out
    for name in ("checkpoint", "tokenizer", "organ_suites", "tier_eligibility_manifest", "checkpoint_sha256"):
        assert name in output


def test_null_score_refused(tmp_path, monkeypatch):
    args = write_fixture(tmp_path)
    monkeypatch.setattr(a5_score.torch if hasattr(a5_score, "torch") else torch, "load",
                        lambda *a, **k: {"config": {"tokenizer_sha256": a5_score.file_hash(args["tokenizer"])}, "state_dict": {}})
    class Encoded:
        ids = [1]
    class Tokenizer:
        def encode(self, *a, **k): return Encoded()
    class FakeModel:
        def eval(self): return self
        def load_state_dict(self, *a, **k): pass
        def __call__(self, ids): return torch.full((1, 2, 2), float("nan"))
    monkeypatch.setattr("womb_alphabet.load_tokenizer", lambda *a: (Tokenizer(), 0), raising=False)
    monkeypatch.setattr("womb_blocks.build_model", lambda *a: FakeModel(), raising=False)
    with pytest.raises(ValueError, match="non-finite score"):
        a5_score.score(**args)


def test_null_score_does_not_write_artifact(tmp_path, monkeypatch, capsys):
    args = write_fixture(tmp_path)
    monkeypatch.setattr(torch, "load", lambda *a, **k: {
        "config": {"tokenizer_sha256": a5_score.file_hash(args["tokenizer"])}, "state_dict": {}})
    class Encoded:
        ids = [1]
    class Tokenizer:
        def encode(self, *a, **k): return Encoded()
    class FakeModel:
        def eval(self): return self
        def load_state_dict(self, *a, **k): pass
        def __call__(self, ids): return torch.full((1, 2, 2), float("nan"))
    monkeypatch.setattr("womb_alphabet.load_tokenizer", lambda *a: (Tokenizer(), 0), raising=False)
    monkeypatch.setattr("womb_blocks.build_model", lambda *a: FakeModel(), raising=False)
    output = tmp_path / "null-score.json"
    argv = ["--checkpoint", str(args["checkpoint"]), "--checkpoint-sha256", args["checkpoint_sha256"],
            "--tokenizer", str(args["tokenizer"]), "--organ-suites", str(args["suites_path"]),
            "--tier-eligibility", str(args["eligibility_path"]), "--output", str(output)]
    assert a5_score.main(argv) == 2
    assert not output.exists()
    assert "non-finite score" in capsys.readouterr().err


def test_synthetic_fixture_happy_path_emits_unsigned_draft_shape(tmp_path, monkeypatch):
    args = write_fixture(tmp_path)
    monkeypatch.setattr(torch, "load", lambda *a, **k: {
        "config": {"tokenizer_sha256": a5_score.file_hash(args["tokenizer"])}, "state_dict": {}})
    class Encoded:
        ids = [1]
    class Tokenizer:
        def encode(self, *a, **k): return Encoded()
    class FakeModel:
        def eval(self): return self
        def load_state_dict(self, *a, **k): pass
        def __call__(self, ids): return torch.tensor([[[0.0, 2.0], [0.0, 2.0]]])
    monkeypatch.setattr("womb_alphabet.load_tokenizer", lambda *a: (Tokenizer(), 0), raising=False)
    monkeypatch.setattr("womb_blocks.build_model", lambda *a: FakeModel(), raising=False)
    result = a5_score.score(**args)
    assert len(result["per_organ_measurements"]) == 20
    assert result["signed_by"] is result["signed_at"] is result["verified_by"] is None
    assert all(row["score"] is not None and row["suite_version"] == "synthetic-v1"
               and len(row["evidence_hash"]) == 64 for row in result["per_organ_measurements"].values())

