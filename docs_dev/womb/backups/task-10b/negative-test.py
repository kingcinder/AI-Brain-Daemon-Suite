#!/usr/bin/env python3
"""Negative tests for the three womb heartbeat checks: each check is
pointed at corrupted FIXTURE copies (live state never touched) and
must FAIL. A check that cannot fail is not a check."""
import importlib.util
import json
import os
import time
from datetime import datetime, timedelta, timezone

from importlib.machinery import SourceFileLoader
spec = importlib.util.spec_from_file_location(
    "heartbeat_check", os.path.expanduser("~/workspace/bin/heartbeat-check"),
    loader=SourceFileLoader("heartbeat_check", os.path.expanduser("~/workspace/bin/heartbeat-check")))
hc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hc)

FIX = "/tmp/womb-neg-fixtures"
os.makedirs(FIX, exist_ok=True)
live = json.load(open(hc.WOMB_STATE))

results = []

def expect_fail(label, fn):
    ok, detail = fn(None, None)
    results.append((label, not ok, detail))
    print(f"{'EXPECTED-FAIL ✓' if not ok else 'UNEXPECTED-PASS ✗'} {label} — {detail}")

# 1. womb_face_fresh vs a face file 3 hours old
old_face = os.path.join(FIX, "WOMB_STATE.md")
with open(old_face, "w") as f:
    f.write("# stale fixture\n")
old = time.time() - 3 * 3600
os.utime(old_face, (old, old))
hc.WOMB_FACE = old_face
expect_fail("womb_face_fresh / 3h-old face", hc.check_womb_face_fresh)
hc.WOMB_FACE = os.path.join(FIX, "DOES_NOT_EXIST.md")
expect_fail("womb_face_fresh / missing face", hc.check_womb_face_fresh)

# 2. placenta_barrier_leak vs leaked=3, and vs leaked=0 but 48h-old probe
def fixture_state(name, mutate):
    s = json.loads(json.dumps(live))
    mutate(s)
    p = os.path.join(FIX, name)
    with open(p, "w") as f:
        json.dump(s, f)
    return p

hc.WOMB_STATE = fixture_state("leaked.json", lambda s: s["lastBarrierProbe"].update(leaked=3))
expect_fail("placenta_barrier_leak / leaked=3", hc.check_placenta_barrier_leak)

stale_at = (datetime.now(timezone.utc) - timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")
hc.WOMB_STATE = fixture_state("stale-probe.json", lambda s: s["lastBarrierProbe"].update(at=stale_at, leaked=0))
expect_fail("placenta_barrier_leak / leaked=0 but probe 48h old", hc.check_placenta_barrier_leak)

# 3. womb_conservation_balanced vs imbalanced state, and vs claim BROKEN
hc.WOMB_STATE = fixture_state("imbalanced.json", lambda s: s["totals"].update(gestationsAdmitted=5))
expect_fail("womb_conservation_balanced / admitted=5, gestations=0", hc.check_womb_conservation_balanced)

hc.WOMB_STATE = fixture_state("broken-claim.json", lambda s: s["lastRound"].update(conservation="BROKEN"))
expect_fail("womb_conservation_balanced / claim BROKEN, buckets balanced", hc.check_womb_conservation_balanced)

# Sanity: live paths restored -> all three must PASS on live state
hc.WOMB_FACE = os.path.expanduser("~/.atlas-brain/workspace/WOMB_STATE.md")
hc.WOMB_STATE = os.path.expanduser("~/.atlas-brain/workspace/memory/womb-state.json")
for name, fn in [("womb_face_fresh", hc.check_womb_face_fresh),
                 ("placenta_barrier_leak", hc.check_placenta_barrier_leak),
                 ("womb_conservation_balanced", hc.check_womb_conservation_balanced)]:
    ok, detail = fn(None, None)
    results.append((f"live {name}", ok, detail))
    print(f"{'LIVE-PASS ✓' if ok else 'LIVE-FAIL ✗'} {name} — {detail}")

bad = [r for r in results if not r[1]]
print(f"\nNEGATIVE-TEST SUITE: {'ALL AS EXPECTED' if not bad else 'PROBLEMS: ' + str(bad)} ({len(results)} assertions)")
raise SystemExit(0 if not bad else 1)
