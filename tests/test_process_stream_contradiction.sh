#!/bin/bash
# Unit test: process-stream.py checks state-claims against the digest.
# A planted denial of a nonempty immune queue must yield exactly one
# contradiction record; a true statement must yield none.
set -u
TMP=$(mktemp -d)
trap 'case "$TMP" in /tmp/*|/private/tmp/*) rm -rf -- "$TMP";; *) echo "REFUSING rm -rf outside /tmp: $TMP" >&2;; esac' EXIT
mkdir -p "$TMP/memory"
python3 - "$TMP" <<'PY'
import json, sys
from datetime import datetime, timezone
tmp = sys.argv[1]
digest = {
  "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  "components": {
    "immune queue": {"aliases": ["immune queue", "immune fix queue", "fix queue"],
                     "polarity": "nonempty",
                     "fact": "2 aspect(s) queued: named emotions, hippocampus"}
  },
}
open(tmp + "/memory/self-state-digest.json", "w").write(json.dumps(digest))
PY
SUITE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT_DIR="$SUITE_ROOT/skills/insula-memory"
WORKSPACE="$TMP" SUITE_SCRIPT="$SCRIPT_DIR/scripts/process-stream.py" python3 - <<'PY'
import importlib.util, json, os
spec = importlib.util.spec_from_file_location("ps", os.environ["SUITE_SCRIPT"])
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)
events = [
  {"kind": "state-claim", "text": "I don't have an immune queue.",
   "meta": {"component": "immune queue"}},
  {"kind": "state-claim", "text": "The immune queue has aspects waiting in it.",
   "meta": {"component": "immune queue"}},
  {"kind": "claim", "text": "I verified the digest file.",
   "meta": {"verb": "verified"}},
]
feats = ps.process_batch(events, "test")
assert feats["counts"].get("stateClaims") == 2, feats["counts"]
assert feats["counts"].get("selfStateContradictions") == 1, feats["counts"]
lines = [json.loads(l) for l in open(os.environ["WORKSPACE"] + "/memory/self-state-contradictions.jsonl")]
assert len(lines) == 1, lines
assert lines[0]["component"] == "immune queue", lines
assert "claimHash" in lines[0] and "text" not in lines[0], lines
print("PASS: denial contradicted exactly once; true statement and work claim untouched")
PY
