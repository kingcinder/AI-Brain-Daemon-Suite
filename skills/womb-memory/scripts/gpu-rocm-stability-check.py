"""Read-only ROCm standing and device-health preflight for gpu-stability-check.sh."""
import argparse
import hashlib
import importlib.metadata
import json
import subprocess
import sys
from pathlib import Path


EXPECTED_FINGERPRINT = "a17c80d0bd5d3bdc0fe6c08437d87485edc33eac4c9081b367dac810f2e8f8ac"
DEVICE_NAME = "AMD Radeon RX 5700 XT"
EXPECTED_HOST = "DESKTOP-D5EBT8P"


def _sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def _canonical_fingerprint(fields):
    payload = json.dumps(fields, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _sha256(payload)


def validate_evidence(stack, result, authorization, authorization_bytes):
    fingerprint = _canonical_fingerprint(stack)
    if fingerprint != EXPECTED_FINGERPRINT:
        raise ValueError("pinned_stack_fingerprint_invalid")
    if result.get("gate") != "S3" or result.get("status") != "passed":
        raise ValueError("s3_receipt_not_passed")
    if result.get("device", {}).get("fingerprint") != fingerprint:
        raise ValueError("s3_receipt_stack_mismatch")
    if result.get("qualification_shape") != {"batch_size": 64, "sequence_length": 128}:
        raise ValueError("s3_receipt_profile_mismatch")
    if result.get("combined_s3_s4", {}).get("standing_verification") != "S4":
        raise ValueError("s4_standing_missing")
    if result.get("combined_s3_s4", {}).get("separate_eight_hour_run_required") is not False:
        raise ValueError("s4_authorization_scope_invalid")
    authorized_hash = result.get("combined_s3_s4", {}).get("authorization_sha256")
    if authorized_hash != _sha256(authorization_bytes):
        raise ValueError("s4_authorization_hash_mismatch")
    if authorization.get("decision") != (
            "One successful two-hour S3 run closes both S3 and S4 for the current ROCm qualification; "
            "no separate eight-hour run is required."):
        raise ValueError("s4_owner_decision_missing")
    scope = authorization.get("scope", {})
    if (scope.get("fingerprint") != fingerprint or scope.get("host") != EXPECTED_HOST
            or scope.get("device_name") != DEVICE_NAME):
        raise ValueError("s4_owner_scope_mismatch")
    requirements = authorization.get("receipt_requirements", {})
    if (requirements.get("gate") != "S3" or requirements.get("minimum_seconds") != 7200
            or requirements.get("maximum_seconds") != 7210 or requirements.get("batch_size") != 64
            or requirements.get("sequence_length") != 128
            or requirements.get("gpu_sync") != "after_each_training_step"):
        raise ValueError("s4_owner_requirements_mismatch")
    return fingerprint


def validate_live(stack, live):
    if live.get("host_name", "").casefold() != EXPECTED_HOST.casefold():
        raise ValueError("rocm_host_identity_failed")
    if live.get("user_name", "").casefold() != "cody":
        raise ValueError("rocm_user_identity_failed")
    if live.get("cpu", "").find("Ryzen 7 3700X") < 0:
        raise ValueError("rocm_cpu_identity_failed")
    if live.get("device_name") != DEVICE_NAME:
        raise ValueError("rocm_device_identity_failed")
    for key in ("device_arch", "driver_version", "torch_version", "torch_hip_version", "exposure_mechanism"):
        if live.get(key) != stack.get(key):
            raise ValueError(f"rocm_live_fingerprint_mismatch:{key}")
    return True


def reject_tdr_events(events):
    if events:
        raise ValueError("rocm_tdr_or_reset_after_qualification")
    return True


def _read_json(path):
    with Path(path).open(encoding="utf-8") as source:
        return json.load(source)


def _powershell_json(script):
    completed = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, timeout=30, check=True,
    )
    return json.loads(completed.stdout)


