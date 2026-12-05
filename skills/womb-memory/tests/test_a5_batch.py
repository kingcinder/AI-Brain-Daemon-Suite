import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import a5_batch


def test_batch_replays_every_public_flow_without_claiming_qualification():
    report = a5_batch.collect(fixture=True)
    assert report["mode"] == "public_fixture"
    assert report["organ_count"] == len(report["organs"]) == 20
    assert report["flow_counts"] == {"passed": 77, "failed": 0, "not_run": 0}
    assert report["structural_failures"] == []
    assert report["qualification"] == "not_established"
    assert report["evaluated_checkpoint_hash"] is None
    assert all(row["held_out"]["score"] is None for row in report["organs"].values())


def test_inventory_marks_every_flow_unrun_and_every_score_missing():
    report = a5_batch.collect()
    assert report["mode"] == "inventory_only"
    assert report["flow_counts"] == {"passed": 0, "failed": 0, "not_run": 77}
    assert all(row["structural_probe"] is None and row["held_out"]["score"] is None
               for row in report["organs"].values())


def test_wrong_checkpoint_pin_is_refused_before_deserialization(tmp_path, monkeypatch):
    checkpoint = tmp_path / "untrusted.pt"
    checkpoint.write_bytes(b"not a checkpoint")
    def forbidden(*args, **kwargs):
        pytest.fail("unverified checkpoint was opened")
    monkeypatch.setattr(a5_batch.torch, "load", forbidden)
    with pytest.raises(ValueError, match="checkpoint SHA-256 mismatch"):
        a5_batch.load_candidate(checkpoint, "0" * 64, None, None)
