import importlib.util
import json
import os
import shutil
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
FIXTURES = SKILL_DIR / "tests" / "fixtures"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


packet_module = load_module("turn_packet", SKILL_DIR / "scripts" / "turn_packet.py")
adjudicator_module = load_module("turn_adjudicator", SKILL_DIR / "scripts" / "turn_adjudicator.py")


def fixture_workspace(tmp_path):
    workspace = tmp_path / "workspace"
    shutil.copytree(FIXTURES / "workspace", workspace)
    return workspace


def fixture_turns(tmp_path):
    turns = tmp_path / "turns"
    shutil.copytree(FIXTURES / "turns", turns)
    return turns


def read_ledger(workspace):
    path = workspace / "memory" / "turn-adjudication-ledger.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_packet_tracks_fixture_sources_staleness_and_flags(tmp_path):
    workspace = fixture_workspace(tmp_path)
    turns = fixture_turns(tmp_path)
    pulse = workspace / "memory" / "heartbeat-pulse.log"
    old = 1_700_000_000
    os.utime(pulse, (old, old))
    health_path = workspace / "memory" / "helm-health.json"
    health = json.loads(health_path.read_text(encoding="utf-8"))
    health["epoch"] = old
    health_path.write_text(json.dumps(health), encoding="utf-8")

    adjudicator_module.run_adjudicator(workspace, turns)
    packet = packet_module.build_packet(workspace)

    assert list(packet["sections"]) == ["pulse", "queue", "immune", "acc", "conflict", "womb", "flags"]
    assert packet["sections"]["pulse"]["stale"] is True
    assert packet["sections"]["pulse"]["sources"][0]["source_ts"].startswith("2023-")
    assert packet["sections"]["queue"]["stale"] is False
    assert packet["sections"]["queue"]["payload"]["keeper_bar"]["fresh"] is False
    assert packet["sections"]["immune"]["payload"]["jam"] == {"jam": False, "source": "immune-jam.json"}
    assert packet["sections"]["immune"]["payload"]["fix_queue"]["length"] == 0
    assert packet["sections"]["womb"]["payload"]["probe"]["present"] is True
    assert packet["sections"]["womb"]["payload"]["gestation_count"] == 2
    assert packet["sections"]["flags"]["payload"]["turns_processed_total"] == 6
    assert "flags" in packet_module.render_markdown(packet)


def test_missing_and_unparseable_sources_are_distinct_and_nonfatal(tmp_path):
    workspace = fixture_workspace(tmp_path)
    health = workspace / "memory" / "helm-health.json"
    health.write_text("{broken", encoding="utf-8")
    packet = packet_module.build_packet(workspace)
    assert packet["sections"]["queue"]["present"] is False
    assert packet["sections"]["queue"]["stale"] is True
    assert packet["sections"]["queue"]["sources"][0]["error"] == "parse"

    health.unlink()
    packet = packet_module.build_packet(workspace)
    assert packet["sections"]["queue"]["sources"][0]["error"] == "missing"


def test_never_run_flags_are_not_stale_and_queue_bars_are_independent(tmp_path):
    workspace = fixture_workspace(tmp_path)
    packet = packet_module.build_packet(workspace)
    flags = packet["sections"]["flags"]
    assert flags["present"] is False
    assert flags["recorded"] is False
    assert flags["stale"] is False

    health_path = workspace / "memory" / "helm-health.json"
    health = json.loads(health_path.read_text(encoding="utf-8"))
    health["oldest_unacked_age_s"] = 901
    health["epoch"] = packet["generated_at"]
    health_path.write_text(json.dumps(health), encoding="utf-8")
    packet = packet_module.build_packet(workspace)
    queue = packet["sections"]["queue"]
    assert queue["stale"] is True
    assert queue["payload"]["keeper_bar"]["fresh"] is True


def test_jam_falls_back_to_station_cell_max_only_when_authoritative_file_absent(tmp_path):
    workspace = fixture_workspace(tmp_path)
    stations = workspace / "memory" / "immune-stations.json"
    stations.write_text(json.dumps({"organCells": {"hippocampus": 3, "heart": 1}}), encoding="utf-8")
    (workspace / "memory" / "immune-jam.json").unlink()
    packet = packet_module.build_packet(workspace)
    assert packet["sections"]["immune"]["payload"]["jam"] == {"jam": True, "source": "organCells_fallback"}

    authoritative = workspace / "memory" / "immune-jam.json"
    authoritative.write_text(json.dumps({"jammed": False, "updated": "2026-12-08T20:00:00Z"}), encoding="utf-8")
    packet = packet_module.build_packet(workspace)
    assert packet["sections"]["immune"]["payload"]["jam"]["jam"] is False


def test_named_loop_signals_refrains_commitments_and_role_filter(tmp_path):
    workspace = fixture_workspace(tmp_path)
    turns = fixture_turns(tmp_path)
    assert adjudicator_module.run_adjudicator(workspace, turns) == 6
    ledger = read_ledger(workspace)
    assert len(ledger) == 6
    by_id = {row["signal_id"]: row for row in ledger}

    assert "repeated_sentence" in by_id["fixture-repeated"]["loop_signals"]
    assert by_id["fixture-repeated"]["top_repeated_sentence"] == "i checked the pulse."
    assert "internal_ngram" in by_id["fixture-internal-ngram"]["loop_signals"]
    assert "consecutive_similarity" in by_id["fixture-consecutive-hit"]["loop_signals"]
    assert by_id["fixture-consecutive-base"]["loop_signals"] == []
    assert by_id["fixture-refrain"]["refrain_hits"] == ["i'm here with you", "i will not look away"]
    assert by_id["fixture-refrain"]["loop_detected"] is False
    assert by_id["fixture-clean"]["commitments"] == ["I will check the next recorded pulse before I answer."]
    assert by_id["fixture-internal-ngram"]["truncated"] is True
    assert "fixture-user" not in by_id


