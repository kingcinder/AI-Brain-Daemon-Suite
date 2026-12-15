#!/usr/bin/env python3
"""helm-telemetry-deliver — deliver the ORIGINAL Brain Dashboard GUI to
Dither's codypc Desktop as brain-dashboard.html.

WINDOWS PORT (2026-12-03, harness fix run S3; minimal equivalent of the
scout-11 PowerShell port, which could not be located — substitution
noted in reports/S3.md).

Why the Linux version died: codypc was reinstalled with Windows
(Ghost Spectre, 2026-11-30). The old deliverer sent Linux bash
commands (test/grep/printf/sha256sum, /home/cody/Desktop paths, the
a1/nvr-emulator guard) to a Windows host. Two failure signatures in
~/.atlas-brain/logs/helm-telemetry-delivery.log:
  - PowerShell ParserError on every chunk (route 2, atlas-httpd runs
    PowerShell), and
  - "The command line is too long." — the old chunk command measured
    8,277 chars (guard 144 + body 8,133 at CHUNK=8000), over the
    cmd.exe 8,191-char limit on route 1 (ssh lands in cmd.exe).
Last OK 2026-11-28 20:52 UTC; on 2026-12-03 the Desktop file was
absent entirely (DEST_MISSING on the identity probe).

Fix design (mirrors the sheet-10 guard pattern codypc-exec itself
uses for its Windows-era REAL_PC probe):
  - Every remote command is `powershell -NoProfile -EncodedCommand
    <base64 UTF-16LE>` — valid syntax in BOTH shells the routes land
    in (cmd.exe on route 1, PowerShell on route 2).
  - The identity guard lives INSIDE every PowerShell payload:
    COMPUTERNAME=DESKTOP-B6NEHFT, USERNAME=cody, CPU matches
    "Ryzen 7 3700X", OS=Windows_NT; on mismatch it prints GUARD_FAIL
    and exits 99 before touching anything.
  - CHUNK=2400 base64 chars keeps the LONGEST possible command
    (chunk write) at ~7,300 chars total, under the 8,191 cmd.exe
    limit with margin; build_command() asserts < 8,000 and refuses
    to send anything longer.
  - DEST = C:\\Users\\cody\\Desktop\\brain-dashboard.html.

Preserved from the Linux version (all still load-bearing):
  - chunked base64, each chunk its OWN staging file written with a
    truncating write, per-chunk byte count verified remotely,
    assembly in order, SHA-256 verified against source BEFORE the
    file is moved into place, staging cleaned up after;
  - per-run (PID-suffixed) staging so overlapping runs cannot
    corrupt each other; every command idempotent under codypc-exec
    route-failover re-execution;
  - delivery serialization: exclusive non-blocking flock on
    ~/.atlas-brain/logs/helm-telemetry-deliver.lock; a run that loses
    prints SKIP and exits 2 (not a failure);
  - timeout pricing from codypc-exec's source: PER_ATTEMPT_TIMEOUT
    =30 -> route 1 <= 30s, route 2 <= 30+60=90s (outer backstop),
    worst case 120s strictly inside CALLER_TIMEOUT=170;
  - stale-staging sweep at startup (this scheme's staging files
    older than 30 minutes; the deliver-lock guarantees no other
    delivery is live);
  - stdout parsed separately from stderr (route 2 appends an
    "[exit N]" marker to stderr).

Stdout: one line — OK + sha256 + byte count, FAIL + reason, or
SKIP + reason.
Exit: 0 on verified delivery, 1 on failure, 2 on skip.
"""
import base64
import fcntl
import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
SRC = os.path.join(os.environ.get("WORKSPACE") or os.environ.get("BRAIN_WORKSPACE") or os.path.join(HOME, "workspace", "harness"), "brain-dashboard.html")
EXEC = os.path.join(HOME, "workspace", "bin", "codypc-exec")
DESKTOP = r"C:\Users\cody\Desktop"
DEST = DESKTOP + r"\brain-dashboard.html"
# This run's private staging paths (PID-suffixed, see docstring).
RUN = str(os.getpid())
STAGE_RUN = DESKTOP + rf"\.bd.b64.{RUN}"
DEST_TMP_RUN = DESKTOP + rf"\.bd.tmp.{RUN}"
CHUNK = 2400
CMD_LIMIT = 8000  # hard ceiling we assert; cmd.exe's real limit is 8191
# Identity guard prepended to EVERY PowerShell payload. On mismatch:
# prints GUARD_FAIL and exits 99 before any other statement runs.
GUARD_PS = (
    "if($env:COMPUTERNAME-ne'DESKTOP-B6NEHFT'"
    "-or$env:USERNAME-ne'cody'"
    "-or$env:OS-ne'Windows_NT'"
    "-or(Get-CimInstance Win32_Processor).Name-notmatch'Ryzen 7 3700X')"
    "{[Console]::Write('GUARD_FAIL');exit 99};"
)
# Per-attempt timeout handed to codypc-exec, and this script's caller
# budget (see module docstring): worst case 120s < 170s budget.
PER_ATTEMPT_TIMEOUT = 30
CALLER_TIMEOUT = 170
DELIVER_LOCK = os.path.join(HOME, ".atlas-brain", "logs",
                            "helm-telemetry-deliver.lock")
