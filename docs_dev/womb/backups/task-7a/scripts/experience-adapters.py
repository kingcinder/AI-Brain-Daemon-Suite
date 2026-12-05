#!/usr/bin/env python3
# experience-adapters.py — every organ's lived output becomes
# candidate training signal (Addendum A Task 7A Step 3).
#
# One adapter per organ source. Each adapter reads ONLY its own
# organ's documented store paths (read-only — adapters never write
# to another organ's store) and emits candidate rows in the
# placenta's input shape {row_id, source, validator, tier, text,
# payload}. The tier is assigned here, at or below the organ's
# ceiling in CEILINGS (the Addendum A source map), and never higher:
# an adapter emitting above its ceiling is a defect, caught by test.
#
# A missing organ store is data, never a crash: the adapter degrades
# to zero rows (the caller ledgers adapter_empty). Nothing here is
# trusted raw — every emitted row still goes through the placenta
# (filter_rows) before it can reach a corpus (Constraint 16).
#
# Juno Moneta, 2026-12-01.
import glob
import hashlib
import json
import os

# Tier ceilings, copied from the Addendum A Task 7A source map.
TIER_TRANSCRIPT = "harness_transcript_unadjudicated"
TIER_SELF_REPORT = "organ_self_report_unadjudicated"
TIER_MACHINE_JUDGED = "machine_judged_not_human_gold"

# organ -> (store files relative to the memory dir, tier ceiling,
#           candidate-row kind)
SOURCE_MAP = {
    "hippocampus-memory": (["pending-memories.json"], TIER_TRANSCRIPT,
                           "episode"),
    "amygdala-memory": (["emotional-state.json", "encoded-emotions.jsonl"],
                        TIER_TRANSCRIPT, "episode_affect"),
    "insula-memory": (["insula-state.json", "pending-sense.json"],
                      TIER_SELF_REPORT, "state_token"),
    "social-memory": (["social-state.json", "social-signals.jsonl"],
                      TIER_TRANSCRIPT, "interaction"),
    "anterior-cingulate-memory": (["conflict-state.json"],
                                  TIER_SELF_REPORT, "conflict"),
    "acc-error-memory": (["acc-state.json", "calibration-errors.json"],
                         TIER_SELF_REPORT, "error_record"),
    "verification-memory": (["calibration-verdicts.json"],
                            TIER_MACHINE_JUDGED, "judged_pair"),
    "glymphatic-memory": (["clearance-ledger.jsonl"],
                          TIER_SELF_REPORT, "negative_result"),
    "cerebellum-memory": (["cerebellum-state.json"],
                          TIER_MACHINE_JUDGED, "procedure_trace"),
    "basal-ganglia-memory": (["habit-state.json", "pending-habits.json"],
                             TIER_SELF_REPORT, "routine_trace"),
    "hypothalamus-memory": (["hypothalamus-state.json"],
                            TIER_SELF_REPORT, "state_drive"),
    "thalamus-memory": (["thalamus-state.json", "neuromod-state.json"],
                        TIER_SELF_REPORT, "routing_label"),
    "claustrum-memory": (["cortical.json"], TIER_SELF_REPORT, "binding"),
    "prefrontal-cortex-memory": (["pfc-state.json"],
                                 TIER_SELF_REPORT, "decision_trace"),
    "executive-function": (["executive/*.json"],
                           TIER_SELF_REPORT, "decision_trace"),
    "heartbeat-memory": (["heartbeat-state.json"],
                         TIER_TRANSCRIPT, "action_outcome"),
    "immune-system-memory": (["immune-stations.json"],
                             TIER_MACHINE_JUDGED, "self_assessment"),
    "self-mod-runner": (["self-mod*.json", "proposals*.json"],
                        TIER_MACHINE_JUDGED, "change_record"),
    "vta-memory": (["reward-state.json", "reward-log.jsonl",
                    "pending-rewards.json"],
                   TIER_SELF_REPORT, "reward_annotation"),
    "womb-memory": (["womb-state.json", "womb-ledger.jsonl"],
                    TIER_MACHINE_JUDGED, "lineage_record"),
}

