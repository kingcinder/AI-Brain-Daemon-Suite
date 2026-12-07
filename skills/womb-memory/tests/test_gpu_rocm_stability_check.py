import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "skills" / "womb-memory" / "scripts" / "gpu-rocm-stability-check.py"
SPEC = importlib.util.spec_from_file_location("gpu_rocm_stability_check", SCRIPT)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


@pytest.fixture
def evidence():
    evidence_root = ROOT / "docs_dev" / "womb" / "evidence"
    stack = json.loads((evidence_root / "rocm-stack-fingerprint.json").read_text(encoding="utf-8"))
    result = json.loads((evidence_root / "rocm-s3-s4-combined-result-2026-12-07.json").read_text(encoding="utf-8"))
    auth_path = evidence_root / "rocm-s3-s4-combined-owner-authorization-2026-12-07.json"
    auth_bytes = auth_path.read_bytes()
    return stack, result, json.loads(auth_bytes), auth_bytes


def test_current_owner_authorized_s4_receipt_is_accepted(evidence):
    stack, result, auth, auth_bytes = evidence
    assert check.validate_evidence(stack, result, auth, auth_bytes) == check.EXPECTED_FINGERPRINT


@pytest.mark.parametrize("field,value", [
    ("gate", "S2"),
    ("status", "failed"),
    ("qualification_shape", {"batch_size": 32, "sequence_length": 128}),
])
def test_nonqualifying_receipt_is_refused(evidence, field, value):
    stack, result, auth, auth_bytes = evidence
    result[field] = value
    with pytest.raises(ValueError):
        check.validate_evidence(stack, result, auth, auth_bytes)


def test_changed_owner_authorization_bytes_are_refused(evidence):
    stack, result, auth, auth_bytes = evidence
    with pytest.raises(ValueError, match="s4_authorization_hash_mismatch"):
        check.validate_evidence(stack, result, auth, auth_bytes + b" ")


def test_live_identity_must_match_every_pinned_stack_field(evidence):
    stack, _, _, _ = evidence
    live = {**stack, "host_name": check.EXPECTED_HOST, "user_name": "cody",
            "cpu": "AMD Ryzen 7 3700X", "device_name": check.DEVICE_NAME}
    assert check.validate_live(stack, live)
    live["driver_version"] = "changed"
    with pytest.raises(ValueError, match="rocm_live_fingerprint_mismatch:driver_version"):
        check.validate_live(stack, live)


def test_changed_host_or_gpu_is_refused(evidence):
    stack, _, _, _ = evidence
    live = {**stack, "host_name": "OTHER", "user_name": "cody",
            "cpu": "AMD Ryzen 7 3700X", "device_name": check.DEVICE_NAME}
    with pytest.raises(ValueError, match="rocm_host_identity_failed"):
        check.validate_live(stack, live)
    live["host_name"] = check.EXPECTED_HOST
    live["device_name"] = "NVIDIA Quadro K600"
    with pytest.raises(ValueError, match="rocm_device_identity_failed"):
        check.validate_live(stack, live)


def test_tdr_or_reset_event_refuses_standing():
    assert check.reject_tdr_events([])
    with pytest.raises(ValueError, match="rocm_tdr_or_reset_after_qualification"):
        check.reject_tdr_events([{"id": 4101, "message": "display driver reset"}])


def test_shell_wrapper_prints_rocm_preflight_without_opencl_stress():
    wrapper = ROOT / "skills" / "womb-memory" / "scripts" / "gpu-stability-check.sh"
    if os.name == "nt":
        bash = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe"
    else:
        found = shutil.which("bash")
        if not found:
            pytest.skip("bash not installed")
        bash = Path(found)
    result = subprocess.run([str(bash), str(wrapper), "--print-cmd"], capture_output=True,
                            text=True, check=True)
    assert "gpu-rocm-stability-check.py" in result.stdout
    assert "gpu-stress.py" not in result.stdout.casefold()
