"""Synthetic controls. No model invocation, archive or workspace changes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "skills/mnemonic-membrane/scripts"
sys.path.insert(0, str(SCRIPTS))
from membrane import digest, recall
from recall_cycle import validate
from recall_proposal import propose


class ProposalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "memory").mkdir()
        (self.root / ".mnemonic-membrane-enabled").touch()
        self.marker = self.root / ".mnemonic-proposals-enabled"
        self.marker.touch()
        self.write("social-state", {"relationships": {"alex": {"trust": .5}}})
        self.write("cerebellum-state", {"skills": {"drawing": {"precision": .6}}})
        self.write("emotional-state", {"dimensions": {"valence": .5, "arousal": .4, "curiosity": .5}})

    def write(self, name, obj):
        (self.root / "memory" / (name + ".json")).write_text(json.dumps(obj), encoding="utf8")

    def snapshot(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_controls(self):
        raw = (HERE / "proposal_cases.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
                         "88b266119b7f8d38800dab346c4d338cae9592cee659c721fae35743c35ec0fc")
        cases = json.loads(raw)["cases"]
        positive = correct = emitted = abstained = controls = 0
        for i, (category, text, labels) in enumerate(cases):
            with self.subTest(index=i, category=category):
                self.write("index", {"memories": [{"id": "m", "content": text}]})
                before = self.snapshot()
                if labels:
                    positive += 1
                    control = {"memory_id": "m", "cycle_id": "test", "interpretation_hash": digest(text),
                               "salience": .6, "relevance": .7, "arousal": .3,
                               "responses": {k: {"label": v, "intensity": .7} for k, v in labels.items()}}
                    validate(self.root, control)
                    controls += 1
                value = propose(self.root, recall(self.root, "m", .6, .7, .3, 0), "test", .6, .7, .3)
                self.assertEqual(before, self.snapshot())
                if value["status"] == "proposal":
                    emitted += 1
                    self.assertTrue(labels)
                    self.assertEqual(value["request"], control)
                    correct += 1
                else:
                    self.assertEqual(value["status"], "abstain")
                    abstained += 1
        print(json.dumps(dict(positive=positive, controls=controls, emitted=emitted,
                              correct=correct, abstained=abstained, cases=len(cases))))
        self.assertEqual(correct, emitted)
        self.assertGreaterEqual(correct / positive, .8)

    def test_opt_in_and_no_feedback(self):
        self.marker.unlink()
        row = {"id": "m", "content": "I felt joy."}
        self.write("index", {"memories": [row]})
        command = [sys.executable, SCRIPTS / "membrane.py", "--workspace", self.root, "recall", "m",
                   "--salience", ".6", "--relevance", ".7", "--arousal", ".3", "--repetitions", "0"]
        def run(*args):
            return json.loads(subprocess.check_output([*command, *args], timeout=10,
                              env=dict(os.environ, HOME=str(self.root), WORKSPACE=str(self.root))))
        before = run()
        self.assertEqual(run("--propose", "turn"), {"status": "disabled"})
        self.marker.touch()
        self.assertEqual(run(), before)
        snapshot = self.snapshot()
        result = run("--propose", "turn")
        self.assertEqual(result["status"], "proposal")
        self.assertNotIn(row["content"], json.dumps(result))
        self.assertEqual(snapshot, self.snapshot())
        for extra in ({"origin": "proposal"}, {"origin": "recall"}, {"new_experience": False},
                      {"interpretationEvidenceStatus": "requires_semantic_revalidation"}):
            self.write("index", {"memories": [{**row, **extra}]})
            self.assertEqual(run("--propose", "turn")["status"], "abstain")
        self.write("index", {"memories": [dict(row, content="I felt calm.")]})
        self.assertEqual(propose(self.root, before, "turn", .6, .7, .3)["status"], "abstain")


if __name__ == "__main__":
    unittest.main()