STALE_STAGING_MIN = 30
_lock_fd = None  # held for the process lifetime once acquired


def chunk_path(i):
    return f"{STAGE_RUN}.c{i:03d}"


def build_command(ps_body):
    """Wrap a PowerShell body (guard prepended) as an EncodedCommand
    invocation and assert the total stays under CMD_LIMIT."""
    ps = GUARD_PS + ps_body
    enc = base64.b64encode(ps.encode("utf-16-le")).decode("ascii")
    cmd = f"powershell -NoProfile -EncodedCommand {enc}"
    if len(cmd) >= CMD_LIMIT:
        raise ValueError(f"command too long: {len(cmd)} chars")
    return cmd


def run_remote(ps_body, timeout=CALLER_TIMEOUT):
    """Returns (rc, stdout, stderr) as SEPARATE streams (see the
    Linux version's note: route 2's "[exit N]" marker lives on
    stderr and must never be parsed as command output)."""
    env = dict(os.environ)
    env["CODYPC_EXEC_TIMEOUT"] = str(PER_ATTEMPT_TIMEOUT)
    p = subprocess.run([EXEC, build_command(ps_body)],
                       capture_output=True, text=True,
                       timeout=timeout, env=env)
    return p.returncode, (p.stdout or ""), (p.stderr or "")


def cleanup_remote():
    """Best-effort removal of THIS run's staging artifacts
    (wildcard on this run's PID-suffixed prefix only). Idempotent."""
    run_remote(f"Remove-Item '{STAGE_RUN}*','{DEST_TMP_RUN}' "
               f"-Force -ErrorAction SilentlyContinue")


def fail(msg):
    try:
        cleanup_remote()
    except Exception:
        pass
    print(f"FAIL {msg}")
    return 1


def acquire_deliver_lock():
    global _lock_fd
    os.makedirs(os.path.dirname(DELIVER_LOCK), exist_ok=True)
    fd = open(DELIVER_LOCK, "a+")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fd.close()
        return False
    _lock_fd = fd
    return True


