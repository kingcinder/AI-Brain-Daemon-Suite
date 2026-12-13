"""Exercise only the embedded Phase 6 scripts, without starting a real provider."""
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest


HARNESS = Path(__file__).with_name("run_phase6_harness.sh").read_text(encoding="utf8")
ANSWER = b'{"answer":"FAKE_ATLAS_OK"}'


def until(condition):
    deadline = time.monotonic() + 5
    while not condition():
        if time.monotonic() >= deadline:
            raise TimeoutError("fixture barrier")
        time.sleep(.01)


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ws = Path(temp.name)
        self.env = dict(PATH="/usr/bin:/bin", HOME=temp.name, WORKSPACE=temp.name,
                        BRAIN_WORKSPACE=temp.name, PHASE6_ROOT=temp.name,
                        OPENCLAW_WORKSPACE=temp.name, LC_ALL="C")
        self.results = self.ws / "memory/atlas-results"
        self.results.mkdir(parents=True)
        (self.ws / "bin").mkdir()
        for name in ("openclaw", "fake-drainer.sh"):
            script = self.ws / "bin" / name
            body = HARNESS.split(f'cat > "$WS/bin/{name}"', 1)[1].split("\n", 1)[1].split("\nEOF\n", 1)[0]
            script.write_text(body + "\n")
            script.chmod(0o700)
        self.shim = self.ws / "bin/openclaw"
        self.id = self.call("atlas:enqueue", data=b'{}').stdout.decode().strip()
        self.assertRegex(self.id, r"^fixture-[0-9]+-[0-9]+$")
        self.target = self.results / (self.id + ".txt")

    def call(self, *args, data=b"", **env):
        return subprocess.run([self.shim, *args], input=data, capture_output=True,
                              env={**self.env, **env}, timeout=5)

    def worker(self, *args):
        proc = subprocess.Popen(args, env=self.env, stdin=subprocess.PIPE, start_new_session=True)
        def finish():
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
            proc.stdin.close()
        self.addCleanup(finish)
        return proc

    def test_visibility(self):
        for old in (None, b'{"answer":"previous"}'):
            if old:
                self.target.write_bytes(old)
            writer = self.worker(self.shim, "drain:respond", self.id)
            until(lambda: any(self.results.iterdir()) if not old else
                  any(self.results.glob("*.tmp.*")) or self.target.stat().st_size == 0)
            for part in (b"", ANSWER[:8]):
                writer.stdin.write(part)
                writer.stdin.flush()
                until(lambda: any(p.stat().st_size == len(part) for p in self.results.iterdir()))
                read = self.call("atlas:result", self.id)
                self.assertEqual((read.returncode, read.stdout), (0, old) if old else (1, b""))
            writer.stdin.write(ANSWER[8:])
            writer.stdin.close()
            self.assertEqual(writer.wait(timeout=5), 0)
            self.assertEqual(self.call("atlas:result", self.id).stdout, ANSWER)
            self.assertEqual(list(self.results.iterdir()), [self.target])

    def test_rename_failure(self):
        self.target.write_bytes(ANSWER)
        fake = self.ws / "bin/mv"
        fake.write_text("#!/bin/bash\nexit 42\n")
        fake.chmod(0o700)
        result = self.call("drain:respond", self.id, data=b"partial",
                           PATH=str(fake.parent) + ":/usr/bin:/bin")
        self.assertEqual(result.returncode, 42)
        self.assertEqual(self.target.read_bytes(), ANSWER)
        self.assertEqual(list(self.results.iterdir()), [self.target])

    def test_wrong_workspace(self):
        other = self.ws / "other"
        result = self.call("atlas:enqueue", data=b"{}", BRAIN_WORKSPACE=str(other))
        self.assertEqual(result.returncode, 2)
        self.assertFalse(other.exists())

    def test_terminal_skip(self):
        self.target.write_bytes(b'{"answer":"previous"}')
        new = self.call("atlas:enqueue", data=b'{}').stdout.decode().strip()
        flag = self.ws / "drainer.on"
        flag.touch()
        proc = self.worker(self.ws / "bin/fake-drainer.sh", self.ws)
        until(lambda: (self.results / (new + ".txt")).exists())
        flag.unlink()
        self.assertEqual(proc.wait(timeout=5), 0)
        self.assertEqual(self.target.read_bytes(), b'{"answer":"previous"}')
        self.assertEqual(self.call("atlas:result", new).stdout, ANSWER)

    def test_request_validation(self):
        function = HARNESS.split("check_request() {", 1)[1].split("\n}", 1)[0]
        for payload, identifier, valid in [
            (b"", self.id, False), (b"FAKE_ATLAS_OK", self.id, False),
            (ANSWER + ANSWER, self.id, False), (ANSWER, "fixture-1-1", False),
            (ANSWER, self.id, True),
        ]:
            self.target.write_bytes(payload)
            (self.ws / "read-ids").write_text(identifier + "\n")
            result = subprocess.run(["/bin/bash", "-c",
                                     "WS=$WORKSPACE; previous=0; check_request() {" + function +
                                     "\n}\ncheck_request"], env=self.env, capture_output=True, timeout=5)
            self.assertEqual(result.returncode == 0, valid, result.stderr)


if __name__ == "__main__":
    unittest.main()
