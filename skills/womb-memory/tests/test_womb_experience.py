#!/usr/bin/env python3
# test_womb_experience.py — Addendum A Task 7A Steps 1 & 6:
# experience integration + the consolidation cycle. Fixture organ
# stores in a tmp memory dir; the placenta, adapters, and
# consolidation all actually run.
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SCRIPTS, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


adapters = _load("experience_adapters", "experience-adapters.py")
cons = _load("consolidate", "consolidate.py")

ASLEEP = "2026-12-02T03:00:00Z"
ACTIVE = "2026-12-02T15:00:00Z"


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f)


def fixture_mem(tmp_path, extra_episodes=0):
    mem = tmp_path / "memory"
    mem.mkdir(parents=True, exist_ok=True)
    episodes = [{"event": f"episode {i}", "outcome": "recorded"}
                for i in range(3 + extra_episodes)]
    _write(str(mem / "pending-memories.json"), episodes)
    _write(str(mem / "emotional-state.json"),
           {"valence": 0.4, "arousal": 0.6, "named_emotion": "focus"})
    _write(str(mem / "calibration-verdicts.json"),
           [{"artefact": "organ-x", "verdict": "pass",
             "criterion": "bar"}])
    _write(str(mem / "womb-state.json"),
           {"gestations": [], "totals": {"gestationsAdmitted": 0,
                                         "rounds": 0},
            "version": 1})
    # Sealed screen present: the placenta fails closed without
    # fingerprints, so consolidation fixtures must seed them.
    pf = _load("placenta_filter", "placenta-filter.py")
    sealed = pf.shingle_hashes(
        "a sealed passage that no fixture organ row resembles at all")
    _write(str(mem / "womb-sealed-fingerprints.jsonl"),
           json.dumps({"shingles": sorted(sealed)}) + "\n")
    return mem


def test_every_organ_has_an_adapter():
    expected = {
        "acc-error-memory", "amygdala-memory",
        "anterior-cingulate-memory", "basal-ganglia-memory",
        "cerebellum-memory", "claustrum-memory", "executive-function",
        "glymphatic-memory", "heartbeat-memory", "hippocampus-memory",
        "hypothalamus-memory", "immune-system-memory", "insula-memory",
        "prefrontal-cortex-memory", "self-mod-runner", "social-memory",
        "thalamus-memory", "verification-memory", "vta-memory",
        "womb-memory"}
    assert set(adapters.ADAPTERS.keys()) == expected
    assert set(adapters.CEILINGS.keys()) == expected


def test_adapter_rows_carry_tier_and_provenance(tmp_path):
    mem = fixture_mem(tmp_path)
    rows, per_organ = adapters.collect_all(str(mem))
    assert per_organ["hippocampus-memory"] == 3
    assert rows, "fixture organs emitted nothing"
    for row in rows:
        organ = row["payload"]["organ"]
        assert row["source"].startswith(organ + ":")
        assert row["validator"] == organ
        assert row["tier"] == adapters.CEILINGS[organ], \
            f"{organ} emitted above its ceiling"
        assert row["row_id"] and row["text"]


def test_no_raw_path_to_corpus(tmp_path):
    mem = fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    # A raw inbox row with no provenance (no validator) must be
    # refused by the placenta and absent from the corpus.
    exp_dir = os.path.join(corpus_root, "experience")
    os.makedirs(exp_dir, exist_ok=True)
    with open(os.path.join(exp_dir, "inbox.jsonl"), "a") as f:
        f.write(json.dumps({"row_id": "raw-smuggled-1",
                            "source": "hippocampus-memory:x",
                            "tier": "harness_transcript_unadjudicated",
                            "text": "smuggled without a validator"}) + "\n")
    result = cons.consolidate(str(mem / "womb-state.json"), corpus_root,
                              ASLEEP)
    assert result["trigger"] == "circadian"
    vdir = os.path.join(exp_dir, result["corpus_version"])
    corpus_text = open(os.path.join(vdir, "rows.jsonl")).read()
    assert "raw-smuggled-1" not in corpus_text
    rejected = open(os.path.join(exp_dir, "rejected.jsonl")).read()
    assert "raw-smuggled-1" in rejected


def test_consolidation_versions_and_counts(tmp_path):
    mem = fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    r1 = cons.consolidate(str(mem / "womb-state.json"), corpus_root,
                          ASLEEP)
    assert r1["corpus_version"] == "v1"
    assert r1["consolidated_rows"] > 0
    assert sum(r1["per_organ"].values()) == r1["consolidated_rows"]
    manifest = json.load(open(os.path.join(
        corpus_root, "experience", "v1", "manifest.json")))
    assert manifest["consolidated_rows"] == r1["consolidated_rows"]
    assert sum(manifest["per_organ"].values()) == \
        manifest["consolidated_rows"]
    # Second cycle with new lived experience -> v2, v1 untouched.
    fixture_mem(tmp_path, extra_episodes=2)
    r2 = cons.consolidate(str(mem / "womb-state.json"), corpus_root,
                          ASLEEP)
    assert r2["corpus_version"] == "v2"
    assert r2["consolidated_rows"] > 0


