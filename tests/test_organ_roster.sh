#!/usr/bin/env bash
# Check the documented roster and exercise non-manifest skills in isolation.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -I - <<'PY'
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path.cwd()
SKILLS = ROOT / "skills"
sys.path.insert(0, str(SKILLS / "mnemonic-membrane/scripts"))
from recall_cycle import SCRIPTS, ORDER


class Roster(unittest.TestCase):
    def test_roster_and_entrypoints(self):
        doc = (ROOT / "docs/ORGAN_ATLAS.md").read_text(encoding="utf8")
        self.assertEqual(doc.count("## Roster at a glance\n"), 1)
        self.assertEqual(doc.count("## Supporting non-organ packages\n"), 1)
        atlas = doc.split("## Roster at a glance\n", 1)[1].split("## Supporting non-organ packages\n", 1)[0]
        section = atlas.split("\n## ", 1)[0]
        links = re.findall(r"^\| \[[^\]\n]+\]\(#([a-z-]+)\) \|", section, re.M)
        roster = set(links)
        headings = re.findall(r"^## ([a-z-]+)$", atlas, re.M)
        self.assertEqual(len(links), 23, links)
        self.assertEqual(len(roster), 23, roster)
        self.assertEqual(len(headings), 23, headings)
        self.assertEqual(set(headings), roster)
        self.assertEqual(roster, {p.parent.name for p in SKILLS.glob("*/capability-manifest.json")})
        self.assertEqual(set(ORDER), set(SCRIPTS))
        self.assertEqual(len(ORDER), 11)
        for script in SCRIPTS.values():
            self.assertIn(script.split("/")[0], roster)
            self.assertTrue((SKILLS / script).is_file(), script)
            subprocess.run(["bash", "-n", SKILLS / script], check=True)
        # Neither additional skill needs self-modification authority for testing.
        for name in sorted(roster | {"turn-boundary"}):
            folder = SKILLS / name
            self.assertTrue((folder / "SKILL.md").is_file(), name)
            if name in ("turn-boundary",):
                continue
            manifest = json.loads((folder / "capability-manifest.json").read_bytes())
            self.assertEqual(manifest["module"], name)
            self.assertTrue(manifest["tests"], name)
            for test in manifest["tests"]:
                path = (ROOT / test["path"]).resolve()
                self.assertIn(ROOT, path.parents)
                self.assertTrue(path.is_file(), path)

    def test_immune_filter_and_station_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            ws = home / ".atlas-brain/workspace"
            mem = ws / "memory"
            mem.mkdir(parents=True)
            scripts = SKILLS / "immune-system-memory/scripts"

            def run(script):
                subprocess.run([sys.executable, "-I", scripts / script], cwd=ws, check=True,
                               env={"PATH": os.environ["PATH"], "HOME": tmp, "USERPROFILE": tmp,
                                    "WORKSPACE": str(ws)}, timeout=10, capture_output=True)

            pending = mem / "pending-memories.json"
            original = json.dumps({"pending": [
                {"id": 1, "role": "user", "raw_text": "A quiet day."},
                {"id": 2, "role": "worker", "raw_text": "Neutral fragment."},
                {"id": 3, "role": "user", "raw_text": "Step instructions: synthetic packet."}]}).encode()
            pending.write_bytes(original)
            run("filter-pending.py")
            self.assertEqual(pending.read_bytes(), original)
            held = json.loads((mem / "pending-held.json").read_bytes())
            clean = json.loads((mem / "pending-clean.json").read_bytes())
            for items, key in ((clean["clean"], 1), (held["review"], 2), (held["quarantine"], 3)):
                self.assertEqual([item["id"] for item in items], [key])
                self.assertTrue(items[0]["filterReasons"])

            for index in range(4):
                report = "WARNING" if index < 3 else "OK"
                with (mem / "immune-patrol.log").open("a") as log:
                    log.write(f"## Immune patrol {index}\n- organ thalamus: {report}\n")
                run("immune-stations-update.py")
                summary = json.loads((mem / "immune-stations.json").read_bytes())
                queued = json.loads((mem / "immune-fix-queue.json").read_bytes())["queue"]
                jam = json.loads((mem / "immune-jam.json").read_bytes())
                self.assertEqual(summary["organCells"], {"thalamus": index + 1} if index < 3 else {})
                self.assertEqual(len(queued), int(index == 2))
                self.assertEqual(jam["jammed"], index == 2)


unittest.main(verbosity=2)
PY
