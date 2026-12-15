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
  * `POST /__regenerate` — **token-gated** (X-Dashboard-Token must match the
    token injected into the served page). Runs every skill's sync-state.sh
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

Run directly for debugging, via `scripts/serve-dashboard.sh` (recommended —
start/stop/status/restart/foreground), or under the optional
`aibrain-dashboard.service` (systemd --user).
"""

import glob
import json
import os
import secrets
import shutil
import subprocess
import sys
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

WORKSPACE = os.path.expanduser(os.environ.get("BRAIN_WORKSPACE") or os.environ.get("WORKSPACE") or "~/workspace/harness")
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

# Regenerate is a mutation, so it requires a per-server-session token that is
# injected into the served page. A cross-origin form POST cannot set the
# X-Dashboard-Token header, which gates the endpoint to the dashboard itself.
#
# Defense-in-depth: the token is ALSO set as an HttpOnly + SameSite=Strict
# cookie on every response. HttpOnly keeps it out of document.cookie (an XSS
# that can read cookies cannot steal it); SameSite=Strict prevents a
# cross-site request from carrying it (CSRF). The endpoint accepts the token
# from the header (the dashboard's own JS, which reads window.__DASH_TOKEN)
# OR the cookie (any same-origin client, incl. a plain fetch that lets the
# browser attach the cookie).
TOKEN = secrets.token_hex(16)
AUTH_COOKIE_NAME = "aibrain_dash_token"
AUTH_COOKIE = f"{AUTH_COOKIE_NAME}={TOKEN}; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400"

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
<script>window.__DASH_TOKEN = %(token_json)s;</script>
""" % {"poll_ms": REFRESH_SECONDS * 1000, "token_json": json.dumps(TOKEN)}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # directory=WORKSPACE makes the stdlib static-file path serve only
        # files under the workspace and blocks `..` traversal by default.
        super().__init__(*args, directory=WORKSPACE, **kwargs)

    def log_message(self, fmt, *args):
        sys.stderr.write("[dashboard-server] %s\n" % (fmt % args))

    # ── helpers ─────────────────────────────────────────────────────────
    def _auth_ok(self):
        """Token present in the X-Dashboard-Token header OR the auth cookie.
        Both carry the same per-session secret; either channel authorizes.

        OR is correct here (not AND, not cookie-only): each channel is
        independently CSRF-resistant. A cross-origin request cannot set the
        custom X-Dashboard-Token header (custom headers trigger CORS
        preflight, which this loopback server never answers), and the cookie
        is SameSite=Strict + HttpOnly (a cross-site request won't carry it,
        and document.cookie can't read it). Requiring both would add nothing
        and would break non-browser clients (curl) that only have one.
        Comparisons are timing-safe."""
        header = self.headers.get("X-Dashboard-Token")
        # compare_digest on str raises for non-ASCII; compare bytes (F7).
        if header is not None and secrets.compare_digest(
                header.encode("utf-8", "replace"), TOKEN.encode()):
            return True
        cookie = self.headers.get("Cookie", "")
        for part in cookie.split(";"):
            part = part.strip()
            if part.startswith(AUTH_COOKIE_NAME + "="):
                if secrets.compare_digest(
                        part[len(AUTH_COOKIE_NAME) + 1:].encode("utf-8", "replace"),
                        TOKEN.encode()):
                    return True
        return False
    def _host_ok(self):
        host = (self.headers.get("Host") or "").strip().lower()
        if host.startswith("["):  # [::1]:8123
            host = host[1:].split("]", 1)[0]
        elif host.count(":") == 1:
            host = host.rsplit(":", 1)[0]
        return host in ALLOWED_HOSTS

    def _origin_ok(self):
        # Browsers send Origin on POST; if present its host must be allowed
        # too. Absent Origin (curl/local tooling) falls back to Host+token.
        origin = self.headers.get("Origin")
        if not origin:
            return True
        from urllib.parse import urlparse
        return (urlparse(origin).hostname or "").lower() in ALLOWED_HOSTS

    def _security_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        # Inline script/style are the dashboard's own build shape; the
        # load-bearing restrictions are no framing, no plugins, no
        # off-origin loads (defense-in-depth behind the XSS escaping).
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self' 'unsafe-inline' data:; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'")

    def _dashboard_mtime_ns(self):
        try:
            return os.stat(DASHBOARD).st_mtime_ns
        except OSError:
            return 0

    def _send_json(self, obj, status=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self._security_headers()
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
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
        hist = []
        try:
            with open(hist_path, encoding="utf-8") as hf:
                for line in hf:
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
        payload["autonomyHistory"] = hist[-30:]
        # Autonomy gate provenance: every autonomy.* audit event appended to
        # memory/provenance/events.jsonl by log-provenance.sh event — kernel
        # autonomy.mode.decided computations plus each deferred /
        # deploy_blocked / deploy_allowed pipeline gate outcome. Last 30
        # entries, oldest first — feeds the 🛠 Self-Mod tab's gate timeline
        # (same ledger the fragment bakes at build time).
        prov_path = os.path.join(WORKSPACE, "memory", "provenance", "events.jsonl")
        prov = []
        try:
            with open(prov_path, encoding="utf-8") as pf:
                for line in pf:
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
        payload["provenanceEvents"] = prov[-30:]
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
            with open(hist_path, encoding="utf-8") as hf:
                for line in hf:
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
                    by_job.setdefault(job, []).append(1 if e.get("success") else 0)
        except OSError:
            pass
        history = {}
        for job, points in by_job.items():
            recent = points[-10:]  # sparkline window: last 10 real runs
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
        WORKSPACE set, then one canonical dashboard-builder.sh assembly."""
        results = {"ran": [], "failed": []}
        env = dict(os.environ)
        env["WORKSPACE"] = WORKSPACE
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
                p = subprocess.run([BASH, _bash_path(builder)], env=env, timeout=60,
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
    def _serve_dashboard(self):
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
        # Inject the auto-refresh script + token before </body>, once per
        # served page. Fall back to appending at EOF if no </body> at all.
        # Guard on the token, not the poll path: a page mentioning
        # __dashboard_mtime without the injected token would otherwise
        # serve with no token and every API/regenerate call would 403.
        if b"window.__DASH_TOKEN = " not in html or b"__dashboard_mtime" not in html:
            script = REFRESH_SCRIPT.encode()
            if b"</body>" in html:
                html = html.replace(b"</body>", script + b"</body>", 1)
            else:
                html = html + script
        self.send_response(200)
        self._security_headers()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Set-Cookie", AUTH_COOKIE)
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def do_GET(self):
        if not self._host_ok():
            self.send_error(403, "host not allowed")
            return
        path = self.path.split("?")[0].rstrip("/") or "/"
        # API payloads require the session token (cookie set by the page
        # load, or header): fetching them cold no longer leaks daemon
        # state to any local/LAN caller (F7). The page itself stays
        # fetchable from an allowed Host — that is the login-equivalent
        # boundary for this loopback/tunnel tool; do not bind 0.0.0.0
        # on an untrusted network.
        if path in ("/__dashboard_mtime", "/__fragments", "/__daemon") \
                and not self._auth_ok():
            self._send_json({"error": "forbidden — token required"}, status=403)
            return
        if path == "/__dashboard_mtime":
            self._send_json({"mtime": self._dashboard_mtime_ns(), "file": "brain-dashboard.html"})
            return
        if path == "/__fragments":
            self._send_json(self._fragments_payload())
            return
        if path == "/__daemon":
            self._send_json(self._daemon_payload())
            return
        if path in ("/", "/brain-dashboard.html", "/index.html"):
            self._serve_dashboard()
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
            if not self._auth_ok():
                self._send_json({"error": "forbidden — token required"}, status=403)
                return
            self._send_json(self._regenerate())
            return
        self.send_error(405, "method not allowed")


def main():
    pid_file = None
    args = sys.argv[1:]
    if args and args[0] == "--pid-file" and len(args) > 1:
        pid_file = args[1]

    os.makedirs(WORKSPACE, exist_ok=True)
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
