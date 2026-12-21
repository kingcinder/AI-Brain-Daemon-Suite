"""Synthetic health handoff through the registered receiver, binding and packet.

Windows substitutes directory fsync only. This does not establish POSIX durability.
"""
import ast
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


health = load("health_receiver", "skills/thalamus-memory/scripts/note-memory-well-health.py")
delivery = load("delivery", "skills/thalamus-memory/scripts/delivery-receipts.py")
packet = load("packet", "skills/turn-boundary/scripts/turn_packet.py")


class HealthBoundary(unittest.TestCase):
    def test_health_receipt_binding_and_patrol(self):
        now = dt.datetime.now(dt.timezone.utc)
        # Run only the patrol's existing Memory Well check. Other patrol checks
        # inspect host processes and services and are outside this fixture.
        tree = ast.parse((ROOT / "bin/invariant-patrol.py").read_text(encoding="utf-8"))
        check, = [node for node in tree.body if isinstance(node, ast.Try)
                  and "memory_well.monitor" in ast.unparse(node)]
        check_code = compile(ast.Module(body=[check], type_ignores=[]), "patrol-well-check", "exec")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ws = root / "workspace"
            (ws / "memory").mkdir(parents=True)
            (ws / "run").mkdir()
            monitor = ws / "run/memory-well-monitor.json"
            self.assertEqual(health.observation(ws, now)["status"], "not_configured")
            (ws / ".memory-well-monitor.json").touch()
            self.assertFalse(health.observation(ws, now)["healthy"])
            original_open = os.open
            sentinel = root / "directory-sync-placeholder"
            sentinel.touch()

            def open_fixture(path, flags, *args, **kwargs):
                if os.name == "nt" and os.path.isdir(path):
                    return original_open(sentinel, os.O_RDONLY)
                return original_open(path, flags, *args, **kwargs)

            for status, stamp, expected in (
                ("current", now, "current"),
                ("verify_stale", now, "verify_stale"),
                ("current", now - dt.timedelta(hours=2), "monitor_receipt_stale"),
                ("current", now + dt.timedelta(hours=2), "monitor_receipt_stale"),
            ):
                with self.subTest(status=status, stamp=stamp):
                    monitor.write_text(json.dumps({"status": status, "healthy": status == "current",
                        "checked_at": stamp.isoformat(), "signal_delivery": "published",
                        "private_text": "must not enter the packet"}), encoding="utf-8")
                    sync = os.fsync if os.name != "nt" else lambda fd: None
                    with patch.object(os, "open", open_fixture), patch.object(os, "fsync", sync):
                        receipts = ws / "memory/thalamus-delivery-receipts"
                        rid = delivery.prepare(receipts, "memory-well", "capture_health",
                            "thalamus-memory", "scripts/note-memory-well-health.sh",
                            json.dumps({"signal_id": expected + stamp.isoformat()}))
                        entry = receipts / (rid + ".json")
                        row = json.loads(entry.read_text())
                        row["status"] = "running"
                        delivery.write(entry, row)
                        result = health.receive(ws, now)
                        self.assertEqual(result["status"], expected)
                        delivery.acknowledge(receipts, rid, "thalamus-memory", json.dumps(
                            {key: result[key] for key in ("status", "healthy", "handled_at")}))
                    self.assertTrue((receipts / (rid + ".ack")).is_file())
                    reports = []
                    exec(check_code, {"W": str(ws), "os": os, "time": __import__("time"),
                        "datetime": dt.datetime, "load_json": lambda p: json.loads(Path(p).read_text()),
                        "report": lambda *args: reports.append(args)})
                    self.assertEqual(reports[0][0], "PASS" if status == "current" and stamp == now else "FAIL")
                    env = {"PATH": os.environ.get("PATH", ""), "WORKSPACE": str(ws),
                           "HOME": str(root), "USERPROFILE": str(root), "TMP": str(root), "TEMP": str(root)}
                    subprocess.run([sys.executable, str(ROOT / "skills/claustrum-memory/scripts/bind.py")],
                                   env=env, cwd=ws, timeout=15, check=True, capture_output=True)
                    bound = json.loads((ws / "memory/cortical.json").read_text())["binding"]["organs"]["memory-well"]
                    self.assertEqual(bound["healthy"], expected == "current")
                    view = packet.build_packet(ws, now)
                    self.assertNotIn("must not enter the packet", json.dumps(view))
                    self.assertNotIn("memory-well", view["sections"])  # no approved packet section
