"""Production-tokenizer binding for the foundation trainer CLI."""
import importlib.util
import json
from pathlib import Path

import pytest
import torch

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
spec = importlib.util.spec_from_file_location(
    "train_foundation", SCRIPTS / "train-foundation.py")
trainer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trainer)


def _inputs(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"vocab_size": 32768,
                                  "tokenizer_sha256": "a" * 64,
                                  "pad_token": "[PAD]"}), encoding="utf-8")
    corpus = tmp_path / "rows.jsonl"
    corpus.write_text('{"row_id":"private-row","text":"fixture"}\n',
                      encoding="utf-8")
    tokenizer = tmp_path / "tokenizer.json"
    tokenizer.write_text("fixture", encoding="utf-8")
    return config, corpus, tokenizer


def test_production_cli_requires_tokenizer(tmp_path, monkeypatch, capsys):
    config, corpus, _ = _inputs(tmp_path)
    monkeypatch.setattr(trainer, "train", lambda *args, **kwargs:
                        pytest.fail("training started without a production tokenizer"))

    with pytest.raises(SystemExit) as result:
        trainer.main(["--config", str(config), "--corpus", str(corpus),
                      "--out", str(tmp_path / "out")])

    assert result.value.code == 2
    assert "--tokenizer" in capsys.readouterr().err


def test_production_cli_uses_verified_encoder_and_pad_id(tmp_path, monkeypatch):
    config, corpus, tokenizer = _inputs(tmp_path)
    encode = lambda text, limit: [7, 8] + [0] * (limit - 2)
    observed = {}

    def verified(path, loaded_config):
        assert Path(path) == tokenizer
        assert loaded_config["tokenizer_sha256"] == "a" * 64
        return encode, 0

    def fake_train(loaded_config, rows, out, **kwargs):
        observed.update(kwargs)
        return {"steps": 1, "final_loss": 0.0, "out_dir": out}

    monkeypatch.setattr(trainer.womb_alphabet, "verified_encoding", verified)
    monkeypatch.setattr(trainer, "train", fake_train)
    result = trainer.main(["--config", str(config), "--corpus", str(corpus),
                           "--out", str(tmp_path / "out"), "--tokenizer",
                           str(tokenizer)])

    assert result == 0
    assert observed["encode"] is encode
    assert observed["pad_id"] == 0


def test_rows_to_batch_uses_production_encoder():
    rows = [{"text": "anything", "weight": 0.5}]
    ids, weights = trainer._rows_to_batch(
        rows, 32768, length=4,
        encode=lambda text, length: [17, 23, 0, 0])

    assert ids.tolist() == [[17, 23, 0, 0]]
    assert weights.tolist() == [0.5]


def test_full_vocabulary_training_refuses_fixture_encoder(tmp_path):
    with pytest.raises(ValueError, match="production_tokenizer_required"):
        trainer.train({"vocab_size": 32768}, [], tmp_path / "out")


def test_language_loss_excludes_padding_targets():
    class ZeroModel:
        def __call__(self, tokens):
            return torch.zeros((*tokens.shape, 4), dtype=torch.float32)

    batch = torch.tensor([[1, 2, 0, 0]])
    weights = torch.ones(1)
    masked = trainer.language_loss(ZeroModel(), batch, weights, pad_id=0)
    expected = torch.nn.functional.cross_entropy(
        torch.zeros((1, 4)), torch.tensor([2]))

    assert torch.equal(masked, expected)
