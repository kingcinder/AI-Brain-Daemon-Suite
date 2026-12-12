"""Synthetic bus fault injection. Never use the ambient workspace."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core/signaling"))
import signal_bus as bus


class BusTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "brain-signals.jsonl"
        self.cursor = self.path.parent / "subscriber"
        self.pending = self.path.with_suffix(".pending")

    def poll(self, limit=2):
        result = subprocess.run([sys.executable, bus.__file__, "subscribe", self.path, self.cursor,
                                 str(limit), "", "", "", "true"], check=True, timeout=5, capture_output=True)
        return [json.loads(line)["signal_id"] for line in result.stdout.splitlines()]

    def test_concurrent_append_bounded_polls_and_rotation(self):
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda i: bus.append(self.path, {"signal_id": str(i)}), range(24)))
        self.assertCountEqual(self.poll(12) + self.poll(12), [str(i) for i in range(24)])
        self.assertEqual(self.poll(), [])
        self.path.rename(self.path.with_suffix(".old"))
        bus.append(self.path, {"signal_id": "rotated"})
        self.assertEqual(self.poll(), ["rotated"])
        self.path.write_bytes(b'{"signal_id":"truncated-and-replaced"}\n')
        self.assertEqual(self.poll(), ["truncated-and-replaced"])

    def test_foreign_partial_line_is_never_merged_or_consumed(self):
        self.path.write_bytes(b'{"signal_id":"part')
        self.assertEqual(self.poll(), [])
        with self.assertRaises(ValueError):
            bus.append(self.path, {"signal_id": "next"})
        with self.path.open("ab") as stream:
            stream.write(b'ial"}\n')
        self.assertEqual(self.poll(), ["partial"])

    def test_recover_before_during_and_after_append(self):
        for i, length in enumerate((0, 7, None)):
            with patch.object(bus, "recover", side_effect=OSError("interrupted")):
                with self.assertRaises(OSError):
                    bus.append(self.path, {"signal_id": str(i)})
            record = json.loads(self.pending.read_bytes())["record"].encode()
            with self.path.open("ab") as stream:
                stream.write(record[:length])
            self.assertEqual(self.poll(), [str(i)])
            self.assertFalse(self.pending.exists())
            self.assertEqual(self.poll(), [])

    def test_preserve_uncertain_intent_and_original_cursor(self):
        bus.append(self.path, {"signal_id": "first"})
        self.assertEqual(self.poll(), ["first"])
        original = self.cursor.read_bytes()
        with patch.object(bus, "recover", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                bus.append(self.path, {"signal_id": "pending"})
        self.path.rename(self.path.with_suffix(".old"))
        with self.assertRaises(ValueError):
            bus.append(self.path, {"signal_id": "later"})
        self.assertTrue(self.pending.exists())
        self.assertEqual(self.cursor.read_bytes(), original)

    def test_scan_commit_refuses_changed_generation(self):
        bus.append(self.path, {"signal_id": "first"})
        staged = self.cursor.with_suffix(".next")
        subprocess.run([sys.executable, bus.__file__, "scan", self.path, self.cursor, staged],
                       stdout=subprocess.DEVNULL, timeout=5, check=True)
        self.path.write_bytes(b'{"signal_id":"other"}\n')
        with self.assertRaises(ValueError):
            bus.commit(self.path, self.cursor, staged)
        self.assertFalse(self.cursor.exists())
        self.assertEqual(self.poll(), ["other"])


if __name__ == "__main__":
    unittest.main()
