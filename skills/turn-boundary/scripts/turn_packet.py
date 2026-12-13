#!/usr/bin/env python3
"""Pass 1 turn packet builder.

Turn-boundary granularity is the fidelity ceiling. Nothing here intercepts, reviews, or
alters a reply mid-generation. Pass 1 shapes the inputs Juno reads at the start of a turn;
Pass 2 adjudicates a turn only after it is complete and recorded.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_WORKSPACE = Path("~/.juno-brain/workspace")
THRESHOLDS = {
    "pulse": 2100,
    "immune": 3900,
    "acc": 26 * 60 * 60,
    "conflict": 26 * 60 * 60,
    "womb": 26 * 60 * 60,
    "flags": 3900,
    "keeper": 90,
}


def normalize_timestamp(value: Any) -> datetime | None:
    """Normalize epoch seconds and ISO timestamps (including Z and UTC offsets)."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(float(value), timezone.utc)
        text = str(value).strip()
        if not text:
            return None
        try:
            return datetime.fromtimestamp(float(text), timezone.utc)
        except ValueError:
            pass
        if text.endswith(("Z", "z")):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError, OSError, TypeError):
        return None


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def source_entry(path: Path, source_ts: Any, generated: datetime, threshold: int,
                 *, source_error: str | None = None, custom_stale: bool | None = None) -> dict[str, Any]:
    normalized = normalize_timestamp(source_ts)
    if normalized is None and source_error is None:
        source_error = "parse"
    age = max(0, int((generated - normalized).total_seconds())) if normalized else None
    stale = True if custom_stale is None and (source_error or age is None or age > threshold) else bool(custom_stale)
    result: dict[str, Any] = {
        "path": str(path),
        "source_ts": iso_utc(normalized) if normalized else None,
        "age_s": age,
        "stale": stale,
    }
    if source_error:
        result["error"] = source_error
    return result


def load_json(path: Path) -> tuple[Any | None, str | None]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
            return (value, None) if isinstance(value, dict) else (None, "parse")
    except FileNotFoundError:
        return None, "missing"
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None, "parse"


def missing_section(path: Path, error: str = "missing") -> dict[str, Any]:
    section: dict[str, Any] = {"present": False, "source_ts": None, "age_s": None,
                               "stale": error != "never-run", "payload": {}}
    if error != "never-run":
        section["sources"] = [{"path": str(path), "source_ts": None, "age_s": None,
                               "stale": True, "error": error}]
    else:
        section["recorded"] = False
        section["stale"] = False
    return section


def section(sources: list[dict[str, Any]], payload: dict[str, Any], *, present: bool = True,
            extra_stale: bool = False) -> dict[str, Any]:
    valid_times = [normalize_timestamp(source.get("source_ts")) for source in sources]
    valid_times = [item for item in valid_times if item is not None]
    oldest = min(valid_times) if valid_times else None
    present = present and not any(item.get("error") for item in sources)
    stale = extra_stale or not present or any(item["stale"] for item in sources)
    return {
        "present": present,
        "source_ts": iso_utc(oldest) if oldest else None,
        "age_s": max((item.get("age_s") or 0) for item in sources) if oldest else None,
        "stale": stale,
        "sources": sources,
        "payload": payload,
    }


