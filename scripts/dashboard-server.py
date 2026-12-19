#!/usr/bin/env python3
"""dashboard-server.py — Always-on serve mode for the Brain Dashboard.

Serves $WORKSPACE over HTTP and keeps the dashboard live:

  * `/` and `/brain-dashboard.html` — the dashboard with an injected
    auto-refresh script that polls `/__dashboard_mtime` and calls
    `location.reload()` the instant the file changes (a job regenerated it).
    Your selected tab survives reloads because the dashboard keeps it in
    `localStorage` (the builder's own behavior). A second injected line sets
    `window.__DASH_TOKEN`, required to authorize the regenerate endpoint.
  * `/__dashboard_mtime` — `{"mtime": <st_mtime_ns>}` for
    brain-dashboard.html; this is what the injected script polls.
  * `/__fragments` — live fragment inventory from
    `$WORKSPACE/memory/dashboard-fragments/*.json`: id + mtime_ns + size, so
    the page's status bar can detect fragment changes without reloading.
  * `/__daemon` — sanitized daemon status: heartbeat (lastBeat/beatCount/
    lastChosenAction from heartbeat-state.json) + per-job stats and the most
    recent successful job run (from deep-brain-kernel-state.json) + the M7
    autonomy contract mode (memory/self-mod/autonomy-state.json).
  * `/__subconscious` — the subconscious organ's snapshot
    (memory/subconscious.json, read-fallback to the pre-rename
    memory/heart.json alias shim) merged with a live subconscious tail
    (last twelve recorded turns), between snapshot cycles. Read-auth
    gated like every read route and strictly read-only: this handler
    never writes, snapshots, or appends. `/__heart` is kept as a
    read-only alias shim for the same payload.
  * `POST /__regenerate` — **regen-token-gated** (header-only
    X-Dashboard-Regen-Token + X-Dashboard-CSRF: 1; never injected, never
    a cookie). Runs every skill's sync-state.sh
    (falling back to generate-dashboard.sh) across `$SUITE_ROOT/skills/*`
    with WORKSPACE set, then one canonical dashboard-builder.sh assembly —
    the "Regenerate now" button in the dashboard header.
  * everything else — static file served from $WORKSPACE, traversal-guarded
    by the stdlib handler and restricted to browser-renderable assets.

Stdlib-only (http.server, json, subprocess, secrets) — no pip dependencies,
same python3 the daemon already requires.

Env:
  WORKSPACE                 default $HOME/workspace/harness
  SUITE_ROOT                repo/deployed root containing skills/ (default:
                            parent of this script's directory)
  DASHBOARD_HOST            default 127.0.0.1 (loopback only)
  DASHBOARD_PORT            default 8123
  DASHBOARD_REFRESH_SECONDS default 5
  DASHBOARD_READ_TOKEN      optional; when set, page + read APIs + static
                            assets require it (X-Dashboard-Token header,
                            Authorization: Bearer/Basic, or the cookie set
                            after a successful header/Basic auth). When
                            unset, reads rely on the loopback/Host boundary
                            ONLY — no token is minted, injected, or cookied.
  DASHBOARD_REGEN_TOKEN     required for POST /__regenerate; header-only
                            (X-Dashboard-Regen-Token + X-Dashboard-CSRF: 1).
                            Unset = regenerate disabled (fail closed).
                            Never injected into the page, never a cookie.

Run directly for debugging, via `scripts/serve-dashboard.sh` (recommended —
start/stop/status/restart/foreground), or under the optional
`aibrain-dashboard.service` (systemd --user).
"""

import glob
import json
import os
import secrets
import shutil
import socket
import subprocess
import threading
from collections import deque
import sys
import threading
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

WORKSPACE = os.path.expanduser(os.environ.get("WORKSPACE") or os.environ.get("BRAIN_WORKSPACE") or "~/workspace/harness")
SUITE_ROOT = os.environ.get("SUITE_ROOT") or os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
HOST = os.environ.get("DASHBOARD_HOST") or "127.0.0.1"
# Host allowlist (F7, DNS-rebinding): the token is injected into the served
# page, so anyone who can fetch the page can regenerate. A malicious site
# resolving to 127.0.0.1 arrives with ITS hostname in Host: — reject any
# Host that is not loopback, the configured bind host, or explicitly
# allowed via DASHBOARD_ALLOWED_HOSTS (comma-separated, e.g. a tunnel name).
ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}
if HOST not in ("0.0.0.0", "::", "*"):
    ALLOWED_HOSTS.add(HOST.lower())