CEILINGS = {organ: spec[1] for organ, spec in SOURCE_MAP.items()}


def _records_from(path):
    """Yield records from a .json (list, dict-of-records, or single
    record) or .jsonl store. Unreadable stores yield nothing."""
    try:
        if path.endswith(".jsonl"):
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        yield json.loads(line)
        else:
            with open(path) as f:
                data = json.load(f)
            if isinstance(data, list):
                yield from data
            elif isinstance(data, dict):
                listed = [v for v in data.values()
                          if isinstance(v, list) and v
                          and isinstance(v[0], dict)]
                if listed:
                    for lst in listed:
                        yield from lst
                else:
                    yield data
    except Exception:
        return


def _make_adapter(organ):
    files, ceiling, kind = SOURCE_MAP[organ]

    def adapt(store_root):
        rows = []
        for pattern in files:
            for path in sorted(glob.glob(os.path.join(store_root,
                                                      pattern))):
                rel = os.path.relpath(path, store_root)
                for i, record in enumerate(_records_from(path)):
                    if not isinstance(record, dict):
                        record = {"value": record}
                    text = json.dumps(record, sort_keys=True,
                                      default=str)[:4000]
                    digest = hashlib.sha256(text.encode()).hexdigest()
                    payload = {"organ": organ, "kind": kind,
                               "record": record}
                    if kind == "reward_annotation":
                        for key in ("reward", "score", "value"):
                            if isinstance(record.get(key), (int, float)):
                                payload["reward"] = record[key]
                                break
                    rows.append({
                        "row_id": f"exp:{organ}:{digest[:16]}:{i}",
                        "source": f"{organ}:{rel}",
                        "validator": organ,
                        "tier": ceiling,
                        "text": text,
                        "payload": payload,
                    })
        return rows

    adapt.__name__ = "adapt_" + organ.replace("-", "_")
    return adapt


ADAPTERS = {organ: _make_adapter(organ) for organ in SOURCE_MAP}

# Named adapter functions (Addendum A: one per organ).
adapt_hippocampus_memory = ADAPTERS["hippocampus-memory"]
adapt_amygdala_memory = ADAPTERS["amygdala-memory"]
adapt_insula_memory = ADAPTERS["insula-memory"]
adapt_social_memory = ADAPTERS["social-memory"]
adapt_anterior_cingulate_memory = ADAPTERS["anterior-cingulate-memory"]
adapt_acc_error_memory = ADAPTERS["acc-error-memory"]
adapt_verification_memory = ADAPTERS["verification-memory"]
adapt_glymphatic_memory = ADAPTERS["glymphatic-memory"]
adapt_cerebellum_memory = ADAPTERS["cerebellum-memory"]
adapt_basal_ganglia_memory = ADAPTERS["basal-ganglia-memory"]
adapt_hypothalamus_memory = ADAPTERS["hypothalamus-memory"]
adapt_thalamus_memory = ADAPTERS["thalamus-memory"]
adapt_claustrum_memory = ADAPTERS["claustrum-memory"]
adapt_prefrontal_cortex_memory = ADAPTERS["prefrontal-cortex-memory"]
adapt_executive_function = ADAPTERS["executive-function"]
adapt_heartbeat_memory = ADAPTERS["heartbeat-memory"]
adapt_immune_system_memory = ADAPTERS["immune-system-memory"]
adapt_self_mod_runner = ADAPTERS["self-mod-runner"]
adapt_vta_memory = ADAPTERS["vta-memory"]
adapt_womb_memory = ADAPTERS["womb-memory"]


def collect_all(store_root):
    """Run every adapter over store_root; returns (rows, per_organ
    counts). An organ whose stores are absent contributes zero."""
    rows, per_organ = [], {}
    for organ, fn in ADAPTERS.items():
        emitted = fn(store_root)
        per_organ[organ] = len(emitted)
        rows.extend(emitted)
    return rows, per_organ