def build_packet(workspace: Path, generated: datetime | None = None) -> dict[str, Any]:
    generated = generated or datetime.now(timezone.utc)
    mem = workspace / "memory"
    sections: dict[str, Any] = {}

    pulse_path = mem / "heartbeat-pulse.log"
    try:
        lines = [line for line in pulse_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not lines:
            raise ValueError("empty pulse")
        pulse_line = lines[-1]
        pulse_ts = datetime.fromtimestamp(pulse_path.stat().st_mtime, timezone.utc)
        source = source_entry(pulse_path, pulse_ts, generated, THRESHOLDS["pulse"])
        sections["pulse"] = section([source], {"last_line": pulse_line})
    except FileNotFoundError:
        sections["pulse"] = missing_section(pulse_path)
    except (OSError, UnicodeError, ValueError):
        sections["pulse"] = missing_section(pulse_path, "parse")

    health_path = mem / "helm-health.json"
    health, error = load_json(health_path)
    if error:
        sections["queue"] = missing_section(health_path, error)
    elif not isinstance(health, dict):
        sections["queue"] = missing_section(health_path, "parse")
    else:
        epoch = normalize_timestamp(health.get("epoch"))
        keeper_source = source_entry(health_path, health.get("epoch"), generated, THRESHOLDS["keeper"])
        raw_oldest = health.get("oldest_unacked_age_s")
        queue_stale = raw_oldest is not None and (not isinstance(raw_oldest, (int, float)) or raw_oldest > 900)
        keeper_stale = keeper_source["stale"]
        keeper_source["stale"] = bool(queue_stale)
        if epoch is None:
            keeper_source["stale"] = True
            keeper_source["error"] = "parse"
        sections["queue"] = section([keeper_source], {
            "queue_depth": health.get("queue_depth"),
            "oldest_unacked_age_s": raw_oldest,
            "last_result_ts": health.get("last_result_ts"),
            "epoch": health.get("epoch"),
            "keeper_bar": {"fresh": not keeper_stale, "stale": keeper_stale,
                            "threshold_s": THRESHOLDS["keeper"]},
            "queue_stale_bar_s": 900,
        })

    immune_sources: list[dict[str, Any]] = []
    immune_payload: dict[str, Any] = {}
    immune_present = True
    fix_path = mem / "immune-fix-queue.json"
    fixes, error = load_json(fix_path)
    if error or not isinstance(fixes, dict):
        immune_present = False
        immune_sources.append(source_entry(fix_path, None, generated, THRESHOLDS["immune"], source_error=error or "parse"))
    else:
        updated = fixes.get("updated")
        immune_sources.append(source_entry(fix_path, updated, generated, THRESHOLDS["immune"]))
        queue_data = fixes.get("queue", [])
        immune_payload["fix_queue"] = {"updated": updated, "length": len(queue_data) if isinstance(queue_data, list) else None}

    face_path = workspace / "IMMUNE_STATE.md"
    try:
        face_ts = datetime.fromtimestamp(face_path.stat().st_mtime, timezone.utc)
        face = face_path.read_text(encoding="utf-8")
        immune_sources.append(source_entry(face_path, face_ts, generated, THRESHOLDS["immune"]))
        immune_payload["face"] = face
    except FileNotFoundError:
        immune_present = False
        immune_sources.append(source_entry(face_path, None, generated, THRESHOLDS["immune"], source_error="missing"))
    except (OSError, UnicodeError):
        immune_present = False
        immune_sources.append(source_entry(face_path, None, generated, THRESHOLDS["immune"], source_error="parse"))

    stations_path = mem / "immune-stations.json"
    stations, error = load_json(stations_path)
    if error or not isinstance(stations, dict):
        immune_present = False
        immune_sources.append(source_entry(stations_path, None, generated, THRESHOLDS["immune"], source_error=error or "parse"))
    else:
        station_ts = stations.get("updated") or stations.get("updated_at")
        if station_ts is None:
            station_ts = datetime.fromtimestamp(stations_path.stat().st_mtime, timezone.utc)
        cells = stations.get("organCells", {})
        max_cells = max(cells.values(), default=0) if isinstance(cells, dict) else 0
        immune_payload["stations"] = {"organCells": cells, "max_organ_cells": max_cells}
        immune_sources.append(source_entry(stations_path, station_ts, generated, THRESHOLDS["immune"]))

    jam_path = mem / "immune-jam.json"
    jam_data, jam_error = load_json(jam_path)
    if jam_error == "missing":
        cells = immune_payload.get("stations", {}).get("organCells", {})
        jammed = max(cells.values(), default=0) >= 3 if isinstance(cells, dict) else False
        immune_payload["jam"] = {"jam": jammed, "source": "organCells_fallback"}
    elif jam_error or not isinstance(jam_data, dict):
        immune_present = False
        immune_sources.append(source_entry(jam_path, None, generated, THRESHOLDS["immune"], source_error="parse"))
    else:
        jam_ts = jam_data.get("updated") or jam_data.get("updated_at")
        if jam_ts is None:
            jam_ts = datetime.fromtimestamp(jam_path.stat().st_mtime, timezone.utc)
        immune_payload["jam"] = {"jam": bool(jam_data.get("jammed", jam_data.get("jam", False))), "source": "immune-jam.json"}
        immune_sources.append(source_entry(jam_path, jam_ts, generated, THRESHOLDS["immune"]))
    sections["immune"] = section(immune_sources, immune_payload, present=immune_present)

    for name, filename, threshold in (
        ("acc", "acc-state.json", THRESHOLDS["acc"]),
        ("conflict", "conflict-state.json", THRESHOLDS["conflict"]),
    ):
        path = mem / filename
        data, error = load_json(path)
        if error:
            sections[name] = missing_section(path, error)
        elif not isinstance(data, dict):
            sections[name] = missing_section(path, "parse")
        else:
            ts = data.get("lastConsultedAt")
            source = source_entry(path, ts, generated, threshold)
            sections[name] = section([source], {"lastConsultedAt": ts})

    womb_path = workspace / "WOMB_STATE.md"
    womb_mem_path = mem / "womb-state.json"
    womb, error = load_json(womb_mem_path)
    if error or not isinstance(womb, dict):
        sections["womb"] = missing_section(womb_mem_path, error or "parse")
    else:
        sources = []
        try:
            face_mtime = datetime.fromtimestamp(womb_path.stat().st_mtime, timezone.utc)
            sources.append(source_entry(womb_path, face_mtime, generated, THRESHOLDS["immune"]))
            face_present = True
            face_text = womb_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            sources.append(source_entry(womb_path, None, generated, THRESHOLDS["immune"], source_error="missing"))
            face_present, face_text = False, None
        except (OSError, UnicodeError):
            sources.append(source_entry(womb_path, None, generated, THRESHOLDS["immune"], source_error="parse"))
            face_present, face_text = False, None
        probe = womb.get("lastBarrierProbe")
        if isinstance(probe, dict) and "at" in probe:
            probe_path = womb_mem_path
            probe_source = source_entry(probe_path, probe.get("at"), generated, THRESHOLDS["womb"],
                                        custom_stale=normalize_timestamp(probe.get("at")) is None or
                                        (generated - normalize_timestamp(probe.get("at"))).total_seconds() > THRESHOLDS["womb"] or
                                        probe.get("leaked") != 0)
            probe_payload = {"present": True, "at": probe.get("at"), "leaked": probe.get("leaked"), "probed": probe.get("probed")}
        else:
            probe_source = source_entry(womb_mem_path, None, generated, THRESHOLDS["womb"], source_error="missing")
            probe_payload = {"present": False}
        sources.append(probe_source)
        womb_payload = {
            "gestation_count": womb.get("totals", {}).get("gestationsAdmitted", len(womb.get("gestations", [])))
            if isinstance(womb.get("totals", {}), dict) else len(womb.get("gestations", [])),
            "face": {"present": face_present, "text": face_text, "stale": sources[0]["stale"]},
            "probe": {**probe_payload, "stale": probe_source["stale"]},
        }
        sections["womb"] = section(sources, womb_payload,
                                   present=face_present and probe_payload.get("present", False))

    flags_path = mem / "turn-flags.json"
    flags, error = load_json(flags_path)
    if error == "missing":
        sections["flags"] = missing_section(flags_path, "never-run")
        sections["flags"]["payload"] = {}
    elif error or not isinstance(flags, dict):
        sections["flags"] = missing_section(flags_path, error or "parse")
    else:
        source = source_entry(flags_path, flags.get("updated_at"), generated, THRESHOLDS["flags"])
        sections["flags"] = section([source], flags)
        sections["flags"]["recorded"] = True

    return {"generated_at": iso_utc(generated), "sections": sections}


def render_markdown(packet: dict[str, Any]) -> str:
    sections = packet["sections"]
    lines = [f"# Turn packet — {packet['generated_at']}", ""]
    for name in ("pulse", "queue", "immune", "acc", "conflict", "womb", "flags"):
        item = sections[name]
        if not item.get("present"):
            status = "not recorded" if name == "flags" and not item.get("stale") else "missing"
        else:
            age = item.get("age_s")
            status = f"age {age}s" if age is not None else "age unknown"
            if item.get("stale"):
                status += " STALE"
        lines.append(f"- **{name}**: {status}")
        if name == "flags":
            if item.get("present"):
                lines.append("  flags: " + json.dumps(item.get("payload", {}), ensure_ascii=False, sort_keys=True))
            else:
                lines.append("  flags: none recorded")
        elif name == "womb":
            payload = item.get("payload", {})
            face = payload.get("face", {})
            probe = payload.get("probe", {})
            lines.append(f"  face stale: {face.get('stale', True)}; probe stale: {probe.get('stale', True)}; leaked: {probe.get('leaked', 'unknown')}")
    return "\n".join(lines[:40]) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the start-of-turn evidence packet.")
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument("--turns-dir", type=Path, default=None, help="Accepted for paired rider invocation; packet reads no turns.")
    args = parser.parse_args()
    workspace = args.workspace.expanduser().resolve()
    mem = workspace / "memory"
    packet = build_packet(workspace)
    atomic_write(mem / "turn-packet.json", json.dumps(packet, ensure_ascii=False, indent=2) + "\n")
    atomic_write(mem / "turn-packet.md", render_markdown(packet))
    print(f"turn-packet: wrote 7 sections to {mem / 'turn-packet.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