for _h in os.environ.get("DASHBOARD_ALLOWED_HOSTS", "").split(","):
    if _h.strip():
        ALLOWED_HOSTS.add(_h.strip().lower())
PORT = int(os.environ.get("DASHBOARD_PORT", "8123"))
REFRESH_SECONDS = int(os.environ.get("DASHBOARD_REFRESH_SECONDS", "5"))
DASHBOARD = os.path.join(WORKSPACE, "brain-dashboard.html")
FRAGMENTS_DIR = os.path.join(WORKSPACE, "memory", "dashboard-fragments")
# Regenerate outcomes land in the dashboard log (fix-all F-12, 2026-11-28):
# generator failures used to go to DEVNULL, leaving a silently failing
# organ writer with no evidence trail anywhere.
REGEN_LOG = os.path.join(os.path.dirname(WORKSPACE), "logs", "aibrain-dashboard.log")
_REGEN_LOCK = threading.Lock()  # single-flight regenerate (C13)


def _tail_lines(path, max_bytes=1048576):
    """Bounded tail reader for append-only ledgers (C13)."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - max_bytes))
            return fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []


def _watchdog_thread():
    addr = os.environ.get("NOTIFY_SOCKET")
    if not addr:
        return
    if addr.startswith("@"):
        addr = "\0" + addr[1:]
    while True:
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
                s.settimeout(2)
                s.connect(addr)
                s.sendall(b"WATCHDOG=1")
        except OSError:
            pass
        threading.Event().wait(30)


def _regen_log(line):
    try:
        os.makedirs(os.path.dirname(REGEN_LOG), exist_ok=True)
        ts = datetime.now().astimezone().isoformat(timespec="seconds")
        with open(REGEN_LOG, "a") as fh:
            fh.write("%s [dashboard-server] %s\n" % (ts, line))
    except OSError:
        pass


def _bash_path(path):
    """Translate native Windows paths for Git Bash/MSYS child processes."""
    if os.name == "nt":
        drive, tail = os.path.splitdrive(os.path.abspath(path))
        if drive:
            return "/" + drive[0].lower() + tail.replace("\\", "/")
    return path


BASH = shutil.which("bash") or "bash"

# C6 auth split — read and regenerate are separate authorizations:
#
# READ: DASHBOARD_READ_TOKEN (operator-configured). When set, the page,
# read APIs, and static assets require it. It may arrive via the
# X-Dashboard-Token header, Authorization Bearer/Basic (password = token),
# or the HttpOnly cookie — and that cookie is set ONLY after a successful
# header/Basic authentication, never on an error response and never for
# an unauthenticated page load (the old code set a valid cookie on 403s
# and injected the token into the unauthenticated page, so the "token"
# authenticated nothing). When unset, no read token exists: reads rely
# on the loopback bind + Host allowlist boundary alone, stated plainly.
#
# REGENERATE (mutation, executes skill scripts): DASHBOARD_REGEN_TOKEN,
# a distinct credential, header-only. Cookies NEVER authorize a mutation
# (SameSite is port-blind, so a same-host other-port page could ride the
# cookie cross-port). The request must also carry X-Dashboard-CSRF: 1 —
# a custom header a cross-origin form/simple request cannot set — and,
# when Origin is present, it must match this server's scheme/host/port
# exactly. The regen token is never injected into the page (so dashboard
# XSS cannot read it) and never set as a cookie; the operator supplies
# it to the page per browser session. Unset = regenerate disabled.
READ_TOKEN = os.environ.get("DASHBOARD_READ_TOKEN") or ""
REGEN_TOKEN = os.environ.get("DASHBOARD_REGEN_TOKEN") or ""
AUTH_COOKIE_NAME = "aibrain_dash_token"
AUTH_COOKIE = (
    f"{AUTH_COOKIE_NAME}={READ_TOKEN}; HttpOnly; SameSite=Strict; "
    "Path=/; Max-Age=86400"
) if READ_TOKEN else ""
# Single-flight regenerate: one assembly at a time, 429 for the rest
# (no unbounded thread/process fan-out from parallel POSTs).
_REGEN_LOCK = threading.Lock()

# The dashboard is self-contained (fragments are inlined at build time), so
# only browser-renderable assets are ever served statically. Everything else
# under $WORKSPACE — .py, .sh, .json, .jsonl, .md, proposal stores,
# provenance, audit logs — is brain internals, never GUI assets, and 404s.
SAFE_EXTENSIONS = (
    ".html", ".htm", ".css", ".js", ".png", ".jpg", ".jpeg",
    ".svg", ".ico", ".webp", ".gif", ".woff", ".woff2", ".ttf",
)

REFRESH_SCRIPT = """<script>
(function () {
  var last = null;
  function poll() {
    fetch('/__dashboard_mtime?t=' + Date.now(), {cache: 'no-store'})
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (last === null) { last = d.mtime; return; }
        if (d.mtime !== last) { location.reload(); }
      })
      .catch(function () {});
  }
  setInterval(poll, %(poll_ms)d);
})();
</script>
""" % {"poll_ms": REFRESH_SECONDS * 1000}
# Read-token JS handle, appended ONLY to a page served after successful
# read authentication (see _serve_dashboard). Read-only: it cannot
# authorize /__regenerate, so XSS theft of it is not code execution.
READ_TOKEN_SCRIPT = (
    "<script>window.__DASH_TOKEN = %s;</script>\n" % json.dumps(READ_TOKEN)
) if READ_TOKEN else ""


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # directory=WORKSPACE makes the stdlib static-file path serve only
        # files under the workspace and blocks `..` traversal by default.
        super().__init__(*args, directory=WORKSPACE, **kwargs)

    def log_message(self, fmt, *args):
        # Never log the query string (a token pasted into a URL must not
        # persist in the journal/log).
        if args and isinstance(args[0], str) and "?" in args[0]:
            args = (args[0].split("?", 1)[0] + "?<redacted>",) + args[1:]
        sys.stderr.write("[dashboard-server] %s\n" % (fmt % args))

    # ── helpers ─────────────────────────────────────────────────────────
    @staticmethod
    def _token_eq(presented, expected):
        if not presented or not expected:
            return False
        # compare_digest on str raises for non-ASCII; compare bytes.
        return secrets.compare_digest(
            presented.encode("utf-8", "replace"), expected.encode())

    def _read_auth(self):
        """(ok, via_credential) for READ authorization.

        No DASHBOARD_READ_TOKEN configured -> (True, False): reads rely
        on the loopback/Host boundary; nothing is minted or cookied.
        Configured -> header/Bearer/Basic credential, or the cookie set
        after an earlier successful credential auth. via_credential is
        True only for header/Basic, the sole moments a cookie may be set.
        """
        if not READ_TOKEN:
            return (True, False)
        if self._token_eq(self.headers.get("X-Dashboard-Token"), READ_TOKEN):
            return (True, True)
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer ") and self._token_eq(auth[7:].strip(), READ_TOKEN):
            return (True, True)
        if auth.startswith("Basic "):
            import base64
            try:
                decoded = base64.b64decode(auth[6:].strip()).decode("utf-8", "replace")
            except Exception:
                decoded = ""
            if self._token_eq(decoded.split(":", 1)[-1], READ_TOKEN):
                return (True, True)
        for part in self.headers.get("Cookie", "").split(";"):
            part = part.strip()
            if part.startswith(AUTH_COOKIE_NAME + "=") and self._token_eq(
                    part[len(AUTH_COOKIE_NAME) + 1:], READ_TOKEN):
                return (True, False)
        return (False, False)

    def _regen_auth_ok(self):
        """Mutation authorization: header-only, CSRF header required.

        Cookies never authorize regenerate. Unset DASHBOARD_REGEN_TOKEN
        disables the endpoint entirely (fail closed).
        """
        if not REGEN_TOKEN:
            return False
        if self.headers.get("X-Dashboard-CSRF") != "1":
            return False
        return self._token_eq(
            self.headers.get("X-Dashboard-Regen-Token"), REGEN_TOKEN)

    def _host_ok(self):
        host = (self.headers.get("Host") or "").strip().lower()
        if host.startswith("["):  # [::1]:8123
            host = host[1:].split("]", 1)[0]
        elif host.count(":") == 1:
            host = host.rsplit(":", 1)[0]
        return host in ALLOWED_HOSTS

    def _origin_ok(self):
        # Browsers send Origin on POST; if present it must match this
        # server exactly — scheme, allowed host, AND port. (Hostname-only
        # checking let any same-host other-port page ride the cookie:
        # SameSite ignores port.) Absent Origin (curl/local tooling)
        # falls back to Host + the header-only regen credential, which a
        # cross-origin browser request cannot set without preflight.
        origin = self.headers.get("Origin")
        if origin:
            from urllib.parse import urlparse
            u = urlparse(origin)
            if u.scheme != "http":
                return False
            if (u.hostname or "").lower() not in ALLOWED_HOSTS:
                return False
            if (u.port or 80) != PORT:
                return False
        fetch_site = (self.headers.get("Sec-Fetch-Site") or "").lower()
        if fetch_site and fetch_site not in ("same-origin", "none"):
            return False
        return True

    def _security_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        # Tightened (C6): default-deny, per-directive allowlists, no
        # off-origin loads (the builder no longer @imports web fonts).
        # 'unsafe-inline' remains ONLY for script/style because fragment
        # scripts/styles are inlined by design — removing it requires
        # externalizing/hashing fragment code (residual, see report).
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "font-src 'self' data:; connect-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
            "form-action 'none'")

    def _dashboard_mtime_ns(self):
        try:
            return os.stat(DASHBOARD).st_mtime_ns
        except OSError:
            return 0

    def _send_json(self, obj, status=200, set_cookie=False):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self._security_headers()
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        # Cookie ONLY after successful credential auth (C6) — never on
        # 403/error responses, never unauthenticated.
        if set_cookie and AUTH_COOKIE:
            self.send_header("Set-Cookie", AUTH_COOKIE)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _load_json(self, path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    # ── payloads ────────────────────────────────────────────────────────
    def _fragments_payload(self):
        frags = []
        if os.path.isdir(FRAGMENTS_DIR):
            for fn in sorted(os.listdir(FRAGMENTS_DIR)):
                if not fn.endswith(".json"):
                    continue
                p = os.path.join(FRAGMENTS_DIR, fn)
                try:
                    st = os.stat(p)
                    frags.append({"id": fn[:-5], "mtime_ns": st.st_mtime_ns, "size": st.st_size})
                except OSError:
                    continue
        last = max((f["mtime_ns"] for f in frags), default=0)
        return {"count": len(frags), "fragments": frags, "lastChanged_ns": last}


    def _subconscious_payload(self):
        """Subconscious snapshot + live ledger tail. Read-only: no file
        is written, no snapshot is triggered, no ledger entry appended —
        the only writers are the organ's own snapshot/append paths."""
        payload = self._load_json(os.path.join(WORKSPACE, "memory", "subconscious.json"))
        if not isinstance(payload, dict):  # alias shim: pre-rename state
            payload = self._load_json(os.path.join(WORKSPACE, "memory", "heart.json"))
        if not isinstance(payload, dict):
            payload = {"schema": 1, "organ": "subconscious", "present": False,
                     "thought_ledger": {"path": "memory/thought-ledger.jsonl",
                                        "total": 0, "recent": []}}
        ledger_path = os.path.join(WORKSPACE, "memory", "thought-ledger.jsonl")
        recent = deque(maxlen=12)  # subconscious: last twelve turns
        total = 0
        try:
            for line in _tail_lines(ledger_path):
                if not line.strip():
                    continue
                total += 1
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if isinstance(entry, dict) and entry.get("thought") is not None:
                    recent.append({
                        "timestamp": entry.get("timestamp") or entry.get("ts"),
                        "session": entry.get("session"),
                        "thought": entry.get("thought"),
                        "decision": entry.get("decision"),
                        "salience": entry.get("salience"),
                        "organs": entry.get("organs") or [],
                    })
        except OSError:
            pass
        if recent:
            ledger = payload.get("thought_ledger")
            if not isinstance(ledger, dict):
                ledger = {}
                payload["thought_ledger"] = ledger
            ledger["recent"] = list(recent)
            payload["subconscious"] = list(recent)
            # _tail_lines is byte-bounded, so `total` is a floor; never
            # report fewer thoughts than the snapshot counted.
            ledger["total"] = max(total, ledger.get("total") or 0)
            salience = payload.get("salience")
            if isinstance(salience, dict) and recent[-1].get("salience") is not None:
                salience["latest"] = recent[-1]["salience"]
        payload["served_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return payload

    def _daemon_payload(self):
        payload = {"heartbeat": None, "jobs": {"stats": {}, "lastFired": {}, "history": {}}, "summary": {"lastJobRun": None, "unhealthyJobs": []}, "autonomy": None, "lastDeferral": None}
        # M7/M8: the operational autonomy contract (auto_mode vs steward_mode)
        # persisted by deep-brain-kernel.py --autonomy, so the status bar can
        # show the mode + evidence the suite is (or isn't) self-deploying under.
        au = self._load_json(os.path.join(WORKSPACE, "memory", "self-mod", "autonomy-state.json"))
        if isinstance(au, dict) and au.get("mode"):
            payload["autonomy"] = {
                "mode": au.get("mode"),
                # Strict truthiness, matching the history parse below.
                "auto": au.get("auto") is True,
                "computed_at": au.get("computed_at"),
                "evidence": au.get("evidence") or {},
            }
        # Autonomy contract history: every --autonomy computation (appended by
        # deep-brain-kernel.py to autonomy-history.jsonl with a granted/
        # revoked/steady transition tag), so the 🩺 tab can render the contract
        # over time — when and why auto_mode was granted or revoked — not just
        # the latest snapshot. Last 30 entries, oldest first.
        hist_path = os.path.join(WORKSPACE, "memory", "self-mod", "autonomy-history.jsonl")
        hist = deque(maxlen=30)
        try:
            for line in _tail_lines(hist_path):
                if True:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(e, dict):
                        continue
                    hist.append({
                        "ts": e.get("ts"),
                        "mode": e.get("mode"),
                        # Strict truthiness: a hand-written string like
                        # "auto": "false" must not render as granted.
                        "auto": e.get("auto") is True,
                        "transition": e.get("transition", "steady"),
                        "evidence": e.get("evidence") or {},
                    })
        except OSError:
            pass
        payload["autonomyHistory"] = list(hist)
        # Autonomy gate provenance: every autonomy.* audit event appended to
        # memory/provenance/events.jsonl by log-provenance.sh event — kernel
        # autonomy.mode.decided computations plus each deferred /
        # deploy_blocked / deploy_allowed pipeline gate outcome. Last 30
        # entries, oldest first — feeds the 🛠 Self-Mod tab's gate timeline
        # (same ledger the fragment bakes at build time).
        prov_path = os.path.join(WORKSPACE, "memory", "provenance", "events.jsonl")
        prov = deque(maxlen=30)
        try:
            for line in _tail_lines(prov_path):
                if True:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(e, dict):
                        continue
                    ev = e.get("event")
                    if not isinstance(ev, str) or not ev.startswith("autonomy."):
                        continue
                    prov.append({
                        "ts": e.get("ts"),
                        "event": ev,
                        "actor": e.get("actor", "unknown"),
                        "detail": e.get("detail") if isinstance(e.get("detail"), dict) else {},
                    })
        except OSError:
            pass
        payload["provenanceEvents"] = list(prov)
        # Deferral alert: the weekly self_mod_proposal_cycle defers under
        # steward_mode + full_review (proposal-cycle-tick.sh writes this
        # marker) — so the status bar can tell a steward who expected the
        # cycle to run that it waited instead. Read-only marker; a missing
        # file just means no pending deferral.
        defer = self._load_json(os.path.join(WORKSPACE, "memory", "self-mod", "last-deferral.json"))
        if isinstance(defer, dict) and defer.get("deferred") is True:
            payload["lastDeferral"] = {
                "deferred": True,
                "at": defer.get("at"),
                "autonomy_mode": defer.get("autonomy_mode"),
                "review_mode": defer.get("review_mode"),
                "reason": defer.get("reason"),
            }
        else:
            payload["lastDeferral"] = None
        # M5: per-job success-rate trend from the daemon's per-run outcome
        # ledger (memory/daemon-job-history.jsonl, appended by the kernel on
        # every real job run). Mirrors the verification tab's sparkline.
        hist_path = os.path.join(WORKSPACE, "memory", "daemon-job-history.jsonl")
        by_job = {}
        try:
            for line in _tail_lines(hist_path):
                if True:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    job = e.get("job")
                    if not job:
                        continue
                    by_job.setdefault(job, deque(maxlen=10)).append(1 if e.get("success") else 0)
        except OSError:
            pass
        history = {}
        for job, points in by_job.items():
            recent = list(points)  # sparkline window: last 10 real runs (deque-capped)
            ok = sum(recent)
            history[job] = {
                "runs": len(recent),  # runs in the 10-run window, not lifetime
                "success_rate": round(ok / len(recent), 3) if recent else 0.0,
                "recent": recent,
            }
        payload["jobs"]["history"] = history
        hb = self._load_json(os.path.join(WORKSPACE, "memory", "heartbeat-state.json"))
        if isinstance(hb, dict):
            payload["heartbeat"] = {
                "lastBeat": hb.get("lastBeat"),
                "beatCount": hb.get("beatCount"),
                "lastChosenAction": hb.get("lastChosenAction"),
                "lastChosenAt": hb.get("lastChosenAt"),
            }
        st = self._load_json(os.path.join(WORKSPACE, "memory", "deep-brain-kernel-state.json"))
        if isinstance(st, dict):
            stats = st.get("jobStats", {}) or {}
            last_fired = st.get("jobLastFired", {}) or {}
            payload["jobs"]["stats"] = stats
            payload["jobs"]["lastFired"] = last_fired
            best = None  # (name, last_success_utc) with the newest timestamp
            for name, s in stats.items():
                ts = (s or {}).get("last_success_utc")
                if ts and (best is None or ts > best[1]):
                    best = (name, ts)
            if best:
                payload["summary"]["lastJobRun"] = {"name": best[0], "at": best[1]}
            payload["summary"]["unhealthyJobs"] = [
                n for n, s in stats.items()
                if (s or {}).get("consecutive_failures", 0) >= 3
            ]
        return payload

    def _regenerate(self):
        """Run every skill's sync-state.sh (or generate-dashboard.sh) with
        WORKSPACE set, then one canonical dashboard-builder.sh assembly.

        Caller (do_POST) already holds _REGEN_LOCK for single-flight
        (429 for concurrent requests); re-acquiring the non-reentrant
        lock here would always fail and silently no-op every rebuild."""
        return self._regenerate_locked()

    def _regenerate_locked(self):
        results = {"ran": [], "failed": []}
        env = dict(os.environ)
        env["WORKSPACE"] = WORKSPACE
        # Defer per-organ builder assemblies; one final assembly below
        # (kills ~23 assemblies per refresh, C13).
        env["BRAIN_DASHBOARD_DEFER_BUILD"] = "1"
        skill_dirs = sorted(glob.glob(os.path.join(SUITE_ROOT, "skills", "*")))
        scripts = []
        for sd in skill_dirs:
            if not os.path.isdir(sd):
                continue
            sync = os.path.join(sd, "scripts", "sync-state.sh")
            gen = os.path.join(sd, "scripts", "generate-dashboard.sh")
            # Scripts are invoked via `bash`, so presence (not exec bit)
            # determines runnability — matches how the daemon's tick scripts
            # invoke them.
            if os.path.isfile(sync):
                scripts.append((os.path.basename(sd), sync))
            elif os.path.isfile(gen):
                scripts.append((os.path.basename(sd), gen))
        for name, script in scripts:
            try:
                p = subprocess.run(
                    [BASH, _bash_path(script)], env=env, timeout=30,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, check=False,
                )
                if p.returncode == 0:
                    results["ran"].append(name)
                else:
                    results["failed"].append("%s (rc=%d)" % (name, p.returncode))
                    _regen_log(
                        "regenerate FAILED %s rc=%d stderr_tail=%r"
                        % (name, p.returncode, (p.stderr or "")[-300:])
                    )
            except subprocess.TimeoutExpired as e:
                results["failed"].append(name + " (timeout)")
                tail = e.stderr.decode(errors="replace")[-300:] if isinstance(e.stderr, bytes) else (e.stderr or "")[-300:]
                _regen_log("regenerate FAILED %s timeout after 30s stderr_tail=%r" % (name, tail))
            except OSError as e:
                results["failed"].append(name)
                _regen_log("regenerate FAILED %s oserror=%r" % (name, e))
        # Final canonical assembly (any single fragment writer's builder call
        # would also assemble, but an explicit call guarantees the full page
        # reflects every fragment that just changed).
        builder = os.path.join(SUITE_ROOT, "skills", "cerebellum-memory", "scripts", "dashboard-builder.sh")
        if os.path.isfile(builder):
            try:
                p = subprocess.run([BASH, _bash_path(builder), "--force"], env=env, timeout=60,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, check=False)
                if p.returncode != 0:
                    results["failed"].append("dashboard-builder (rc=%d)" % p.returncode)
                    _regen_log(
                        "regenerate FAILED dashboard-builder rc=%d stderr_tail=%r"
                        % (p.returncode, (p.stderr or "")[-300:])
                    )
            except (subprocess.TimeoutExpired, OSError) as e:
                results["failed"].append("dashboard-builder")
                _regen_log("regenerate FAILED dashboard-builder %r" % (e,))
        _regen_log(
            "regenerate done: ran=%d failed=%d%s"
            % (
                len(results["ran"]),
                len(results["failed"]),
                (" failed_names=" + ",".join(results["failed"])) if results["failed"] else "",
            )
        )
        results["mtime_ns"] = self._dashboard_mtime_ns()
        return results

    # ── serving ─────────────────────────────────────────────────────────
    def _serve_dashboard(self, set_cookie=False, inject_read_token=False):
        if not os.path.isfile(DASHBOARD):
            self.send_error(
                404,
                "brain-dashboard.html not found — run a skill's "
                "generate-dashboard.sh (or scripts/serve-dashboard.sh start, "
                "which builds it via the shared dashboard-builder.sh)",
            )
            return
        with open(DASHBOARD, "rb") as f:
            html = f.read()
        # Inject the auto-refresh poller before </body>. The read token
        # is injected ONLY when this page load authenticated with a
        # credential or the auth cookie (inject_read_token) — never
        # into an unauthenticated page (C6). No read token configured
        # means nothing to inject.
        script = REFRESH_SCRIPT
        if inject_read_token:
            script += READ_TOKEN_SCRIPT
        script_b = script.encode()
        if b"__dashboard_mtime" not in html:
            if b"</body>" in html:
                html = html.replace(b"</body>", script_b + b"</body>", 1)
            else:
                html = html + script_b
        elif inject_read_token and b"window.__DASH_TOKEN" not in html:
            token_b = READ_TOKEN_SCRIPT.encode()
            if b"</body>" in html:
                html = html.replace(b"</body>", token_b + b"</body>", 1)
            else:
                html = html + token_b
        self.send_response(200)
        self._security_headers()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        if set_cookie and AUTH_COOKIE:
            self.send_header("Set-Cookie", AUTH_COOKIE)
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def _require_read(self):
        """(ok, via_credential); sends 403 (no cookie) when not ok."""
        ok, via = self._read_auth()
        if not ok:
            self.send_response(403)
            self._security_headers()
            self.send_header("WWW-Authenticate", 'Basic realm="brain-dashboard"')
            body = b'{"error": "forbidden - read token required"}'
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        return (ok, via)

    def do_GET(self):
        if not self._host_ok():
            self.send_error(403, "host not allowed")
            return
        path = self.path.split("?")[0].rstrip("/") or "/"
        # Read authorization (C6 split): with DASHBOARD_READ_TOKEN set,
        # page/APIs/static all require it; without, the loopback+Host
        # boundary is the read boundary and no token theatre is played.
        ok, via = self._require_read()
        if not ok:
            return
        if path == "/__dashboard_mtime":
            self._send_json({"mtime": self._dashboard_mtime_ns(), "file": "brain-dashboard.html"}, set_cookie=via)
            return
        if path == "/__fragments":
            self._send_json(self._fragments_payload(), set_cookie=via)
            return
        # /__heart: read-only alias shim for /__subconscious.
        if path in ("/__subconscious", "/__heart"):
            self._send_json(self._subconscious_payload(), set_cookie=via)
            return
        if path == "/__daemon":
            self._send_json(self._daemon_payload(), set_cookie=via)
            return
        if path in ("/", "/brain-dashboard.html", "/index.html"):
            self._serve_dashboard(
                set_cookie=via,
                inject_read_token=bool(READ_TOKEN))
            return
        # Static fallback: safe browser assets only (see SAFE_EXTENSIONS),
        # contained under WORKSPACE after symlink resolution, files only
        # (no directory listings) (F7).
        ext = os.path.splitext(path)[1].lower()
        if ext not in SAFE_EXTENSIONS:
            self.send_error(404, "not a served GUI asset (extension blocked)")
            return
        from urllib.parse import unquote
        target = os.path.realpath(os.path.join(WORKSPACE, unquote(path).lstrip("/")))
        root = os.path.realpath(WORKSPACE)
        if os.path.commonpath([target, root]) != root or not os.path.isfile(target):
            self.send_error(404, "not found")
            return
        super().do_GET()

    def do_HEAD(self):
        # Never fall through to SimpleHTTPRequestHandler.do_HEAD: it would
        # bypass the extension/containment gates above (F7).
        if not self._host_ok():
            self.send_error(403, "host not allowed")
            return
        ok, _via = self._require_read()
        if not ok:
            return
        path = self.path.split("?")[0].rstrip("/") or "/"
        if path in ("/", "/brain-dashboard.html", "/index.html"):
            target = DASHBOARD
        elif os.path.splitext(path)[1].lower() in SAFE_EXTENSIONS:
            from urllib.parse import unquote
            target = os.path.realpath(os.path.join(WORKSPACE, unquote(path).lstrip("/")))
            root = os.path.realpath(WORKSPACE)
            if os.path.commonpath([target, root]) != root:
                self.send_error(404, "not found")
                return
        else:
            self.send_error(404, "not a served GUI asset (extension blocked)")
            return
        if not os.path.isfile(target):
            self.send_error(404, "not found")
            return
        self.send_response(200)
        self._security_headers()
        self.send_header("Content-Length", str(os.path.getsize(target)))
        self.end_headers()

    def do_POST(self):
        if not self._host_ok() or not self._origin_ok():
            self.send_error(403, "host/origin not allowed")
            return
        path = self.path.split("?")[0].rstrip("/") or "/"
        if path == "/__regenerate":
            # Mutation: header-only regen credential + CSRF header;
            # cookies and the read token never authorize this (C6).
            if not self._regen_auth_ok():
                self._send_json(
                    {"error": "forbidden — regenerate token header required"},
                    status=403)
                return
            if not _REGEN_LOCK.acquire(blocking=False):
                self._send_json(
                    {"error": "regenerate already in progress"}, status=429)
                return
            try:
                self._send_json(self._regenerate())
            finally:
                _REGEN_LOCK.release()
            return
        self.send_error(405, "method not allowed")


def main():
    pid_file = None
    args = sys.argv[1:]
    if args and args[0] == "--pid-file" and len(args) > 1:
        pid_file = args[1]

    os.makedirs(WORKSPACE, exist_ok=True)
    threading.Thread(target=_watchdog_thread, daemon=True).start()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    if pid_file:
        with open(pid_file, "w") as f:
            f.write(str(os.getpid()))
    print(
        "Brain Dashboard live at http://%s:%d/brain-dashboard.html "
        "(auto-refresh every %ds)" % (HOST, PORT, REFRESH_SECONDS),
        flush=True,
    )
    # SIGTERM (systemd stop) must run the pidfile cleanup below, not leave
    # a stale pidfile for the next start to trip over (F7).
    import signal
    def _term(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _term)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        # Only remove the pidfile if it still names THIS process — a
        # successor server may have replaced it (F7).
        if pid_file:
            try:
                with open(pid_file) as f:
                    if f.read().strip() == str(os.getpid()):
                        os.remove(pid_file)
            except OSError:
                pass


if __name__ == "__main__":
    main()