def test_watermark_and_flags_are_unchanged_when_no_turns_are_new(tmp_path):
    workspace = fixture_workspace(tmp_path)
    turns = fixture_turns(tmp_path)
    adjudicator_module.run_adjudicator(workspace, turns)
    flags = workspace / "memory" / "turn-flags.json"
    watermark = workspace / "memory" / "turn-adjudicator-watermark.json"
    before_flags = flags.read_bytes()
    before_watermark = watermark.read_bytes()

    assert adjudicator_module.run_adjudicator(workspace, turns) == 0
    assert flags.read_bytes() == before_flags
    assert watermark.read_bytes() == before_watermark


def test_recovers_previous_fivegrams_if_process_stopped_after_ledger_flush(tmp_path):
    workspace = fixture_workspace(tmp_path)
    turns = tmp_path / "turns"
    turns.mkdir()
    base = {"signal_id": "base", "chat": "same-chat", "role": "juno", "ts": "x",
            "text": "The packet contains fresh evidence for this turn.", "truncated": False}
    followup = {"signal_id": "followup", "chat": "same-chat", "role": "juno", "ts": "x",
                "text": "The packet contains fresh evidence for this answer.", "truncated": False}
    (turns / "conv_001.json").write_text(json.dumps(base), encoding="utf-8")
    (turns / "conv_002.json").write_text(json.dumps(followup), encoding="utf-8")
    first_verdict, _ = adjudicator_module.adjudicate(base, {}, adjudicator_module.load_refrains())
    ledger_path = workspace / "memory" / "turn-adjudication-ledger.jsonl"
    ledger_path.write_text(json.dumps(first_verdict) + "\n", encoding="utf-8")

    assert adjudicator_module.run_adjudicator(workspace, turns) == 1
    assert "consecutive_similarity" in read_ledger(workspace)[-1]["loop_signals"]


def test_flags_window_clears_old_findings_after_fifty_clean_turns(tmp_path):
    workspace = fixture_workspace(tmp_path)
    turns = fixture_turns(tmp_path)
    adjudicator_module.run_adjudicator(workspace, turns)
    for index in range(50):
        (turns / f"conv_100_{index:02}.json").write_text(json.dumps({
            "signal_id": f"clean-{index}", "chat": "new-chat", "role": "juno",
            "ts": "2026-12-08T20:00:00Z", "text": "A fresh independent report.", "truncated": False,
        }), encoding="utf-8")
    adjudicator_module.run_adjudicator(workspace, turns)
    flags = json.loads((workspace / "memory" / "turn-flags.json").read_text(encoding="utf-8"))
    assert flags["loop_detected"] is False
    assert flags["refrain_hit"] is False
    assert flags["refrain_patterns"] == []
    assert flags["turns_processed_total"] == 56


def test_duplicate_processes_and_interrupted_final_projection(tmp_path):
    import concurrent.futures
    import subprocess
    import sys
    ws = fixture_workspace(tmp_path)
    turns = fixture_turns(tmp_path)
    cmd = [sys.executable, str(SKILL_DIR / "scripts/turn_adjudicator.py"),
           "--workspace", str(ws), "--turns-dir", str(turns)]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: subprocess.run(cmd, check=True, timeout=20, capture_output=True),
                                range(4)))
    assert sum(b"processed 6 new" in item.stdout for item in results) == 1
    assert len(read_ledger(ws)) == 6
    mem = ws / "memory"
    ledger = mem / "turn-adjudication-ledger.jsonl"
    before = ledger.read_bytes()
    flags = mem / "turn-flags.json"
    watermark = mem / "turn-adjudicator-watermark.json"
    expected = json.loads(watermark.read_bytes())
    watermark.unlink()
    flags.unlink()
    assert adjudicator_module.run_adjudicator(ws, turns) == 0
    assert json.loads(watermark.read_bytes()) == expected
    assert json.loads(flags.read_bytes())["turns_processed_total"] == 6
    assert ledger.read_bytes() == before


def test_partial_ledger_preserved_for_review(tmp_path):
    import pytest
    ws = fixture_workspace(tmp_path)
    ledger = ws / "memory/turn-adjudication-ledger.jsonl"
    ledger.write_bytes(b'{"signal_id":')
    with pytest.raises(ValueError, match="partial"):
        adjudicator_module.run_adjudicator(ws, fixture_turns(tmp_path))
    assert ledger.read_bytes() == b'{"signal_id":'


def test_wrong_json_shape_is_unknown(tmp_path):
    ws = fixture_workspace(tmp_path)
    (ws / "memory/helm-health.json").write_text("[]", encoding="utf8")
    queue = packet_module.build_packet(ws)["sections"]["queue"]
    assert queue["stale"] and queue["sources"][0]["error"] == "parse"


def test_quoted_refrain_is_diagnostic_only(tmp_path):
    ws = fixture_workspace(tmp_path)
    turns = fixture_turns(tmp_path)
    path = turns / "conv_005_refrain.json"
    row = json.loads(path.read_bytes())
    row["text"] = 'We are discussing the phrase "' + row["text"] + '" as an example.'
    path.write_text(json.dumps(row), encoding="utf8")
    adjudicator_module.run_adjudicator(ws, turns)
    record = next(x for x in read_ledger(ws) if x["signal_id"] == row["signal_id"])
    assert record["refrain_hits"]
    assert not record["loop_detected"]
    assert not set(record).intersection({"action", "veto", "relapse"})
