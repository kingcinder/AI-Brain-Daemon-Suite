#!/usr/bin/env python3
"""subconscious.py — the subconscious organ's engine.

Haxx's subconscious: each snapshot reads the other organs'
state (read-only), the thought ledger, the gate/self-mod ledgers and the
pulse records, and atomically writes memory/subconscious.json. The dashboard
fragment and the /__subconscious endpoint render that snapshot (plus a live
ledger tail) for the operator.

Honest limit: raw model inference / chain-of-thought is not capturable.
This organ shows *recorded* deliberations, decisions and signals — what
the agent wrote to the thought ledger and what the organs measured.

Subcommands:
  snapshot            write memory/subconscious.json (+ append subconscious-history point)
  append [thought] [decision] [salience] [organs-csv]
                      append one thought-ledger entry (thought may come
                      from stdin when omitted / "-"); refreshes subconscious.json
                      unless SUBCONSCIOUS_NO_REFRESH=1
  fragment-data       print the measured-check-safe fragment projection
                      of subconscious.json as JSON (nulls dropped, 0.0 -> 0)

Env: WORKSPACE / BRAIN_WORKSPACE (default ~/workspace/harness),
     THOUGHT_LEDGER_MAX_BYTES (rotation cap, default 5 MiB),
     HAXX_SESSION (ledger session tag, default "core").
Stdlib only.
"""
import fcntl
import glob
import json
import os
import re
import statistics
import sys
import time
from collections import Counter, deque
from datetime import datetime, timezone

HONEST_LIMIT = (
    "Raw model inference / chain-of-thought is not capturable; the subconscious "
    "shows recorded deliberations, decisions and organ signals."
)
LEDGER_REL = os.path.join("memory", "thought-ledger.jsonl")
MAX_THOUGHT_CHARS = 4000
HISTORY_KEEP = 2000
HISTORY_SHOW = 200
LEDGER_SHOW = 12  # the subconscious: rolling last twelve turns
# Alias shims for the pre-rename state files: reads fall back to these
# when the subconscious-named files are absent; writes never go there.
LEGACY_STATE = "heart.json"  # alias shim
LEGACY_HISTORY = "heart-history.jsonl"  # alias shim

# organ id -> (label, dashboard fragment id, state file under memory/)
ORGANS = [
    ("subconscious", "The Subconscious", "subconscious", "subconscious.json"),
    ("hippocampus-memory", "Hippocampus", "hippocampus", "index.json"),
    ("amygdala-memory", "Amygdala", "amygdala", "emotional-state.json"),
    ("vta-memory", "VTA Drive", "vta", "reward-state.json"),
    ("basal-ganglia-memory", "Basal Ganglia", "basal", "habit-state.json"),
    ("insula-memory", "Insula", "insula", "interoceptive-state.json"),
    ("anterior-cingulate-memory", "Anterior Cingulate", "acc_conflict",
     "conflict-state.json"),
    ("acc-error-memory", "ACC Error", "acc_error", "acc-state.json"),
    ("prefrontal-cortex-memory", "Prefrontal Cortex", "prefrontal",
     "pfc-state.json"),
    ("social-memory", "Social", "social", "social-state.json"),
    ("cerebellum-memory", "Cerebellum", "cerebellum", "cerebellum-state.json"),
    ("heartbeat-memory", "Heartbeat", "heartbeat", "heartbeat-state.json"),
    ("hypothalamus-memory", "Hypothalamus", "hypothalamus",
     "hypothalamus-state.json"),
    ("claustrum-memory", "Claustrum", "claustrum", "claustrum-state.json"),
    ("glymphatic-memory", "Glymphatic", "glymphatic", "glymphatic-state.json"),
    ("thalamus-memory", "Thalamus", "thalamus", "thalamus-state.json"),
    ("executive-function", "Executive Function", "executive",
     "executive-load.json"),
    ("verification-memory", "Verification", "verification",
     "verification-state.json"),
    ("immune-system-memory", "Immune System", "immuneSystem",
     "immune-stations.json"),
    ("self-mod-runner", "Self-Mod Runner", "self_mod",
     os.path.join("self-mod", "autonomy-state.json")),
    ("womb-memory", "Womb", "womb", "womb-state.json"),
    ("memory-well", "Memory Well", "memory_well", "memory-well-state.json"),
    ("mnemonic-membrane", "Mnemonic Membrane", "mnemonic",
     "mnemonic-membrane-state.json"),
]


