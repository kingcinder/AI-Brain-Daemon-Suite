import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_admission as admission
import womb_bars
import womb_ledger
from womb_lots import write_lot


def fixture(tmp_path):
    at = "2026-12-04T20:00:00Z"
    contract = {"thing": "fixture task", "class": "capability", "intended_duty": "fixture duty",
                "owning_organ_domain": "womb", "tier_targets": {"ai_adjudicated_candidate_not_human_gold": 1.0},
                "corpus_sources": ["fixture:"],
                "readiness": {"min_corpus_rows": 1}, "stillbirth": {"delta": "<=0"},
                "max_term_rounds": 10, "hyperparameters": {},
                "envelope": {"disk_gb": 1, "gpu_minutes": 15, "agent_turns": 10},
                "gate_signature": {"signed_by": "atlas-gate", "at": at}}
    row = {"row_id": "fixture-row", "text": "An unrelated training lesson from the fixture corpus",
           "source": "fixture:lesson", "validator": "fixture-extractor",
           "tier": "ai_adjudicated_candidate_not_human_gold"}
    lot = write_lot(tmp_path / "womb-lots", [row], source="fixture", contract="member", expected=1)
    hashes = admission.placenta.shingle_hashes("A wholly different event is reserved for evaluation")
    (tmp_path / "womb-sealed-fingerprints.jsonl").write_text(json.dumps({"shingles": sorted(hashes)}) + "\n")
    (tmp_path / "womb-state.json").write_text('{"gestations":[],"totals":{"gestationsAdmitted":0}}')
    return contract, [lot["lot_hash"]]


def signed(report):
    return {key: report[key] for key in ("gestation_id", "contract_hash", "manifest_hash",
                                          "dry_run_hash", "human_allowlist",
                                          "bar_registry")} | {
        "counselor_hash": admission._digest(report),
        "signed_by": "atlas-gate", "at": "2026-12-04T20:05:00Z",
    }


def test_refusal_cannot_be_overridden_by_the_gate(tmp_path):
    contract, manifests = fixture(tmp_path)
    contract["corpus_profile"] = "resolved_wa_appellate"
    report = admission.counsel(tmp_path, "member", contract, manifests, "fixture-verifier")
    assert report["verdict"] == "refuse"
    assert any("adjudication_not_final" in reason for reason in report["findings"])
    with pytest.raises(ValueError, match="counselor_refused_admission"):
        admission.admit(tmp_path, "member", contract, manifests, report, signed(report))
    altered = {**report, "verdict": "admit", "findings": []}
    with pytest.raises(ValueError, match="counselor_evidence_changed_or_refused"):
        admission.admit(tmp_path, "member", contract, manifests, altered, signed(altered))
    assert not (tmp_path / "womb-ledger.jsonl").exists()


def test_independent_admission_retry_is_idempotent(tmp_path):
    contract, manifests = fixture(tmp_path)
    report = admission.counsel(tmp_path, "member", contract, manifests, "fixture-verifier")
    assert report["verdict"] == "admit", report["findings"]
    signature = signed(report)
    with pytest.raises(ValueError, match="admission_signature_not_independent"):
        admission.admit(tmp_path, "member", contract, manifests, report, {**signature, "signed_by": "womb"})
    first = admission.admit(tmp_path, "member", contract, manifests, report, signature)
    assert admission.admit(tmp_path, "member", contract, manifests, report, signature) == first
    state = json.loads((tmp_path / "womb-state.json").read_bytes())
    records, _ = womb_ledger.read(tmp_path / "womb-ledger.jsonl", require_chain=True)
    assert state["totals"]["gestationsAdmitted"] == len(state["gestations"]) == len(records) == 1


def test_paper_reconciliation_reports_tamper_and_divergence(tmp_path):
    local = tmp_path / "womb-ledger.jsonl"
    local.write_text('{"action":"historical_event"}\n')
    womb_ledger.append(local, [{"action": "new_event"}])
    files = {}
    for name in ("off_machine", "versioned_remote"):
        directory = tmp_path / name
        directory.mkdir()
        files[name] = directory
        shutil.copyfile(local, directory / local.name)
        shutil.copyfile(womb_bars.REGISTRY_PATH, directory / "bar-registry.json")
    assert womb_ledger.reconcile(local, files)["ok"]
    fork = files["off_machine"] / local.name
    womb_ledger.append(fork, [{"action": "diverged"}])
    old = fork.read_bytes()
    result = womb_ledger.reconcile(local, files)
    assert result["findings"][0]["reason"] == "ledger_head_diverged"
    assert fork.read_bytes() == old
    local.write_text(local.read_text().replace("historical_event", "tampered_event"))
    with pytest.raises(ValueError, match="ledger_chain_broken"):
        womb_ledger.read(local)


