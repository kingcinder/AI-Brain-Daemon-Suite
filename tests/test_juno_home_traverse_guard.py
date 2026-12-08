import os
from pathlib import Path
import shutil
import subprocess

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "bin" / "juno-home-traverse-guard.sh"


@pytest.fixture
def guard_fixture(tmp_path):
    if os.name == "nt":
        pytest.skip("POSIX identity and ACL fixture runs on Linux")
    bash = shutil.which("bash")
    if not bash:
        pytest.skip("bash is required")
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    allow_file = tmp_path / "allowed-paths"
    acl_log = tmp_path / "setfacl.log"
    (fake_bin / "id").write_text(
        "#!/bin/sh\n[ \"$1\" = -u ] && { echo 0; exit 0; }\nexit 0\n", encoding="utf-8")
    (fake_bin / "runuser").write_text(
        "#!/bin/sh\n"
        "[ \"$1\" = -u ] || exit 2\nshift 2\n[ \"$1\" = -- ] || exit 2\nshift\n"
        "[ \"$1\" = test ] || exit 2\nmode=$2; target=$3\n"
        "grep -Fxq -- \"$target\" \"$ALLOW_FILE\" || exit 1\nexit 0\n", encoding="utf-8")
    (fake_bin / "setfacl").write_text(
        "#!/bin/sh\n"
        "[ \"$1\" = -m ] || exit 2\n"
        "[ \"$2\" = u:juno:--x ] || exit 2\n"
        "echo \"$3\" >> \"$ACL_LOG\"\n"
        "echo \"$3\" >> \"$ALLOW_FILE\"\n", encoding="utf-8")
    for command in fake_bin.iterdir():
        command.chmod(0o755)

    home = tmp_path / "home" / "hatch"
    brain = home / ".juno-brain"
    workspace = brain / "workspace"
    workspace.mkdir(parents=True)
    state = workspace / "WOMB_STATE.md"
    state.write_text("fixture\n", encoding="utf-8")
    cache = brain / "pkg-cache"
    cache.mkdir()
    env = dict(os.environ, PATH=f"{fake_bin}:{os.environ['PATH']}",
               HATCH_HOME_ROOT=str(home), JUNO_USER_NAME="juno",
               JUNO_STATE_FILE=str(state), JB_ROOT=str(brain),
               ALLOW_FILE=str(allow_file), ACL_LOG=str(acl_log))
    return home, brain, state, allow_file, acl_log, env, bash


def run_guard(fixture):
    return subprocess.run([fixture[-1], str(SCRIPT)], env=fixture[-2],
                          capture_output=True, text=True, check=False)


def test_guard_repairs_only_lost_home_traverse(guard_fixture):
    home, brain, state, allowed, log, env, bash = guard_fixture
    allowed.write_text(f"{brain}\n{state}\n", encoding="utf-8")

    result = run_guard((home, brain, state, allowed, log, env, bash))

    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("restored-traverse-only:")
    assert log.read_text(encoding="utf-8").splitlines() == [str(home)]
    assert str(state) not in log.read_text(encoding="utf-8")


def test_guard_refuses_to_widen_workspace_if_state_read_is_denied(guard_fixture):
    home, brain, state, allowed, log, env, bash = guard_fixture
    allowed.write_text(f"{home}\n{brain}\n", encoding="utf-8")

    result = run_guard((home, brain, state, allowed, log, env, bash))

    assert result.returncode != 0
    assert "workspace_state_read_failed" in result.stderr
    assert not log.exists()


def test_guard_is_idempotent_when_approved_read_path_works(guard_fixture):
    home, brain, state, allowed, log, env, bash = guard_fixture
    allowed.write_text(f"{home}\n{brain}\n{state}\n", encoding="utf-8")

    result = run_guard((home, brain, state, allowed, log, env, bash))

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "healthy:traverse-only-and-state-readable"
    assert not log.exists()
