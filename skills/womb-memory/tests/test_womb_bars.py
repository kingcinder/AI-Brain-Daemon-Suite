import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import womb_bars


def test_divergent_bar_refused_even_when_rehashed(tmp_path):
    registry = womb_bars.load_registry()
    registry["bars"]["diet"]["replay_min"] = 0.01
    path = tmp_path / "bar-registry.json"
    path.write_text(womb_bars.encode_with_hash(registry), encoding="utf-8")
    with pytest.raises(womb_bars.BarRegistryError, match="bar_registry_hash_mismatch"):
        womb_bars.load_registry(path)


def test_heartbeat_recomputes_reader_agreement():
    registry = womb_bars.load_registry()
    identity = womb_bars.identity(registry)
    state = {"lastRound": {"bar_registry": identity},
             "gestations": [{"id": "member", "trimester": "T3",
                             "readiness": {"bar_registry": identity}}]}
    assert womb_bars.check_agreement(state) == identity
    state["gestations"][0]["readiness"]["bar_registry"] = {**identity, "version": identity["version"] + 1}
    with pytest.raises(womb_bars.BarRegistryError, match="gate member"):
        womb_bars.check_agreement(state)


def test_barrier_requires_fresh_complete_clean_probe():
    registry = womb_bars.load_registry()
    now = datetime.now(timezone.utc)
    probe = {"at": (now - timedelta(hours=26)).isoformat(), "probed": 40, "leaked": 0}
    assert womb_bars.barrier_clean(registry, probe, now)
    for bad in ({"at": (now - timedelta(hours=27)).isoformat()},
                {"probed": 39}, {"leaked": 1}, {"leaked": False}):
        assert not womb_bars.barrier_clean(registry, {**probe, **bad}, now)


def test_growth_policy_requires_pinned_registry(tmp_path):
    import json
    spec = importlib.util.spec_from_file_location("growth_policy", SCRIPTS / "growth-policy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    gate = tmp_path / "womb-gate"
    gate.mkdir()
    path = gate / "growth-policy.json"
    policy = {"signed_by": "atlas-gate", "signed_at": "2026-12-04T18:00:00Z",
              "signed_round": 0, "expires_after_rounds": 10, "allowed_steps": ["F1"],
              "bar_registry": womb_bars.identity(womb_bars.load_registry())}
    path.write_text(json.dumps(policy), encoding="utf-8")
    assert module.load_policy(tmp_path) == (policy, [])
    path.write_text(json.dumps({**policy, "max_events_per_30d": 9}), encoding="utf-8")
    assert any("max_events_per_30d" in err for err in module.load_policy(tmp_path)[1])