@pytest.fixture
def grant_read_acl():
    setfacl = shutil.which("setfacl")
    if not setfacl:
        pytest.skip("setfacl is unavailable")
    getuid = getattr(os, "getuid", None)
    if not callable(getuid):
        pytest.skip("POSIX uid support is unavailable")
    reader = 65534 if getuid() != 65534 else 65533

    def grant(path):
        path.chmod(0o600)
        subprocess.run([setfacl, "-m", f"u:{reader}:r--,m::r--", str(path)], check=True)
        return os.getxattr(path, "system.posix_acl_access")

    return grant


def test_acl_fixture_skips_when_os_has_no_getuid(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: "setfacl")
    monkeypatch.delattr(os, "getuid", raising=False)
    with pytest.raises(pytest.skip.Exception, match="POSIX uid support is unavailable"):
        grant_read_acl.__wrapped__()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="requires Linux POSIX ACLs")
def test_ledger_append_preserves_existing_read_only_acl(tmp_path, grant_read_acl):
    ledger = tmp_path / "womb-ledger.jsonl"
    womb_ledger.append(ledger, [{"action": "first"}])
    access = grant_read_acl(ledger)

    womb_ledger.append(ledger, [{"action": "second"}])

    assert stat.S_IMODE(ledger.stat().st_mode) == 0o640
    assert os.getxattr(ledger, "system.posix_acl_access") == access
    entries, _ = womb_ledger.read(ledger, require_chain=True)
    assert [entry["action"] for entry in entries] == ["first", "second"]


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="requires Linux POSIX ACLs")
def test_admission_publish_preserves_existing_read_only_acl(tmp_path, grant_read_acl):
    contract, manifests = fixture(tmp_path)
    state = tmp_path / "womb-state.json"
    access = grant_read_acl(state)
    report = admission.counsel(tmp_path, "member", contract, manifests, "fixture-verifier")

    admission.admit(tmp_path, "member", contract, manifests, report, signed(report))

    assert stat.S_IMODE(state.stat().st_mode) == 0o640
    assert os.getxattr(state, "system.posix_acl_access") == access
    assert json.loads(state.read_bytes())["totals"]["gestationsAdmitted"] == 1


def test_expansion_without_negative_control_refuses_training():
    from womb_blocks import require_preservation

    registry = womb_bars.load_registry()
    record = {"bar_registry": womb_bars.identity(registry), "dtype": "fp32",
              "eval_mode": True, "preserved": True, "parent_hash": "parent",
              "expanded_hash": "expanded", "max_logit_diff": 0, "n_probes": 256}
    with pytest.raises(ValueError, match="womb_preservation_verified"):
        require_preservation(registry, record, "parent", "expanded")
    require_preservation(registry, {**record, "negative_control": True}, "parent", "expanded")


def test_ledger_event_action_unified_write_and_read(tmp_path):
    ledger = tmp_path / "womb-ledger.jsonl"
    # Historical event-only row on disk.
    ledger.write_text('{"ts": "t", "event": "legacy_birth"}\n')
    womb_ledger.append(ledger, [{"action": "new_action"},
                                {"event": "new_event"}])
    raw = [json.loads(line) for line in ledger.read_text().splitlines()]
    # New writes carry both keys; the legacy row is not rewritten.
    assert raw[0] == {"ts": "t", "event": "legacy_birth"}
    assert raw[1]["action"] == raw[1]["event"] == "new_action"
    assert raw[2]["action"] == raw[2]["event"] == "new_event"
    # Reads normalize both historical shapes.
    records, _ = womb_ledger.read(ledger)
    assert [(r["action"], r["event"]) for r in records] == [
        ("legacy_birth", "legacy_birth"), ("new_action", "new_action"),
        ("new_event", "new_event")]
    # Conflicting keys fail closed, never silently pick one.
    with pytest.raises(ValueError, match="ledger_action_event_conflict"):
        womb_ledger.append(ledger, [{"action": "a", "event": "b"}])
