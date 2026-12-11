import importlib.util
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("membrane", ROOT / "skills/mnemonic-membrane/scripts/membrane.py")
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class MembraneTests(unittest.TestCase):
    def test_rank_and_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "memory").mkdir()
            file = root / "memory/index.json"
            rows = [{"id":str(i), "content":"original interpretation"} for i in range(40)]
            file.write_text(json.dumps({"memories":rows}))
            self.assertEqual(m.plan(root)["selected"], [])
            for i in range(3):
                rows[i]["content"] = ["unrelated", "original", "original interpretatio"][i]
            file.write_text(json.dumps({"memories":rows}))
            result = m.plan(root)
            self.assertEqual(result["budget"], 2)
            self.assertEqual(len(result["selected"]), 2)
            self.assertEqual(result["selected"][0]["memory_id"], "0")
            self.assertNotIn("baseline", result)
            self.assertEqual(m.surface(root, root/"absent", "39")["status"], "not_selected")
            self.assertEqual(m.surface(root, root/"absent", "0")["status"], "no_source_reference")
            before = file.read_bytes()
            recalled = m.recall(root, "0", .9, .8, .7, 2)
            self.assertFalse(recalled["new_experience"])
            self.assertEqual(file.read_bytes(), before)

    def test_dynamic_gain_bounds(self):
        low = m.gains(0,0,0,100)
        high = m.gains(1,1,1,0)
        self.assertEqual(set(low), set(m.ORGANS))
        for organ in low:
            self.assertGreaterEqual(low[organ], m.LOW)
            self.assertLessEqual(high[organ], m.HIGH)
            self.assertGreater(high[organ], low[organ])
        self.assertNotEqual(high["vta"], high["amygdala"])
        with self.assertRaises(ValueError):
            m.gains(float("nan"),0,0,0)
