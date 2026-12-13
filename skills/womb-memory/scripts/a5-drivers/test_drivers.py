"""Scratch-fixture replay for every A5 owner driver in this directory."""
import importlib.util
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True


def load_runner():
    spec = importlib.util.spec_from_file_location("a5_score_driver_test", HERE.parent / "a5_score.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_mod_probe():
    spec = importlib.util.spec_from_file_location("a5_mod_probe_driver", HERE / "mod_probe_driver.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    runner = load_runner()
    checks = ("BG-SELECT", "BG-DECAY", "CLA-BIND", "CLA-SYNC", "EXE-CYCLE", "VTA-LOG", "VER-SCORER")
    outcomes = {}
    # The test project root is the actual checkout, but each driver's own
    # writes are asserted to be cleaned from its worktree scratch area.
    scratch = ROOT / "scratch" / "a5-owner-drivers"
    for check_id in checks:
        payload = runner._run_owner_driver({"id": check_id}, ROOT)
        outcomes[check_id] = payload
        if not payload or len(payload.get("driver_evidence_hash") or "") != 64:
            raise AssertionError(f"{check_id}: missing per-driver evidence hash")
        if not payload.get("ran"):
            raise AssertionError(f"{check_id}: no command evidence")
        if not payload.get("output") and payload.get("exit_code") == 0:
            raise AssertionError(f"{check_id}: missing captured output")
    fixture_source = HERE / "fixtures/mod-probe-seed-guard.json"
    with tempfile.TemporaryDirectory(prefix="mod-probe-seed-", dir=scratch) as mod_scratch:
        fixture_path = Path(mod_scratch) / fixture_source.name
        shutil.copyfile(fixture_source, fixture_path)
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    mod_probe = load_mod_probe()
    if runner.UNTRAINED_F0_SEED_SHA256 != fixture["checkpoint_sha256"]:
        raise AssertionError("runner and MOD-PROBE driver seed hashes differ")
    guarded = mod_probe.run_loaded({"bar": "not observed"}, None, {}, None,
                                   fixture["checkpoint_sha256"])
    if guarded["passed"] or guarded["exit_code"] != 1:
        raise AssertionError("MOD-PROBE did not refuse known untrained seed")
    if guarded["disposition"] != fixture["refusal_disposition"]:
        raise AssertionError("MOD-PROBE seed refusal text changed")
    guard_hash = hashlib.sha256(json.dumps(guarded, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    outcomes["MOD-PROBE seed guard"] = {**guarded, "evidence_hash": guard_hash}
    if scratch.exists() and any(scratch.iterdir()):
        raise AssertionError("driver left runtime files in worktree scratch area")
    print(json.dumps(outcomes, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
