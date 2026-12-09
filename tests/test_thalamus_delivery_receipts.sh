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
unittest.main(argv=["receipt-tests"], verbosity=2)
PY
