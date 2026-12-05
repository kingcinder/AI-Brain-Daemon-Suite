"""Execute and verify the T2 checkpoint and episode-store restore drill."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

import womb_bars


def file_hash(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def _record_hash(data):
    packed = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(packed.encode("utf-8")).hexdigest()


def _episode_rows(path):
    rows = [json.loads(line) for line in Path(path).read_bytes().splitlines() if line.strip()]
    if any(not isinstance(row, dict) or not row.get("event_id") for row in rows):
        raise ValueError("viability_episode_record_invalid")
    if len({row["event_id"] for row in rows}) != len(rows):
        raise ValueError("viability_episode_id_duplicate")
    return rows


def execute(memory, member):
    import torch
    from womb_blocks import build_model
    from womb_lots import recount_lot

    directory = Path(memory) / "womb-viability" / member
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    manifest_hash = file_hash(manifest_path)
    if manifest.get("child") != member or not manifest.get("lots") or not manifest.get("probes"):
        raise ValueError("viability_manifest_incomplete")
    checkpoint_path = directory / "checkpoint.pt"
    episode_path = directory / "episodes.jsonl"
    for name, path in (("checkpoint_hash", checkpoint_path), ("episode_store_hash", episode_path)):
        if manifest.get(name) != file_hash(path):
            raise ValueError(f"viability_manifest_mismatch:{name}")
    for lot in manifest["lots"]:
        lot_manifest, _ = recount_lot(Path(memory) / "womb-lots", lot)
        if lot_manifest["admitting_contract"] != member:
            raise ValueError("viability_lot_wrong_member")
    if not all(isinstance(row, list) and len(row) >= 2 for row in manifest["probes"]):
        raise ValueError("viability_probe_invalid")
    with tempfile.TemporaryDirectory(prefix="womb-clean-restore-") as temporary:
        clean = Path(temporary)
        restored_artifact = clean / "restored.pt"
        shutil.copyfile(checkpoint_path, restored_artifact)
        if file_hash(restored_artifact) != manifest["checkpoint_hash"]:
            raise ValueError("viability_checkpoint_copy_mismatch")
        outputs = []
        for candidate in (checkpoint_path, restored_artifact):
            saved = torch.load(candidate, map_location="cpu", weights_only=True)
            config = saved["config"]
            factors = saved.get("identity", {}).get("factors")
            if _record_hash({"model": config, "factors": factors}) != manifest.get("config_hash"):
                raise ValueError("viability_config_hash_mismatch")
            model = build_model(config, factors)
            model.load_state_dict(saved["state_dict"])
            model.eval()
            with torch.no_grad():
                value = model(torch.tensor(manifest["probes"], dtype=torch.long))
            if not torch.isfinite(value).all():
                raise ValueError("viability_restore_probe_invalid")
            outputs.append(value)
        if not torch.equal(*outputs):
            raise ValueError("viability_restore_probe_mismatch")
        episodes = _episode_rows(episode_path)
        exported = clean / "episodes.jsonl"
        exported.write_text("".join(json.dumps(row) + "\n" for row in episodes), encoding="utf-8")
        if episodes != _episode_rows(exported):
            raise ValueError("viability_episode_restore_mismatch")
    return {
        "child": member, "at": datetime.now(timezone.utc).isoformat(),
        "manifest_hash": manifest_hash, "checkpoint_hash": manifest["checkpoint_hash"],
        "episode_store_hash": manifest["episode_store_hash"], "episode_count": len(episodes),
        "config_hash": manifest["config_hash"], "probe_count": len(manifest["probes"]),
        "bar_registry": womb_bars.identity(womb_bars.load_registry()),
        "restore_executed": True, "probes_identical": True, "episodes_lossless": True,
    }


def read_result(memory, member):
    directory = Path(memory) / "womb-viability" / member
    path = directory / "report.json"
    if not path.exists():
        return None
    report = json.loads(path.read_bytes())
    womb_bars.require_identity(womb_bars.load_registry(), report.get("bar_registry"), "viability drill")
    for field, name in (("manifest_hash", "manifest.json"), ("checkpoint_hash", "checkpoint.pt"),
                        ("episode_store_hash", "episodes.jsonl")):
        if report.get(field) != file_hash(directory / name):
            raise ValueError(f"viability_report_mismatch:{field}")
    if (report.get("child") != member or not report.get("at")
            or not all(report.get(item) is True for item in ("restore_executed", "probes_identical",
                                                           "episodes_lossless"))
            or type(report.get("probe_count")) is not int or report["probe_count"] <= 0):
        raise ValueError("viability_report_incomplete")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", required=True, type=Path)
    parser.add_argument("--member", required=True)
    args = parser.parse_args()
    from womb_blocks import RUN_ID

    if not RUN_ID.fullmatch(args.member):
        parser.error("member ID invalid")
    try:
        report = execute(args.memory, args.member)
        path = args.memory / "womb-viability" / args.member / "report.json"
        staged = path.with_suffix(".tmp")
        staged.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        staged.replace(path)
    except (ValueError, OSError, KeyError, RuntimeError) as exc:
        parser.exit(2, f"womb-viability: {exc}\n")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