def _live_inventory(stack, since_utc):
    start = since_utc.replace("'", "") if since_utc else None
    ps = rf"""
$ErrorActionPreference='Stop'
$target='{DEVICE_NAME}'
$cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1).Name
$cards=@(Get-CimInstance Win32_VideoController)
$card=$cards | Where-Object Name -eq $target | Select-Object -First 1
if (-not $card) {{ throw 'rocm_device_identity_failed' }}
$events=@()
if ('{start or ""}') {{
  $start=[DateTime]::Parse('{start or ""}').ToLocalTime()
  $all=@()
  foreach ($log in @('Microsoft-Windows-WerKernel/Operational','System')) {{
    try {{
      $all+=@(Get-WinEvent -FilterHashtable @{{LogName=$log;StartTime=$start}} -ErrorAction Stop)
    }} catch {{
      if ($_.Exception.Message -notmatch 'No events were found') {{ throw 'rocm_tdr_log_unavailable' }}
    }}
  }}
  $events=@($all | Where-Object {{$_.Id -eq 4101 -or $_.Message -match '(?i)TDR|timeout detection and recovery|device reset|device removed|LiveKernelEvent|stopped responding|amdkmdag|amdwddmg'}} |
    Select-Object TimeCreated,Id,ProviderName,Message)
}}
[pscustomobject]@{{host_name=$env:COMPUTERNAME;user_name=$env:USERNAME;cpu=$cpu;device_name=$card.Name;driver_version=$card.DriverVersion;tdr_events=$events}} | ConvertTo-Json -Compress -Depth 5
"""
    live = _powershell_json(ps)
    import torch

    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise ValueError("rocm_compute_device_unavailable")
    if torch.cuda.get_device_name(0) != DEVICE_NAME:
        raise ValueError("rocm_compute_device_identity_failed")
    props = torch.cuda.get_device_properties(0)
    hip = torch.version.hip
    if not hip or not getattr(props, "gcnArchName", "").startswith("gfx1010"):
        raise ValueError("rocm_stack_unqualified")
    exposure = (f"rocm-sdk-device-gfx1010=={importlib.metadata.version('rocm-sdk-device-gfx1010')} + "
                f"amd-torch-device-gfx1010=={importlib.metadata.version('amd-torch-device-gfx1010')}")
    live.update(device_arch=props.gcnArchName, torch_version=str(torch.__version__),
                torch_hip_version=str(hip), exposure_mechanism=exposure)
    validate_live(stack, live)
    reject_tdr_events(live.get("tdr_events") or [])
    return live


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--identity-only", action="store_true")
    args = parser.parse_args(argv)
    root = args.evidence_root
    try:
        stack = _read_json(root / "rocm-stack-fingerprint.json")
        if args.identity_only:
            fingerprint = _canonical_fingerprint(stack)
            if fingerprint != EXPECTED_FINGERPRINT:
                raise ValueError("pinned_stack_fingerprint_invalid")
            live = _live_inventory(stack, None)
            print(json.dumps({"status": "pass", "fingerprint": fingerprint,
                              "live": live, "standing": "identity verified"}, sort_keys=True))
            return 0
        result = _read_json(root / "rocm-s3-s4-combined-result-2026-12-07.json")
        authorization_path = root / "rocm-s3-s4-combined-owner-authorization-2026-12-07.json"
        authorization_bytes = authorization_path.read_bytes()
        authorization = json.loads(authorization_bytes)
        fingerprint = validate_evidence(stack, result, authorization, authorization_bytes)
        since = result["watchdog_event_check"]["window_start_utc"]
        live = _live_inventory(stack, since)
        output = {"status": "pass", "fingerprint": fingerprint, "live": live,
                  "standing": "S4 held for pinned 64x128 profile"}
        print(json.dumps(output, sort_keys=True))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "fail", "reason": f"{type(exc).__name__}: {exc}"}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
