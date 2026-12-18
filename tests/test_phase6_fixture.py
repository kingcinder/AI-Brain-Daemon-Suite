"""Exercise only the embedded Phase 6 scripts, without starting a real provider."""
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest


HARNESS = Path(__file__).with_name("run_phase6_harness.sh").read_text(encoding="utf8")
REPO = Path(__file__).resolve().parents[1]
ATLAS_ASK = REPO / "skills/prefrontal-cortex-memory/scripts/atlas-ask.sh"
ANSWER = b'{"answer":"FAKE_ATLAS_OK"}'
ASK_DEADLINE = 2.0  # Outer guard leaves bounded signal/scheduling margin past --timeout 1.


def until(condition):
    deadline = time.monotonic() + 5
    while not condition():
        if time.monotonic() >= deadline:
            raise TimeoutError("fixture barrier")
        time.sleep(.01)


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.temp = temp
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

    def stub_openclaw(self, body):
        self.shim.write_text(
            "#!/bin/bash\nset -u\n"
            'printf "%s\\n" "$$" > "$WORKSPACE/openclaw.$$.pgid"\n'
            + body + "\n")

    def stub_groups(self):
        groups = set()
        for marker in self.ws.glob("openclaw.*.pgid"):
            try:
                groups.add(int(marker.read_text().strip()))
            except (OSError, ValueError):
                continue
        return groups

    @staticmethod
    def group_is_alive(pgid):
        try:
            os.killpg(pgid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    @staticmethod
    def kill_group(pgid):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass

    def kill_stub_groups(self, groups=None):
        for pgid in self.stub_groups() if groups is None else groups:
            self.kill_group(pgid)

    def run_ask(self, timeout, retries=0, *, date_stub=None, outer_deadline=ASK_DEADLINE):
        env = dict(self.env, PATH=str(self.ws / "bin") + ":/usr/bin:/bin")
        if date_stub is not None:
            fake_date = self.ws / "bin/date"
            fake_date.write_text("#!/bin/bash\n" + date_stub + "\n")
            fake_date.chmod(0o700)
        proc = subprocess.Popen(
            ["/bin/bash", str(ATLAS_ASK), "--user", "synthetic", "--timeout", str(timeout),
             "--retries", str(retries)],
            cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True)
        try:
            out, err = proc.communicate(timeout=outer_deadline)
            leaked = sorted(pgid for pgid in self.stub_groups() if self.group_is_alive(pgid))
            return {"timed_out": False, "returncode": proc.returncode,
                    "stdout": out, "stderr": err, "leaked_groups": leaked}
        except subprocess.TimeoutExpired:
            leaked = sorted(pgid for pgid in self.stub_groups() if self.group_is_alive(pgid))
            self.kill_stub_groups()
            self.kill_group(proc.pid)
            out, err = proc.communicate(timeout=5)
            return {"timed_out": True, "returncode": proc.returncode,
                    "stdout": out, "stderr": err, "leaked_groups": leaked}
        finally:
            self.kill_stub_groups()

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

    def test_killed_partial_writer_never_publishes_and_root_cleanup_follows_worker_exit(self):
        writer = self.worker(self.shim, "drain:respond", self.id)
        partial = b'{"answer":"INCOMPLETE'
        writer.stdin.write(partial)
        writer.stdin.flush()
        until(lambda: any(path.read_bytes() == partial for path in self.results.glob("*.tmp.*")))

        os.killpg(writer.pid, signal.SIGKILL)
        self.assertEqual(writer.wait(timeout=5), -signal.SIGKILL)
        until(lambda: not self.group_is_alive(writer.pid))
        self.assertFalse(self.group_is_alive(writer.pid), "writer descendants survived SIGKILL")
        self.assertFalse(self.target.exists(), "partial response became visible")
        result = self.call("atlas:result", self.id)
        self.assertEqual((result.returncode, result.stdout), (1, b""),
                         "incomplete response was accepted as a valid result")

        # The temporary root is removed only after the process group is dead.
        self.assertTrue(self.ws.exists())
        self.temp.cleanup()
        self.assertFalse(self.ws.exists())

    def test_single_drainer_terminal_skip_contract(self):
        import json

        queue = self.ws / "memory/spawn-queue.jsonl"
        request = json.loads(queue.read_text().splitlines()[0])
        queue.write_text(json.dumps(request) + "\n" + json.dumps(request) + "\n")
        # Instrument the fixture shim so duplicate queue delivery can prove
        # terminal skip by one drainer; this does not model concurrent claims.
        source = self.shim.read_text()
        source = source.replace(
            "  drain:next)\n",
            '  drain:next)\n    echo poll >> "$WS/drain-polls"\n')
        source = source.replace(
            "  drain:respond)\n",
            '  drain:respond)\n    echo "$2" >> "$WS/respond-attempts"\n')
        self.shim.write_text(source)

        flag = self.ws / "drainer.on"
        flag.touch()
        proc = self.worker(self.ws / "bin/fake-drainer.sh", self.ws)
        until(lambda: self.target.exists() and
              (self.ws / "drain-polls").exists() and
              len((self.ws / "drain-polls").read_text().splitlines()) >= 2)
        flag.unlink()
        self.assertEqual(proc.wait(timeout=5), 0)
        self.assertEqual((self.ws / "respond-attempts").read_text().splitlines(), [self.id])
        self.assertEqual(self.target.read_bytes(), ANSWER)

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

    def test_stalled_enqueue_is_bounded(self):
        self.stub_openclaw('case "$1" in\n  atlas:enqueue) sleep 10;;\n  *) exit 4;;\nesac')
        result = self.run_ask(1)
        self.assertFalse(result["timed_out"], "atlas:enqueue outlived the --timeout bound")
        self.assertEqual(result["leaked_groups"], [], "stalled enqueue left a process group alive")
        self.assertNotEqual(result["returncode"], 0)

    def test_uncertain_enqueue_timeout_is_not_retried(self):
        calls = self.ws / "enqueue.calls"
        self.stub_openclaw(
            f'case "$1" in\n'
            f'  atlas:enqueue) echo accepted >> "{calls}"; sleep 10;;\n'
            '  *) exit 4;;\n'
            'esac')
        result = self.run_ask(1, retries=2)
        self.assertEqual(calls.read_text().splitlines(), ["accepted"],
                         "uncertain enqueue was automatically retried")
        self.assertFalse(result["timed_out"], "uncertain enqueue exceeded the hard outer deadline")
        self.assertEqual(result["leaked_groups"], [], "uncertain enqueue left a process group alive")
        self.assertNotEqual(result["returncode"], 0, "stalled enqueue incorrectly succeeded")
        self.assertIn(b"UNCERTAIN", result["stderr"], "enqueue ambiguity was hidden from the caller")

    def test_accepted_enqueue_nonzero_without_id_is_uncertain(self):
        calls = self.ws / "enqueue.calls"
        self.stub_openclaw(
            f'case "$1" in\n'
            f'  atlas:enqueue) echo accepted >> "{calls}"; exit 7;;\n'
            '  *) exit 4;;\n'
            'esac')
        result = self.run_ask(1, retries=2)
        self.assertEqual(calls.read_text().splitlines(), ["accepted"],
                         "accepted enqueue without an ID was automatically retried")
        self.assertFalse(result["timed_out"], "nonzero enqueue exceeded the hard outer deadline")
        self.assertEqual(result["leaked_groups"], [], "nonzero enqueue left a process group alive")
        self.assertNotEqual(result["returncode"], 0, "enqueue without an ID incorrectly succeeded")
        self.assertIn(b"UNCERTAIN", result["stderr"],
                      "caller diagnostic did not report ambiguous enqueue acceptance")

    def test_stalled_result_is_bounded(self):
        self.stub_openclaw('case "$1" in\n  atlas:enqueue) printf fixture-1-1;;\n  atlas:result) sleep 10;;\n  *) exit 4;;\nesac')
        result = self.run_ask(1)
        self.assertFalse(result["timed_out"], "atlas:result outlived the --timeout bound")
        self.assertEqual(result["leaked_groups"], [], "stalled result left a process group alive")
        self.assertNotEqual(result["returncode"], 0)

    def test_known_id_retry_gets_a_fresh_per_attempt_budget(self):
        calls = self.ws / "enqueue.calls"
        self.stub_openclaw(
            f'case "$1" in\n'
            f'  atlas:enqueue) n=0; [ ! -f "{calls}" ] || n=$(tail -n 1 "{calls}"); '
            f'n=$((n+1)); printf "%s\\n" "$n" >> "{calls}"; '
            'if [ "$n" -eq 1 ]; then sleep 1.0; else sleep 2.0; fi; '
            'printf "fixture-1-%s" "$n";;\n'
            '  atlas:result) if [ "$2" = fixture-1-1 ]; then exit 4; fi; printf READY;;\n'
            '  *) exit 4;;\n'
            'esac')
        # The second enqueue lasts longer than the first attempt's remaining
        # time but fits within its documented fresh per-attempt budget. Keep a
        # full second of budget margin; the separate outer test deadline bounds
        # the complete retry sequence under a loaded CI runner.
        result = self.run_ask(3, retries=1, outer_deadline=7)
        self.assertFalse(result["timed_out"], "outer fixture deadline expired")
        self.assertEqual(result["returncode"], 0, result["stderr"])
        self.assertEqual(result["stdout"], b"READY")
        self.assertEqual(calls.read_text().splitlines(), ["1", "2"])
        self.assertEqual(result["leaked_groups"], [])

    def test_known_id_retry_count_is_capped(self):
        calls = self.ws / "enqueue.calls"
        results = self.ws / "result.ids"
        self.stub_openclaw(
            f'case "$1" in\n'
            f'  atlas:enqueue) n=0; [ ! -f "{calls}" ] || n=$(tail -n 1 "{calls}"); '
            f'n=$((n+1)); printf "%s\\n" "$n" >> "{calls}"; printf "fixture-1-%s" "$n";;\n'
            f'  atlas:result) echo "$2" >> "{results}"; exit 4;;\n'
            '  *) exit 4;;\n'
            'esac')
        result = self.run_ask(1, retries=1)
        self.assertFalse(result["timed_out"], "known-ID retry cap exceeded outer deadline")
        self.assertNotEqual(result["returncode"], 0)
        self.assertEqual(calls.read_text().splitlines(), ["1", "2"])
        self.assertEqual(results.read_text().splitlines(), ["fixture-1-1", "fixture-1-2"])
        self.assertEqual(result["leaked_groups"], [])

    def test_empty_success_result_is_not_reported_as_answer(self):
        calls = self.ws / "result.calls"
        self.stub_openclaw(
            f'case "$1" in\n'
            '  atlas:enqueue) printf fixture-1-1;;\n'
            f'  atlas:result) n=0; [ ! -f "{calls}" ] || n=$(cat "{calls}"); '
            f'n=$((n+1)); printf "%s" "$n" > "{calls}"; '
            'if [ "$n" -eq 1 ]; then exit 0; else printf READY; exit 0; fi;;\n'
            '  *) exit 4;;\n'
            'esac')
        result = self.run_ask(1)
        self.assertFalse(result["timed_out"], "empty result fixture exceeded hard deadline")
        self.assertEqual(result["returncode"], 0, result["stderr"])
        self.assertEqual(result["stdout"], b"READY",
                         "empty successful read was reported instead of polling for answer")

    def test_term_stops_wrapper_and_stalled_shim_group(self):
        self.stub_openclaw('case "$1" in\n  atlas:enqueue) sleep 10;;\n  *) exit 4;;\nesac')
        # Pre-seed the helm token so atlas-ask skips its `health` bootstrap
        # probe; otherwise that probe publishes the first pgid marker and
        # exits, and markers[0] is a dead group, not the stalled enqueue.
        (self.ws / "memory/.helm-token").write_text("fixture-token\n")
        env = dict(self.env, PATH=str(self.ws / "bin") + ":/usr/bin:/bin")
        proc = subprocess.Popen(
            ["/bin/bash", str(ATLAS_ASK), "--user", "synthetic", "--timeout", "10"],
            cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True)
        shim_group = None
        try:
            deadline = time.monotonic() + 5
            markers = []
            while time.monotonic() < deadline:
                markers = list(self.ws.glob("openclaw.*.pgid"))
                if markers:
                    break
                time.sleep(.01)
            self.assertTrue(markers, "stalled shim never published its process-group marker")
            shim_group = int(markers[0].read_text().strip())
            self.assertTrue(self.group_is_alive(shim_group), "shim exited before TERM was sent")

            signaled_at = time.monotonic()
            os.killpg(proc.pid, signal.SIGTERM)
            proc.communicate(timeout=1)
            self.assertLess(time.monotonic() - signaled_at, 1,
                            "atlas-ask did not stop promptly after TERM")
            self.assertNotEqual(proc.returncode, 0, "TERM was reported as successful")
            group_deadline = time.monotonic() + .25
            while self.group_is_alive(shim_group) and time.monotonic() < group_deadline:
                time.sleep(.01)
            self.assertFalse(self.group_is_alive(shim_group),
                             "TERM left the stalled shim process group running")
        finally:
            if shim_group is not None:
                self.kill_group(shim_group)
            self.kill_group(proc.pid)
            try:
                proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                self.kill_group(proc.pid)
                proc.communicate(timeout=5)

    def test_backward_clock_does_not_defeat_timeout(self):
        self.stub_openclaw('case "$1" in\n  atlas:enqueue) printf fixture-1-1;;\n  atlas:result) exit 4;;\n  *) exit 4;;\nesac')
        clock_file = self.ws / "clock-count"
        date_stub = (f"n=0; [ ! -f '{clock_file}' ] || n=$(cat '{clock_file}'); "
                     f"n=$((n+1)); printf '%s' \"$n\" > '{clock_file}'; "
                     "if [ \"$n\" -eq 1 ]; then echo 1000; else echo 900; fi")
        result = self.run_ask(1, date_stub=date_stub)
        self.assertFalse(result["timed_out"], "backward wall-clock jump made the queue wait unbounded")
        self.assertNotEqual(result["returncode"], 0)

    def test_invalid_timeout_is_rejected_before_enqueue(self):
        marker = self.ws / "enqueue-called"
        self.stub_openclaw(f'touch "{marker}"; exit 4')
        result = self.run_ask("not-a-number")
        self.assertFalse(result["timed_out"], "invalid timeout left atlas-ask polling indefinitely")
        self.assertNotEqual(result["returncode"], 0)
        self.assertFalse(marker.exists(), "invalid timeout reached the queue shim")

    def test_zero_timeout_fails_without_waiting(self):
        self.stub_openclaw('case "$1" in\n  atlas:enqueue) printf fixture-1-1;;\n  atlas:result) exit 4;;\n  *) exit 4;;\nesac')
        result = self.run_ask(0)
        self.assertFalse(result["timed_out"], "expired timeout exceeded outer deadline")
        self.assertNotEqual(result["returncode"], 0)

    def test_stopped_drainer_cleanup_is_bounded(self):
        openclaw = self.ws / "bin/openclaw"
        openclaw.write_text(
            '#!/bin/bash\n'
            'WS="${0%/bin/openclaw}"\n'
            'sleep 10 & child=$!\n'
            'printf "%s\\n" "$child" > "$WS/child.pid"\n'
            'wait "$child"\n')
        openclaw.chmod(0o700)
        drainer = self.ws / "bin/fake-drainer.sh"
        drainer.write_text(
            '#!/bin/bash\n'
            'WS="$1"\n'
            'while [ -f "$WS/drainer.on" ]; do\n'
            '  "$WS/bin/openclaw" drain:next\n'
            'done\n')
        drainer.chmod(0o700)
        start_body = HARNESS.split("start_drainer() {", 1)[1].split("\n}", 1)[0]
        stop_body = HARNESS.split("stop_drainer() {", 1)[1].split("\n}", 1)[0]
        script = (
            f'WS="{self.ws}"; DRAINER_PID="";\n'
            'start_drainer() {' + start_body + '\n}\n'
            'stop_drainer() {' + stop_body + '\n}\n'
            'start_drainer\n'
            'printf "%s\\n" "$DRAINER_PID" > "$WS/worker.pid"\n'
            'for _ in $(seq 1 50); do [ -s "$WS/child.pid" ] && break; sleep 0.02; done\n'
            '[ -s "$WS/child.pid" ] || exit 31\n'
            'worker=$DRAINER_PID\n'
            'stop_drainer\n'
            'stop_rc=$?\n'
            'if kill -0 "$worker" 2>/dev/null; then worker_alive=1; else worker_alive=0; fi\n'
            'wait "$worker" 2>/dev/null\n'
            'second_wait_rc=$?\n'
            'printf "%s %s %s\\n" "$stop_rc" "$second_wait_rc" "$worker_alive" > "$WS/stop.result"\n')
        proc = subprocess.Popen(["/bin/bash", "-c", script], env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                start_new_session=True)
        try:
            proc.communicate(timeout=ASK_DEADLINE)
            self.assertEqual(proc.returncode, 0)
            stop_rc, second_wait_rc, worker_alive = map(
                int, (self.ws / "stop.result").read_text().split())
            self.assertEqual(stop_rc, 0, "stop_drainer reported cleanup failure")
            self.assertIn(second_wait_rc, (127, 143), "worker wait returned an unexpected status")
            self.assertEqual(worker_alive, 0, "stop_drainer left its worker unreaped")
            child = int((self.ws / "child.pid").read_text())
            self.assertFalse(self.pid_is_alive(child), "stop_drainer left the blocked child running")
        except subprocess.TimeoutExpired:
            self.fail("stop_drainer waited beyond the hard outer deadline")
        finally:
            if (self.ws / "worker.pid").exists():
                try:
                    self.kill_group(int((self.ws / "worker.pid").read_text()))
                except ValueError:
                    pass
            if proc.poll() is None:
                self.kill_group(proc.pid)
            try:
                proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                self.kill_group(proc.pid)
                proc.communicate(timeout=5)

    @staticmethod
    def pid_is_alive(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        stat = Path(f"/proc/{pid}/stat")
        if stat.exists():
            return stat.read_text().split()[2] != "Z"
        return True


if __name__ == "__main__":
    unittest.main()