def main():
    if not acquire_deliver_lock():
        print("SKIP another helm-telemetry delivery is in progress "
              "(not a route failure; nothing staged)")
        return 2
    try:
        with open(SRC, "rb") as f:
            data = f.read()
    except Exception as e:
        print(f"FAIL source unreadable: {e}")
        return 1
    sha = hashlib.sha256(data).hexdigest()
    b64 = base64.b64encode(data).decode("ascii")
    chunks = [b64[i:i + CHUNK] for i in range(0, len(b64), CHUNK)]
    n = len(chunks)

    # Startup sweep: this scheme's staging files older than
    # STALE_STAGING_MIN minutes (dead runs whose cleanup died with
    # the route). The deliver-lock guarantees no other delivery is
    # live, and this run's own files are fresh / not yet created.
    sweep = (f"Get-ChildItem '{DESKTOP}' -Force -Filter '.bd.*' "
             f"-ErrorAction SilentlyContinue | "
             f"Where-Object {{$_.LastWriteTime -lt "
             f"(Get-Date).AddMinutes(-{STALE_STAGING_MIN})}} | "
             f"Remove-Item -Force -ErrorAction SilentlyContinue")
    try:
        rc, out, err = run_remote(sweep)
        if "GUARD_FAIL" in out:
            return fail("staging cleanup: GUARD_FAIL")
    except Exception:
        pass

    for i, ch in enumerate(chunks):
        cpath = chunk_path(i)
        try:
            rc, out, err = run_remote(
                f"[IO.File]::WriteAllText('{cpath}','{ch}');"
                f"[Console]::Write((Get-Item '{cpath}').Length)")
        except Exception as e:
            return fail(f"chunk {i}: exec error {e}")
        if rc != 0 or "GUARD_FAIL" in out:
            return fail(f"chunk {i}: rc={rc} "
                        f"out={out.strip()[-120:]} err={err.strip()[-120:]}")
        nums = re.findall(r"\d+", out)  # stdout only: see run_remote
        if not nums or int(nums[-1]) != len(ch):
            return fail(f"chunk {i}: staged byte count mismatch "
                        f"(expected {len(ch)}, remote said "
                        f"{nums[-1] if nums else 'nothing'})")

    # Assemble this run's chunks, in order, into its staged file.
    # WriteAllText truncates, so re-execution is a no-op state-wise.
    assemble = (f"$s='';0..{n - 1}|ForEach-Object"
                f"{{$s+=[IO.File]::ReadAllText("
                f"('{STAGE_RUN}.c'+$_.ToString('000')))}};"
                f"[IO.File]::WriteAllText('{STAGE_RUN}',$s);"
                f"[Console]::Write($s.Length)")
    try:
        rc, out, err = run_remote(assemble)
    except Exception as e:
        return fail(f"assemble: exec error {e}")
    nums = re.findall(r"\d+", out)
    if rc != 0 or not nums or int(nums[-1]) != len(b64):
        return fail(f"assemble: staged byte count mismatch rc={rc} "
                    f"(expected {len(b64)}, remote said "
                    f"{nums[-1] if nums else 'nothing'} "
                    f"err={err.strip()[-120:]})")

    decode = (f"[IO.File]::WriteAllBytes('{DEST_TMP_RUN}',"
              f"[Convert]::FromBase64String("
              f"[IO.File]::ReadAllText('{STAGE_RUN}')));"
              f"[Console]::Write((Get-FileHash '{DEST_TMP_RUN}' "
              f"-Algorithm SHA256).Hash.ToLower())")
    try:
        rc, out, err = run_remote(decode)
    except Exception as e:
        return fail(f"decode: exec error {e}")
    m = re.findall(r"\b[0-9a-f]{64}\b", out)
    if rc != 0 or not m or m[-1] != sha:
        return fail(f"decoded hash mismatch rc={rc} "
                    f"remote={m[-1] if m else 'none'} local={sha} "
                    f"err={err.strip()[-120:]}")

    # Install: Move-Item only if the verified tmp file is still
    # there, so a failover re-execution after a successful move
    # hashes DEST instead of failing on the missing tmp file.
    install = (f"if(Test-Path '{DEST_TMP_RUN}')"
               f"{{Move-Item '{DEST_TMP_RUN}' '{DEST}' -Force}};"
               f"Remove-Item '{STAGE_RUN}*' -Force "
               f"-ErrorAction SilentlyContinue;"
               f"[Console]::Write((Get-FileHash '{DEST}' "
               f"-Algorithm SHA256).Hash.ToLower())")
    try:
        rc, out, err = run_remote(install)
    except Exception as e:
        return fail(f"install: exec error {e}")
    m = re.findall(r"\b[0-9a-f]{64}\b", out)
    if rc != 0 or not m or m[-1] != sha:
        return fail(f"installed hash mismatch rc={rc} "
                    f"err={err.strip()[-120:]}")
    print(f"OK {DEST} sha256={sha} bytes={len(data)} chunks={n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