def test_replay_fraction_floor(tmp_path):
    mem = fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    cons.consolidate(str(mem / "womb-state.json"), corpus_root, ASLEEP)
    fixture_mem(tmp_path, extra_episodes=2)
    r2 = cons.consolidate(str(mem / "womb-state.json"), corpus_root,
                          ASLEEP)
    assert r2["replay_fraction"] >= 0.20, r2
    mix = json.load(open(os.path.join(
        corpus_root, "experience", "v2", "mix-manifest.json")))
    assert mix["replay_fraction"] >= 0.20
    assert cons.validate_mix({**mix, "anchor_declared": False}) == []
    # A hand-broken mix below the floor fails validation.
    broken = dict(mix, replay_fraction=0.05)
    assert cons.validate_mix(broken) != []


def test_anchor_floor_enforced_in_mix_validation():
    manifest = {"prior_rows_available": 10, "replay_fraction": 0.25,
                "anchor_declared": True, "anchor_fraction": 0.10}
    errors = cons.validate_mix(manifest)
    assert any("anchor" in e for e in errors), errors
    ok = dict(manifest, anchor_fraction=0.35)
    assert cons.validate_mix(ok) == []


def test_pressure_trigger_fires_without_circadian(tmp_path):
    mem = fixture_mem(tmp_path)
    corpus_root = str(tmp_path / "memory" / "womb-corpus")
    exp_dir = os.path.join(corpus_root, "experience")
    os.makedirs(exp_dir, exist_ok=True)
    rows = []
    for i in range(20_000):
        rows.append({
                "row_id": f"pressure-{i}",
                "source": "hippocampus-memory:pending-memories.json",
                "validator": "hippocampus-memory",
                "tier": "harness_transcript_unadjudicated",
                "text": f"pressure fixture row {i}",
                "payload": {"organ": "hippocampus-memory",
                            "kind": "episode"}})
    lot = cons.write_lot(mem / "womb-lots", rows, source="pressure fixture",
                         contract=cons.EXPERIENCE_CONTRACT, expected=len(rows))
    with open(os.path.join(exp_dir, "inbox.jsonl"), "w") as f:
        for row in rows:
            f.write(json.dumps({**row, "lot_hash": lot["lot_hash"]}) + "\n")
    result = cons.consolidate(str(mem / "womb-state.json"), corpus_root,
                              ACTIVE)
    assert result["trigger"] == "pressure", result
    # 20,000 pressure rows + the fixture organs' own rows (3 episodes
    # + emotional-state + 1 verdict + the womb state itself).
    assert result["per_organ"]["hippocampus-memory"] == 20_000 + 3, result
    assert result["consolidated_rows"] == 20_006, result


def test_anchor_declared_by_build_mix_and_jointly_sized(tmp_path):
    # H6: passing anchor_rows declares the anchor contract in the
    # manifest (build_mix sets anchor_declared itself), and replay +
    # anchor are sized jointly so neither floor is diluted.
    v1 = tmp_path / "v1"; v1.mkdir()
    (v1 / "rows.jsonl").write_text(
        "".join(json.dumps({"row_id": f"p{i}"}) + "\n" for i in range(200)))
    v2 = tmp_path / "v2"; v2.mkdir()
    (v2 / "rows.jsonl").write_text(
        "".join(json.dumps({"row_id": f"n{i}"}) + "\n" for i in range(100)))
    anchors = [{"row_id": f"a{i}", "anchor": True} for i in range(200)]
    mix = cons.build_mix([str(v1), str(v2)], str(v2), anchor_rows=anchors)
    assert mix["anchor_declared"] is True
    assert mix["anchor_fraction"] >= cons.ANCHOR_FLOOR, mix
    assert mix["replay_fraction"] >= cons.REPLAY_FLOOR, mix
    assert cons.validate_mix(mix) == []
    # Declared but insufficient anchor supply fails validation.
    short = cons.build_mix([str(v1), str(v2)], str(v2),
                           anchor_rows=anchors[:5])
    assert short["anchor_declared"] is True
    assert any("anchor" in e for e in cons.validate_mix(short))
    # No anchor contract: explicit False, floor inapplicable.
    plain = cons.build_mix([str(v1), str(v2)], str(v2))
    assert plain["anchor_declared"] is False
    assert cons.validate_mix(plain) == []
