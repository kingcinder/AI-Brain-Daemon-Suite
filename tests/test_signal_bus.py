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

    def test_direct_scan_stdin_and_cursor_loss_share_one_score(self):
        import os
        root = self.path.parent
        memory = root / "memory"
        memory.mkdir()
        env = dict(os.environ, HOME=str(root), WORKSPACE=str(root), BRAIN_WORKSPACE=str(root))
        gate = ROOT / "skills/thalamus-memory/scripts/gate.sh"
        event = {"signal_id": "one", "source_id": "fixture", "type": "test",
                 "ts": "2026-12-01T00:00:00Z", "origin": "organ", "urgency": "routine",
                 "destination": "brain-signals", "payload_ref": "private-test",
                 "provenance": {"parents": ["fixture"]}}

        def invoke(mode, data=None, ok=True):
            result = subprocess.run(["bash", gate, mode], env=env, timeout=10, capture_output=True,
                                    input=json.dumps(data), text=True)
            self.assertEqual(result.returncode == 0, ok, result.stderr)
            return result.stdout

        first = json.loads(invoke("--envelope", event))
        self.assertEqual(json.loads(invoke("--envelope", event)), dict(first, duplicate=True, scored=False))
        first.pop("ingress")
        self.assertEqual(json.loads(invoke("--stdin", {"envelope": event})),
                         dict(first, duplicate=True, scored=False))
        invoke("--process")
        (memory / ".signal-checkpoints/thalamus-gate").unlink()
        invoke("--process")
        invoke("--envelope", dict(event, type="conflict"), False)
        self.assertEqual(len((memory / self.path.name).read_bytes().splitlines()), 1)
        state = json.loads((memory / "thalamus-state.json").read_bytes())
        self.assertEqual(state["stats"]["totalSignalsProcessed"], 1)
        self.assertEqual(state["relay"]["stats"]["feedforward"], 1)
        self.assertEqual(len(state["suppressedQueue"]), int(first["action"] == "suppress"))
        for record in (memory / ".signal-effects").glob("*.json"):
            self.assertNotIn("private-test", record.read_text())

    def test_since_normalizes_offsets_and_guards_gate_cursor(self):
        first = {"signal_id": "a", "ts": "2026-12-12T01:00:00+01:00"}
        second = {"envelope": {"signal_id": "b", "ts": "2026-12-12T00:01:00Z"}}
        bus.append(self.path, first)
        bus.append(self.path, second)
        def invoke(cursor, since):
            return subprocess.run([sys.executable, bus.__file__, "subscribe", self.path, cursor,
                                   "2", "", "", since, "true"], capture_output=True, timeout=5)
        result = invoke(self.cursor, "2026-12-12T00:01:00Z")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), second)
        before = self.cursor.read_bytes()
        self.assertNotEqual(invoke(self.cursor, "2026-12-12").returncode, 0)
        self.assertEqual(self.cursor.read_bytes(), before)
        for name in ("thalamus-gate", "thalamus-gate.next", "subscriber.reader.lock"):
            self.assertNotEqual(invoke(self.cursor.with_name(name), "").returncode, 0)

    def test_legacy_score_file_blocks_replay_without_asserting_success(self):
        legacy = self.path.parent / ".scored-signal-ids"
        legacy.write_bytes(b"old\n")
        for stage in ("ingress", "gate"):
            with self.assertRaisesRegex(ValueError, "reconciliation"):
                bus.transition(self.path, {"signal_id": "old"}, stage)
        self.assertIsNone(bus.transition(self.path, {"signal_id": "older"}, "gate"))
        self.assertEqual(legacy.read_bytes(), b"old\n")

    def test_interrupted_claim_never_replays(self):
        event = {"signal_id": "one", "value": 1}
        self.assertIsNone(bus.transition(self.path, event, "gate"))
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            bus.transition(self.path, event, "gate")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            bus.transition(self.path, dict(event, value=2), "ingress")
        for _ in range(2):
            self.assertIsNone(bus.transition(self.path, {"value": 1}, "gate"))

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
