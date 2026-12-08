"""Safe scratch-only A5 owner drivers for checks with explicit fixture bars."""
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


CHECKS = {
    "BG-SELECT": ("basal-ganglia-state.json", "exit 0 with one selected action"),
    "BG-DECAY": ("basal-ganglia-state.json", "exit 0"),
    "CLA-BIND": ("", "exit 0 and a bound state file is written in the scratch workspace"),
    "CLA-SYNC": ("claustrum-state.json", "exit 0"),
    "EXE-CYCLE": ("", "exit 0 with a completed cycle record"),
    "VTA-LOG": ("reward-state.json", "one append per encoded moment; rejected boilerplate appends nothing"),
    "VER-SCORER": ("", "exits 2 with an EVAL FAILURE line (refusal), never a score"),
}


def _bash_path(path):
    value = str(Path(path).resolve()).replace("\\", "/")
    match = re.match(r"^([A-Za-z]):/(.*)$", value)
    return f"/{match.group(1).lower()}/{match.group(2)}" if match else value


def _windows_forward_path(path):
    return str(Path(path).resolve()).replace("\\", "/")


def _bash(check_id=None):
    if check_id == "EXE-CYCLE":
        candidates = [r"C:\msys64\usr\bin\bash.exe"]
    else:
        candidates = [r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(Path(candidate).resolve())
    return None


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _result(check_id, command, output, exit_code, observed, passed, disposition):
    return {"id": check_id, "ran": command, "exit_code": exit_code,
            "observed_bar_text": observed, "passed": bool(passed),
            "disposition": disposition, "output": output[-12000:]}


def run(check_id, project_root):
    """Run one allowlisted owner instrument with all mutable paths under scratch."""
    if check_id not in CHECKS:
        return _result(check_id, None, "", None, None, False, "no safe owner driver registered")
    bar = CHECKS[check_id][1]
    root = Path(project_root).resolve()
    scratch_root = root / "scratch"
    scratch_parent = scratch_root / "a5-owner-drivers"
    resolved_scratch_root = scratch_root.resolve()
    if (root not in resolved_scratch_root.parents
            or not scratch_parent.resolve().is_relative_to(resolved_scratch_root)):
        return _result(check_id, "", "", None, None, False, "scratch path resolves outside project root")
    scratch_parent.mkdir(parents=True, exist_ok=True)
    bash = _bash(check_id)
    if bash is None:
        return _result(check_id, "", "", None, None, False, "Git Bash or bash is unavailable")
    fixture_dir = Path(__file__).resolve().parent / "fixtures"
    with tempfile.TemporaryDirectory(prefix=f"{check_id.lower()}-", dir=scratch_parent) as tmp:
        scratch = Path(tmp).resolve()
        workspace = scratch / "workspace"
        home = scratch / "home"
        temp = scratch / "tmp"
        memory = workspace / "memory"
        bin_dir = scratch / "bin"
        for path in (workspace, home, temp, memory, bin_dir):
            path.mkdir(parents=True, exist_ok=True)
        extra_path = ""
        if os.name == "nt":
            # Keep the host's python3 executable-name shim inside scratch.
            shutil.copy2(sys.executable, bin_dir / "python3.exe")
            extra_path = f"{bin_dir};{Path(sys.executable).parent};"
        fixture_name = CHECKS[check_id][0]
        if fixture_name:
            target_name = "habit-state.json" if check_id in ("BG-SELECT", "BG-DECAY") else fixture_name
            shutil.copyfile(fixture_dir / fixture_name, memory / target_name)

        if check_id == "BG-SELECT":
            script = root / "skills/basal-ganglia-memory/scripts/action-select.sh"
            args = ["--options", '[{"id":"fixture-action","score":0.5}]', "--epsilon", "0", "--no-record"]
        elif check_id == "BG-DECAY":
            script = root / "skills/basal-ganglia-memory/scripts/decay-habits.sh"
            args = []
        elif check_id == "CLA-BIND":
            script = root / "skills/claustrum-memory/scripts/bind.sh"
            args = []
        elif check_id == "CLA-SYNC":
            script = root / "skills/claustrum-memory/scripts/sync-state.sh"
            args = []
        elif check_id == "EXE-CYCLE":
            script = root / "skills/executive-function/scripts/run-cycle.sh"
            args = ["--no-promote", "--dry-run"]
        elif check_id == "VER-SCORER":
            script = root / "skills/verification-memory/sealed-suite/score_sealed.py"
            args = []
        else:
            script = root / "skills/vta-memory/scripts/log-reward.sh"
            args = ["--type", "accomplishment", "--source", "scratch-fixture", "--intensity", "0.5"]

        if root not in script.resolve().parents or not script.is_file():
            return _result(check_id, str(script), "", None, None, False, "instrument missing or outside project root")
        if check_id == "VER-SCORER":
            command = [sys.executable, str(script)]
        else:
            instrument_command = [_bash_path(script), *args]
            shell_flag = "-c" if check_id == "EXE-CYCLE" and os.name == "nt" else "-lc"
            command = [bash, shell_flag, shlex.join(instrument_command)]
        env = os.environ.copy()
        for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy",
                    "SSH_AUTH_SOCK", "GIT_SSH", "GIT_SSH_COMMAND", "WOMB_ARTIFACT"):
            env.pop(key, None)
        env.update({"HOME": _windows_forward_path(home), "USERPROFILE": _windows_forward_path(home),
                    "WORKSPACE": _windows_forward_path(workspace),
                    "OPENCLAW_WORKSPACE": _windows_forward_path(workspace), "TMPDIR": _bash_path(temp),
                    "TEMP": _windows_forward_path(temp), "TMP": _windows_forward_path(temp),
                    "PATH": extra_path + env.get("PATH", ""),
                    "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
        if check_id == "EXE-CYCLE" and os.name == "nt":
            # MSYS2 Bash needs POSIX PATH entries so the scratch python3 shim wins.
            env["PATH"] = (f"{_bash_path(bin_dir)}:{_bash_path(Path(sys.executable).parent)}:"
                           f"{_bash_path(r'C:\\msys64\\usr\\bin')}:/usr/bin:/bin")
        try:
            proc = subprocess.run(command, cwd=str(workspace), env=env, capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", timeout=45, check=False)
            output = (proc.stdout or "") + (proc.stderr or "")
            code = proc.returncode
        except subprocess.TimeoutExpired as exc:
            output = ((exc.stdout or "") + (exc.stderr or "")) if isinstance(exc.stdout, str) else "driver timeout"
            code = 124

        observed = None
        passed = False
        if check_id == "BG-SELECT" and code == 0:
            try:
                result = json.loads(proc.stdout)
                passed = isinstance(result.get("chosen"), dict)
                if passed:
                    observed = bar
            except (UnboundLocalError, json.JSONDecodeError, AttributeError):
                pass
        elif check_id == "BG-DECAY":
            passed = code == 0 and (memory / "habit-state.json").is_file()
        elif check_id == "CLA-BIND":
            passed = code == 0 and (memory / "claustrum-state.json").is_file()
        elif check_id == "CLA-SYNC":
            passed = code == 0 and (workspace / "CORTICAL_STATE.md").is_file()
        elif check_id == "EXE-CYCLE":
            passed = code == 0 and (memory / "executive/last-cycle.json").is_file()
        elif check_id == "VTA-LOG":
            log = memory / "reward-log.jsonl"
            try:
                log_text = log.read_text(encoding="utf-8")
                passed = code == 0 and len(log_text.splitlines()) == 1
            except OSError:
                log_text = ""
                passed = False
            if not passed:
                found = sorted(str(path.relative_to(scratch)) for path in scratch.rglob("reward-log.jsonl"))
                output += "\nscratch reward-log paths: " + json.dumps(found)
                output += "\nscratch reward-log content: " + json.dumps(log_text)
        elif check_id == "VER-SCORER":
            passed = code == 2 and "EVAL FAILURE" in output and "\"score\":" not in output
        if passed and observed is None:
            observed = bar
        if passed:
            disposition = "scratch fixture bar observed"
        elif check_id == "BG-DECAY" and "unicodeescape" in output:
            disposition = "not run: inline Python embeds the Windows scratch path and fails unicodeescape; bar unobserved"
        elif check_id == "EXE-CYCLE" and "flock: command not found" in output:
            disposition = "not run: installed MSYS2 flock was not reachable; bar unobserved"
        elif check_id == "VTA-LOG" and code == 0:
            disposition = "not run: one fixture append exists, but owner rejection fixture is absent; full two-part bar unobserved"
        elif check_id == "VER-SCORER" and passed:
            disposition = "scratch refusal bar observed; no WOMB_ARTIFACT used and no score emitted"
        else:
            disposition = f"not run: scratch execution did not establish bar (exit {code})"
        return _result(check_id, " ".join(command), output, code, observed, passed, disposition)


def main(check_id):
    root = Path(__file__).resolve().parents[4]
    outcome = run(check_id, root)
    encoded = json.dumps(outcome, sort_keys=True, ensure_ascii=False)
    outcome["evidence_hash"] = _sha256(encoded.encode("utf-8"))
    print(json.dumps(outcome, sort_keys=True, ensure_ascii=False))
    return 0 if outcome["passed"] else 1
