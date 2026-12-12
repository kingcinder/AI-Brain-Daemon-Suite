#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
python3 - "$ROOT" <<'PY'
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
spec = importlib.util.spec_from_file_location("receipts", Path(sys.argv[1]) / "skills/thalamus-memory/scripts/delivery-receipts.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
class ReceiptTests(unittest.TestCase):
    def test_all_reward_decay_affect_and_interoception_routes(self):
        import os
        import shlex
        from unittest.mock import patch
        repo = Path(sys.argv[1])
        table = (repo / "core/signaling/route-signals.sh").read_text().split("cat <<'TABLE'\n")[1].split("\nTABLE")[0]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            memory = root / "memory"
            memory.mkdir()
            receipts = memory / "thalamus-delivery-receipts"
            (memory / "reward-state.json").write_text(json.dumps({
                "drive": .3, "baseline": {"drive": .4}, "anticipating": [], "recentRewards": [],
                "rewardHistory": {"totalRewards": 0, "byType": {}}}))
            (memory / "interoceptive-state.json").write_text('{"channels":{}}')
            (memory / "emotional-state.json").write_text('{"dimensions":{"arousal":0.5},"recentEmotions":[]}')
            routes = 0
            for line in table.splitlines():
                if not line or line.startswith("#"):
                    continue
                source, signal, target, script, template = line.split("|", 4)
                if target not in ("vta-memory", "insula-memory", "amygdala-memory"):
                    continue
                routes += 1
                args = shlex.split(template.format(intensity=".4", energy=".4", signal=signal,
                                                    payload_description="private-fixture", payload_type="synthetic"))
                raw = json.dumps({"signal_id": str(routes), "source": source, "signal": signal})
                receipt = m.prepare(receipts, source, signal, target, script, raw)
                handler = repo / "skills" / target / script
                with patch.dict(os.environ, {"WORKSPACE": d, "OPENCLAW_WORKSPACE": str(root / "wrong")}):
                    code = m.run(receipts, receipt, handler, args)
                result = json.loads((receipts / (receipt + ".json")).read_text())
                self.assertEqual(code, 0, (line, result))
                self.assertEqual(result["status"], "application_acknowledged")
                self.assertNotIn("private-fixture", json.dumps(result))
                self.assertEqual(m.run(receipts, receipt, handler, args), 3)
            self.assertEqual(routes, 27)
            self.assertEqual(len(json.loads((memory / "emotional-state.json").read_text())["recentEmotions"]), 9)
            self.assertFalse((root / "wrong").exists())
            self.assertEqual(json.loads((memory / "reward-state.json").read_text())["rewardHistory"]["totalRewards"], 6)
            self.assertEqual(json.loads((memory / "interoceptive-state.json").read_text())["stats"]["totalSignalsLogged"], 8)

    def test_health_receiver_reads_current_observation_and_acks(self):
        import datetime as dt
        import os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "run").mkdir()
            (root / ".memory-well-monitor.json").write_text("{}")
            receipts = root / "memory/thalamus-delivery-receipts"
            handler = Path(sys.argv[1]) / "skills/thalamus-memory/scripts/note-memory-well-health.sh"
            raw = '{"signal_id":"wake","payload":{"status":"missed_capture"}}'
            receipt = m.prepare(receipts, "memory-well", "capture_health", "thalamus-memory",
                                "scripts/note-memory-well-health.sh", raw)
            observation = {"status": "current", "healthy": True, "private": "excluded",
                           "checked_at": dt.datetime.now(dt.timezone.utc).isoformat()}
            (root / "run/memory-well-monitor.json").write_text(json.dumps(observation))
            with patch.dict(os.environ, {"WORKSPACE": d}):
                self.assertEqual(m.run(receipts, receipt, handler, []), 0)
            result = json.loads((receipts / (receipt + ".json")).read_text())
            self.assertEqual(result["status"], "application_acknowledged")
            self.assertEqual(result["application"]["expected"]["status"], "current")
            self.assertNotIn("excluded", json.dumps(result))

    def test_reject_stale_ack_and_bad_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for raw in ('{"signal_id":false}', '{"signal_id":""}', '[]', 'not-json',
                        '{"signal_id":"a","envelope":{"signal_id":"b"}}'):
                with self.assertRaises(ValueError):
                    m.prepare(root, "source", "event", "target", "script", raw)
            receipt = m.prepare(root, "source", "event", "target", "script", '{}')
            (root / (receipt + ".ack")).write_text("{}")
            effect = root / "effect"
            handler = root / "handler.sh"
            handler.write_text('#!/bin/bash\ntouch "$1"\n')
            handler.chmod(0o700)
            self.assertEqual(m.run(root, receipt, handler, [str(effect)]), 1)
            self.assertFalse(effect.exists())
            self.assertEqual(m.summarize(root)["counts"], {"application_unconfirmed": 1})

    def test_delivery_outcomes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            receipts = root / "receipts"
            def prepare():
                return m.prepare(receipts, "source", "event", "target", "script", '{"value":1}')
            def read(i):
                return json.loads((receipts / (i + ".json")).read_text())
            handler = root / "handler.sh"
            handler.write_text('#!/bin/bash\nprintf x >> "$1"\nexit "$2"\n')
            handler.chmod(0o700)
            effect = root / "effect"
            first = prepare()
            self.assertEqual(read(first)["status"], "pending")
            self.assertEqual(m.run(receipts, first, handler, [str(effect), "0"]), 0)
            self.assertEqual(read(first)["status"], "handler_exited_ok")
            self.assertEqual(m.run(receipts, first, handler, [str(effect), "0"]), 3)
            self.assertEqual(effect.read_text(), "x")
            failed = prepare()
            self.assertEqual(m.run(receipts, failed, handler, [str(effect), "7"]), 1)
            self.assertEqual(read(failed)["exit_code"], 7)
            self.assertEqual(read(failed)["status"], "handler_failed")
            missing = prepare()
            self.assertEqual(m.run(receipts, missing, root / "missing", []), 1)
            self.assertEqual(read(missing)["status"], "unavailable")
            interrupted = prepare()
            (receipts / (interrupted + ".claim")).touch()
            self.assertEqual(m.run(receipts, interrupted, handler, [str(effect), "0"]), 3)
            self.assertEqual(read(interrupted)["status"], "pending")
            self.assertEqual(effect.read_text(), "xx")
    def test_recipient_acknowledgement(self):
        import os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            memory = root / "memory"
            memory.mkdir()
            receipts = memory / "thalamus-delivery-receipts"
            handler = Path(sys.argv[1]) / "skills/prefrontal-cortex-memory/scripts/note-uncertainty.sh"
            # A raw checkout may not preserve execute bits; use an isolated copy.
            copy = root / "handler.sh"
            copy.write_bytes(handler.read_bytes())
            copy.chmod(0o700)
            def prepare():
                return m.prepare(receipts, "insula-memory", "interoceptive_discrepancy",
                                 "prefrontal-cortex-memory", "scripts/note-uncertainty.sh", '{}')
            def read(i):
                return json.loads((receipts / (i + ".json")).read_text())
            with patch.dict(os.environ, {"WORKSPACE": str(root)}):
                i = prepare()
                self.assertEqual(m.run(receipts, i, copy, ["--value", "0.73"]), 0)
                self.assertEqual(read(i)["status"], "application_acknowledged")
                self.assertEqual(read(i)["application"]["expected"], {"interoceptiveDiscrepancy": 0.73})
                self.assertEqual(json.loads((memory / "pfc-uncertainty.json").read_text())["interoceptiveDiscrepancy"], 0.73)
                copy.write_text("#!/bin/bash\nexit 0\n")
                i = prepare()
                self.assertEqual(m.run(receipts, i, copy, []), 1)
                self.assertEqual(read(i)["status"], "application_unconfirmed")
                self.assertFalse((receipts / (i + ".ack")).exists())
                i = prepare()
                row = read(i)
                row["status"] = "running"
                m.write(receipts / (i + ".json"), row)
                with self.assertRaises(ValueError):
                    m.acknowledge(receipts, i, "hippocampus-memory", "{}")
                with self.assertRaises(ValueError):
                    m.acknowledge(receipts, i, "prefrontal-cortex-memory", '{"interoceptiveDiscrepancy":0.12}')
                hip = Path(sys.argv[1]) / "skills/hippocampus-memory/scripts/note-salience.sh"
                copy.write_bytes(hip.read_bytes())
                i = m.prepare(receipts, "amygdala-memory", "salience_tag", "hippocampus-memory",
                              "scripts/note-salience.sh", '{}')
                self.assertEqual(m.run(receipts, i, copy, ["--emotion", "joy", "--salience", "0.67"]), 0)
                self.assertEqual(read(i)["status"], "application_acknowledged")
                self.assertEqual(read(i)["application"]["expected"], {"emotion": "joy", "salience": 0.67})
    def test_unresolved_summary(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            receipt = m.prepare(root, "source", "event", "target", "script", "{}")
            self.assertEqual(m.summarize(root, 300)["unresolved"], [])
            self.assertEqual(m.summarize(root, 0)["unresolved"][0]["id"], receipt)
            self.assertEqual(m.run(root, receipt, root / "missing", []), 1)
            self.assertEqual(m.summarize(root)["counts"], {"unavailable": 1})
            self.assertEqual(m.summarize(root)["unresolved"][0]["status"], "unavailable")
    def test_claim_durability_and_recovery_classification(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            handler = root / "handler.sh"
            effect = root / "effect"
            handler.write_text('#!/bin/bash\nprintf x >> "$1"\n')
            handler.chmod(0o700)
            receipt = m.prepare(root, "source", "event", "target", "script", "{}")
            entry = m.summarize(root, 0)["unresolved"][0]
            self.assertFalse(entry["claim_present"])
            self.assertEqual(entry["recovery"], "unclaimed_review")
            with patch.object(m.os, "fsync", side_effect=OSError("simulated durability failure")):
                with self.assertRaises(OSError):
                    m.run(root, receipt, handler, [str(effect)])
            self.assertFalse(effect.exists())
            entry = m.summarize(root, 0)["unresolved"][0]
            self.assertTrue(entry["claim_present"])
            self.assertEqual(entry["recovery"], "operator_review")
            self.assertEqual(m.run(root, receipt, handler, [str(effect)]), 3)
            self.assertFalse(effect.exists())
    def test_stable_event_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            def prepare(raw, target="target"):
                return m.prepare(root, "source", "event", target, "script", raw)
            first = prepare('{"signal_id":"event-1","value":1}')
            self.assertEqual(first, prepare('{ "value":1, "signal_id":"event-1" }'))
            self.assertNotEqual(first, prepare('{"signal_id":"event-2","value":1}'))
            self.assertNotEqual(first, prepare('{"signal_id":"event-1","value":1}', "other"))
            self.assertNotEqual(prepare('{}'), prepare('{}'))
            with self.assertRaises(ValueError):
                prepare('{"signal_id":"event-1","value":2}')
            with self.assertRaises(ValueError):
                prepare('{"signal_id":"event-1","value":2}', "other-target")
            handler = root / "handler.sh"
            handler.write_text('#!/bin/bash\nprintf x >> "$1"\n')
            handler.chmod(0o700)
            effect = root / "effect"
            self.assertEqual(m.run(root, first, handler, [str(effect)]), 0)
            self.assertEqual(first, prepare('{"signal_id":"event-1","value":1}'))
            self.assertEqual(m.run(root, first, handler, [str(effect)]), 3)
            self.assertEqual(effect.read_text(), "x")
            self.assertEqual(json.loads((root / (first + ".json")).read_text())["status"], "handler_exited_ok")
            wrapped = prepare('{"envelope":{"signal_id":"gated-1","type":"event"}}')
            self.assertEqual(wrapped, prepare('{"envelope": {"type":"event","signal_id":"gated-1"}}'))
unittest.main(argv=["receipt-tests"], verbosity=2)
PY
