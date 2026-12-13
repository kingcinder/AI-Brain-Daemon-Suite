"""Environment measurements used by Womb intake and dispatch."""
from datetime import datetime, timezone
import json
import math
from pathlib import Path

import womb_bars
import womb_identity


def _read(path):
    try:
        value = json.loads(path.read_bytes())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def sample(memory, state, now=None):
    memory = Path(memory)
    registry = womb_bars.load_registry()
    now = now or datetime.now(timezone.utc)
    stations = _read(memory / "immune-stations.json").get("organCells")
    stations_ok = isinstance(stations, dict) and all(type(v) is int and v >= 0 for v in stations.values())
    cells = stations if stations_ok else {}
    jam = sorted(organ for organ, count in cells.items() if count >= registry["bars"]["health"]["immune_jam_cells"])
    health = _read(memory / "helm-health.json")
    limit_record = _read(memory / "womb-gate" / "environment-bar.json")
    limit = limit_record.get("merge_latency_p90_max_seconds")
    latency = health.get("merge_latency_p90_s")
    probe = state.get("lastBarrierProbe") or {}
    probe_age_hours = None
    try:
        recorded = datetime.fromisoformat(probe["at"].replace("Z", "+00:00"))
        probe_age_hours = (now - recorded).total_seconds() / 3600
    except (KeyError, ValueError, TypeError, AttributeError):
        pass
    findings = []
    if not stations_ok:
        findings.append("immune_station_evidence_missing")
    if jam:
        findings.append("immune_jam")
    if (not womb_identity.is_gate_signer(limit_record.get("signed_by"))
            or limit_record.get("bar_registry") != womb_bars.identity(registry)
            or type(limit) not in (float, int) or not math.isfinite(limit) or limit <= 0):
        findings.append("merge_latency_bar_unavailable")
    elif type(latency) not in (float, int) or not math.isfinite(latency) or latency < 0:
        findings.append("merge_latency_measurement_unavailable")
    elif latency > limit:
        findings.append("merge_latency_breach")
    if not womb_bars.barrier_clean(registry, probe, now):
        findings.append("barrier_probe_not_fresh_and_clean")
    return {"at": now.isoformat(), "organ_cells": cells, "jam": jam,
            "probe_age_hours": probe_age_hours, "merge_latency_p90_s": latency,
            "merge_latency_bar": limit, "findings": findings, "dispatch_allowed": not findings}


def cells_for_source(environment, source):
    name = str(source).partition(":")[0]
    cells = environment["organ_cells"]
    return max(cells.get(name, 0), cells.get(name.removesuffix("-memory"), 0))