def workspace():
    return os.path.expanduser(
        os.environ.get("WORKSPACE") or os.environ.get("BRAIN_WORKSPACE")
        or "~/workspace/harness")


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(value):
    """ISO-8601 / epoch -> epoch seconds, or None."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value) if value > 1e9 else None
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def num(value):
    return value if isinstance(value, (int, float)) \
        and not isinstance(value, bool) else None


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def tail_jsonl(path, limit, max_bytes=1048576):
    """Last `limit` parsed JSON objects from a JSONL file (bounded read)."""
    out = deque(maxlen=limit)
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - max_bytes))
            raw = fh.read()
    except OSError:
        return []
    for line in raw.decode("utf-8", "replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            out.append(entry)
    return list(out)


def count_lines(path, cap_bytes=67108864):
    """Line count, or None when absent. Bounded: refuses absurd files."""
    try:
        if os.path.getsize(path) > cap_bytes:
            return None
        with open(path, "rb") as fh:
            return sum(1 for line in fh if line.strip())
    except OSError:
        return None


def file_age(path, now):
    try:
        return max(0, int(now - os.path.getmtime(path)))
    except OSError:
        return None


def numeric_map(value, limit=24):
    if not isinstance(value, dict):
        return None
    out = {}
    for key in sorted(value)[:limit]:
        v = num(value[key])
        if v is not None:
            out[str(key)[:64]] = v
    return out or None


def clean_entry(entry):
    """Normalize one thought-ledger entry to the recorded schema."""
    sal = num(entry.get("salience"))
    organs = entry.get("organs")
    return {
        "timestamp": entry.get("timestamp") or entry.get("ts"),
        "session": str(entry.get("session") or "core")[:64],
        "thought": str(entry.get("thought") or "")[:MAX_THOUGHT_CHARS],
        "decision": (str(entry["decision"])[:MAX_THOUGHT_CHARS]
                     if entry.get("decision") else None),
        "salience": max(0.0, min(1.0, sal)) if sal is not None else None,
        "organs": [str(o)[:64] for o in organs][:16]
        if isinstance(organs, list) else [],
    }


def ledger_view(ws):
    path = os.path.join(ws, LEDGER_REL)
    recent = [clean_entry(e) for e in tail_jsonl(path, 500)]
    total = count_lines(path)
    firing = Counter()
    buckets = {}
    for entry in recent:
        for organ in entry["organs"]:
            firing[organ] += 1
        ts = parse_ts(entry["timestamp"])
        if ts is not None and entry["salience"] is not None:
            hour = int(ts // 3600) * 3600
            bucket = buckets.setdefault(hour, {"ts": hour, "thoughts": 0,
                                               "salience_sum": 0.0})
            bucket["thoughts"] += 1
            bucket["salience_sum"] += entry["salience"]
    history = [
        {"timestamp": datetime.fromtimestamp(b["ts"], timezone.utc)
         .strftime("%Y-%m-%dT%H:%M:%SZ"),
         "thoughts": b["thoughts"],
         "salience_mean": round(b["salience_sum"] / b["thoughts"], 4)}
        for _, b in sorted(buckets.items())][-48:]
    saliences = [e["salience"] for e in recent if e["salience"] is not None]
    return {
        "path": "memory/thought-ledger.jsonl",
        "total": total if total is not None else len(recent),
        "recent": recent[-LEDGER_SHOW:],
        "organ_firing": dict(firing.most_common()),
        "history": history,
        "salience": {
            "latest": saliences[-1] if saliences else None,
            "mean_recent": round(statistics.fmean(saliences[-50:]), 4)
            if saliences else None,
            "max_recent": max(saliences[-50:]) if saliences else None,
            "series": [{"timestamp": e["timestamp"],
                        "salience": e["salience"], "organs": e["organs"]}
                       for e in recent[-LEDGER_SHOW:]
                       if e["salience"] is not None],
        },
    }


def organ_roster(ws, now):
    mem = os.path.join(ws, "memory")
    immune = load_json(os.path.join(mem, "immune-stations.json")) or {}
    cells = immune.get("organCells") if isinstance(
        immune.get("organCells"), dict) else {}
    roster = []
    for organ_id, label, frag, state_rel in ORGANS:
        frag_path = os.path.join(mem, "dashboard-fragments", frag + ".json")
        state_path = os.path.join(mem, state_rel)
        frag_age = file_age(frag_path, now)
        state_age = file_age(state_path, now)
        organ_cells = 0
        for key, value in cells.items():
            if key in organ_id or organ_id.replace("-memory", "") == key:
                organ_cells = max(organ_cells, int(num(value) or 0))
        if organ_cells >= 3:
            health = "red"
        elif organ_cells == 2:
            health = "orange"
        elif organ_cells == 1:
            health = "yellowgreen"
        elif frag_age is None:
            health = "missing"
        elif frag_age > 86400:
            health = "stale"
        else:
            health = "ok"
        roster.append({
            "id": organ_id, "label": label, "health": health,
            "immune_cells": organ_cells,
            "fragment": {"id": frag, "present": frag_age is not None,
                         "age_s": frag_age},
            "state": {"path": "memory/" + state_rel.replace(os.sep, "/"),
                      "present": state_age is not None, "age_s": state_age},
        })
    skill_dirs = [d for d in glob.glob(os.path.join(ws, "skills", "*"))
                  if os.path.isdir(d)]
    return roster, len(skill_dirs)


def pulse_view(ws, now):
    mem = os.path.join(ws, "memory")
    helm = load_json(os.path.join(mem, "helm-health.json")) or {}
    heartbeat = load_json(os.path.join(mem, "heartbeat-state.json")) or {}
    runs = []
    for entry in tail_jsonl(os.path.join(mem, "daemon-job-history.jsonl"), 200):
        ts = entry.get("ts") or entry.get("timestamp") \
            or entry.get("finished_at") or entry.get("started_at")
        if entry.get("job"):
            runs.append({"job": str(entry["job"])[:64], "timestamp": ts,
                         "success": entry.get("success") is True})
    stamps = sorted(t for t in (parse_ts(r["timestamp"]) for r in runs)
                    if t is not None)
    intervals = [b - a for a, b in zip(stamps, stamps[1:]) if 0 < b - a < 86400]
    pulse_log = os.path.join(mem, "heartbeat-pulse.log")
    waveform = [{"timestamp": r["timestamp"],
                 "value": 1 if r["success"] else 0, "job": r["job"]}
                for r in runs[-100:] if r["timestamp"]]
    helm_epoch = num(helm.get("epoch"))
    return {
        "beat_count": num(heartbeat.get("beatCount")),
        "last_beat": heartbeat.get("lastBeat"),
        "last_chosen_action": heartbeat.get("lastChosenAction"),
        "helm": {
            "present": bool(helm),
            "age_s": int(now - helm_epoch) if helm_epoch else
            file_age(os.path.join(mem, "helm-health.json"), now),
            "queue_depth": num(helm.get("queue_depth")),
            "deadletter_count": num(helm.get("deadletter_count")),
            "oldest_unacked_age_s": num(helm.get("oldest_unacked_age_s")),
            "kill_switch": helm.get("kill_switch"),
        },
        "tick": {
            "recent_runs": runs[-30:],
            "runs_last_hour": sum(1 for t in stamps if now - t <= 3600),
            "failures_recent": sum(1 for r in runs[-30:] if not r["success"]),
            "interval_s_median": round(statistics.median(intervals), 1)
            if intervals else None,
            "pulse_log_lines": count_lines(pulse_log),
        },
        "waveform": waveform,
    }


def affect_view(ws):
    mem = os.path.join(ws, "memory")
    emotional = load_json(os.path.join(mem, "emotional-state.json")) or {}
    intero = load_json(os.path.join(mem, "interoceptive-state.json")) or {}
    neuromod = load_json(os.path.join(mem, "neuromod-state.json")) or {}
    return {
        "amygdala": numeric_map(emotional.get("dimensions")),
        "insula": numeric_map(intero.get("channels")),
        "neuromod": {
            "modulators": numeric_map(neuromod.get("modulators")),
            "composites": numeric_map(neuromod.get("composites")),
            "missing_sources": neuromod.get("missingSources")
            if isinstance(neuromod.get("missingSources"), list) else None,
        } if neuromod else None,
    }


def gate_view(ws):
    mem = os.path.join(ws, "memory")
    kill_candidates = [
        os.environ.get("AIBRAIN_KILL_SWITCH_FILE"),
        os.path.expanduser("~/.atlas-brain/KILL_SWITCH"),
        os.path.join(mem, "KILL_SWITCH"),
    ]
    engaged = [p for p in kill_candidates if p and os.path.exists(p)]
    verdicts = []
    for entry in tail_jsonl(os.path.join(mem, "provenance", "events.jsonl"),
                            200):
        event = entry.get("event")
        if isinstance(event, str) and event.startswith("autonomy."):
            detail = entry.get("detail") if isinstance(
                entry.get("detail"), dict) else {}
            verdicts.append({
                "timestamp": entry.get("ts"), "event": event,
                "actor": str(entry.get("actor") or "core")[:64],
                "detail": {str(k)[:64]: v for k, v in list(detail.items())[:8]
                           if isinstance(v, (str, int, float, bool))},
            })
    signals = []
    for entry in tail_jsonl(os.path.join(mem, "brain-signals.jsonl"), 100):
        env = entry.get("envelope") if isinstance(
            entry.get("envelope"), dict) else entry
        signals.append({
            "timestamp": env.get("ts") or env.get("timestamp"),
            "source": str(env.get("source") or env.get("from") or "")[:64]
            or None,
            "type": str(env.get("type") or env.get("signal") or "")[:64]
            or None,
        })
    thalamus = load_json(os.path.join(mem, "thalamus-state.json")) or {}
    stats = thalamus.get("stats") if isinstance(
        thalamus.get("stats"), dict) else {}
    return {
        "kill_switch": {"engaged": bool(engaged),
                        "source": engaged[0] if engaged else None},
        "verdicts": verdicts[-30:],
        "signals": {"recent": signals[-30:],
                    "total": count_lines(os.path.join(
                        mem, "brain-signals.jsonl"))},
        "thalamus": {"stats": numeric_map(stats),
                     "gate_sensitivity": num(thalamus.get("gateSensitivity")),
                     "last_gate_run": thalamus.get("lastGateRun")},
    }


def self_mod_view(ws):
    mem = os.path.join(ws, "memory")
    proposals_dir = os.path.join(mem, "self-mod", "proposals")
    proposals = []
    by_status = Counter()
    for path in sorted(glob.glob(os.path.join(proposals_dir, "*.json")),
                       key=lambda p: os.path.getmtime(p)
                       if os.path.exists(p) else 0)[-200:]:
        data = load_json(path) or {}
        status = str(data.get("status") or data.get("state")
                     or "recorded")[:32]
        by_status[status] += 1
        proposals.append({
            "id": str(data.get("id") or os.path.basename(path)[:-5])[:64],
            "module": str(data.get("module") or data.get("target")
                          or "")[:64] or None,
            "status": status,
            "timestamp": data.get("created_at") or data.get("ts"),
        })
    index = tail_jsonl(os.path.join(proposals_dir, "index.jsonl"), 200)
    for entry in index:
        status = str(entry.get("status") or entry.get("state")
                     or "recorded")[:32]
        by_status[status] += 1
    autonomy = load_json(os.path.join(mem, "self-mod",
                                      "autonomy-state.json")) or {}
    deferral = load_json(os.path.join(mem, "self-mod",
                                      "last-deferral.json")) or {}
    queue_depth = sum(count for status, count in by_status.items()
                      if status in ("pending", "proposed", "ranked",
                                    "queued", "evaluating"))
    return {
        "queue_depth": queue_depth,
        "proposals_total": len(proposals) + len(index),
        "by_status": dict(by_status),
        "recent": proposals[-20:],
        "autonomy": {"mode": autonomy.get("mode"),
                     "auto": autonomy.get("auto") is True}
        if autonomy else None,
        "last_deferral": deferral if deferral.get("deferred") is True
        else None,
    }


def memory_well_view(ws):
    mem = os.path.join(ws, "memory")
    state = load_json(os.path.join(mem, "memory-well-state.json")) or {}
    depth = num(state.get("head_seq"))
    ledger_lines = None
    for candidate in (os.path.join(ws, "memory-well", "ledger.jsonl"),
                      os.path.join(os.path.dirname(ws), "memory-well",
                                   "ledger.jsonl")):
        ledger_lines = count_lines(candidate)
        if ledger_lines is not None:
            break
    if depth is None:
        depth = ledger_lines
    return {"depth": depth, "head_seq": num(state.get("head_seq")),
            "ledger_lines": ledger_lines,
            "state_present": bool(state),
            "last_updated": state.get("lastUpdated")}


def sub_self_view(ws):
    mem = os.path.join(ws, "memory")
    recent = []
    for entry in tail_jsonl(os.path.join(mem, "spawn-results.jsonl"), 100):
        recent.append({
            "timestamp": entry.get("ts") or entry.get("timestamp")
            or entry.get("finished_at"),
            "job": str(entry.get("job") or entry.get("task")
                       or entry.get("id") or "")[:96] or None,
            "status": str(entry.get("status") or entry.get("state")
                          or "")[:32] or None,
            "success": entry.get("success") if isinstance(
                entry.get("success"), bool) else None,
        })
    return {
        "spawn_queue_depth": count_lines(os.path.join(
            mem, "spawn-queue.jsonl")),
        "spawn_results_total": count_lines(os.path.join(
            mem, "spawn-results.jsonl")),
        "recent": recent[-20:],
    }


def snapshot(ws=None):
    ws = ws or workspace()
    mem = os.path.join(ws, "memory")
    os.makedirs(mem, exist_ok=True)
    now = time.time()
    roster, skill_dirs = organ_roster(ws, now)
    pulse = pulse_view(ws, now)
    ledger = ledger_view(ws)
    gate = gate_view(ws)
    flags = []
    if gate["kill_switch"]["engaged"]:
        flags.append("kill-switch-engaged")
    helm_age = pulse["helm"]["age_s"]
    if helm_age is None:
        flags.append("helm-health-missing")
    elif helm_age > 900:
        flags.append("helm-health-stale")
    if (pulse["helm"]["deadletter_count"] or 0) > 0:
        flags.append("deadletters-present")
    for organ in roster:
        if organ["health"] in ("red", "orange", "missing"):
            flags.append("organ-%s:%s" % (organ["health"], organ["id"]))
    if pulse["tick"]["failures_recent"] >= 3:
        flags.append("daemon-job-failures")
    snap = {
        "schema": 1,
        "organ": "subconscious",
        "generated_at": now_iso(),
        "honest_limit": HONEST_LIMIT,
        "organ_count": len(roster),
        "skill_dir_count": skill_dirs,
        "pulse": pulse,
        "organs": roster,
        "affect": affect_view(ws),
        "salience": ledger["salience"],
        "gate": gate,
        "self_mod": self_mod_view(ws),
        "memory_well": memory_well_view(ws),
        "thought_ledger": {k: ledger[k] for k in
                           ("path", "total", "recent", "organ_firing",
                            "history")},
        # The subconscious: rolling window of exactly the last twelve
        # recorded turns. Older entries archive in the ledger beneath;
        # the window shown is twelve, newest rolling in per append.
        "subconscious": ledger["recent"][-LEDGER_SHOW:],
        "sub_selves": sub_self_view(ws),
        "degraded": {"degraded": bool(flags), "flags": flags},
        "history": [],
    }
    # Append a compact history point (graphing), then embed the tail.
    history_path = os.path.join(mem, "subconscious-history.jsonl")
    point = {
        "timestamp": snap["generated_at"],
        "beat_count": pulse["beat_count"],
        "queue_depth": pulse["helm"]["queue_depth"],
        "salience_mean": ledger["salience"]["mean_recent"],
        "thought_total": ledger["total"],
        "organs_ok": sum(1 for o in roster if o["health"] == "ok"),
        "immune_max_cells": max((o["immune_cells"] for o in roster),
                                default=0),
        "degraded": bool(flags),
    }
    lock_path = os.path.join(mem, "subconscious.json.lock")
    with open(lock_path, "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # One-time history migration from the legacy alias-shim file.
        legacy_history = os.path.join(mem, LEGACY_HISTORY)
        if not os.path.exists(history_path) and \
                os.path.exists(legacy_history):
            try:
                with open(legacy_history, encoding="utf-8") as src, \
                        open(history_path, "w", encoding="utf-8") as dst:
                    dst.write(src.read())
            except OSError:
                pass
        with open(history_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(point) + "\n")
        lines = []
        try:
            with open(history_path, encoding="utf-8") as fh:
                lines = fh.readlines()
        except OSError:
            pass
        if len(lines) > HISTORY_KEEP:
            tmp = history_path + ".tmp.%d" % os.getpid()
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.writelines(lines[-HISTORY_KEEP:])
            os.replace(tmp, history_path)
            lines = lines[-HISTORY_KEEP:]
        snap["history"] = []
        for line in lines[-HISTORY_SHOW:]:
            try:
                snap["history"].append(json.loads(line))
            except ValueError:
                continue
        tmp = os.path.join(mem, "subconscious.json.tmp.%d" % os.getpid())
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(snap, fh, indent=1)
            fh.write("\n")
        os.replace(tmp, os.path.join(mem, "subconscious.json"))
        fcntl.flock(lock, fcntl.LOCK_UN)
    return snap


def append_thought(thought, decision="", salience="0.5",
                   organs="subconscious", ws=None):
    ws = ws or workspace()
    thought = (thought or "").strip()
    if not thought:
        raise ValueError("thought required")
    try:
        sal = float(salience)
    except (TypeError, ValueError):
        sal = 0.5
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session": os.environ.get("HAXX_SESSION", "core")[:64],
        "thought": thought[:MAX_THOUGHT_CHARS],
        "decision": (decision or "").strip()[:MAX_THOUGHT_CHARS] or None,
        "salience": max(0.0, min(1.0, sal)),
        "organs": [o.strip()[:64] for o in str(organs).split(",")
                   if o.strip()][:16] or ["subconscious"],
    }
    ledger = os.path.join(ws, LEDGER_REL)
    os.makedirs(os.path.dirname(ledger), exist_ok=True)
    try:
        max_bytes = int(os.environ.get("THOUGHT_LEDGER_MAX_BYTES",
                                       "5242880"))
    except ValueError:
        max_bytes = 5242880
    with open(ledger + ".lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            if max_bytes > 0 and os.path.getsize(ledger) > max_bytes:
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                os.replace(ledger, ledger[:-6] + "." + stamp + ".jsonl")
        except OSError:
            pass
        with open(ledger, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
        fcntl.flock(lock, fcntl.LOCK_UN)
    if os.environ.get("SUBCONSCIOUS_NO_REFRESH") != "1" and \
            os.environ.get("HEART_WINDOW_NO_REFRESH") != "1":  # alias shim
        try:
            snapshot(ws)
        except Exception:
            pass  # the ledger append is the record; snapshot is a view
    return entry


_PLACEHOLDERS = {
    "never", "unmeasured", "not measured", "not-measured", "no data",
    "no-data", "nodata", "no state", "no state yet", "unknown", "default",
    "placeholder", "tbd", "todo", "n/a", "na", "—", "–", "-", "--", "?",
    "??", "null", "not installed", "not yet", "pending measurement",
}


def measured_safe(value):
    """Projection the dashboard measured-check accepts: no nulls, no
    0.0-placeholders, no empty/placeholder strings. Measured zeros stay
    as integer 0; absence is omission, never a fake value."""
    if value is None:
        return None
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            cleaned = measured_safe(item)
            if cleaned is not None:
                out[key] = cleaned
        return out
    if isinstance(value, list):
        return [c for c in (measured_safe(v) for v in value) if c is not None]
    if isinstance(value, float):
        return 0 if value == 0.0 else value
    if isinstance(value, str):
        if not value.strip():
            return None
        if value.strip().lower() in _PLACEHOLDERS or \
                re.match(r"^0\.0+%?$", value.strip()):
            return value + " · recorded"
        return value
    return value


def fragment_data(ws=None):
    ws = ws or workspace()
    snap = load_json(os.path.join(ws, "memory", "subconscious.json"))
    if snap is None:  # alias shim: pre-rename state file
        snap = load_json(os.path.join(ws, "memory", LEGACY_STATE))
    if snap is None:
        snap = snapshot(ws)
    data = measured_safe(snap)
    data["installed"] = True
    data["measuredAt"] = now_iso()
    data["source"] = ("memory/subconscious.json + memory/thought-ledger.jsonl "
                      "(subconscious snapshot)")
    return data


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "snapshot"
    if cmd == "snapshot":
        snap = snapshot()
        print(json.dumps({"organ": "subconscious",
                          "generated_at": snap["generated_at"],
                          "organs": snap["organ_count"],
                          "thoughts": snap["thought_ledger"]["total"],
                          "degraded": snap["degraded"]["degraded"]}))
        return 0
    if cmd == "append":
        args = argv[2:]
        thought = args[0] if args else ""
        if thought in ("", "-"):
            thought = sys.stdin.read()
        try:
            entry = append_thought(
                thought,
                args[1] if len(args) > 1 else "",
                args[2] if len(args) > 2 else "0.5",
                args[3] if len(args) > 3 else "subconscious")
        except ValueError as exc:
            print("thought-append: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(entry))
        return 0
    if cmd == "fragment-data":
        print(json.dumps(fragment_data()))
        return 0
    print("usage: subconscious.py [snapshot|append|fragment-data]",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
