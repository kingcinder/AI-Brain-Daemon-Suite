#!/bin/bash
# dashboard-builder.sh — Shared AI Brain Series dashboard assembler
#
# This script is IDENTICAL across every brain-* skill. It is the single
# source of truth for brain-dashboard.html: shared CSS, shared tab/JS
# scaffolding, and a static registry of known tabs. No skill-specific
# logic lives here — it only reads fragment files that each skill writes
# about itself.
#
# Each skill's own generate-dashboard.sh:
#   1. Reads ONLY its own state file (never a sibling's)
#   2. Writes a self-contained fragment to:
#      $WORKSPACE/memory/dashboard-fragments/<id>.json
#      { "id", "order", "label", "icon", "html", "script", "data" }
#   3. Calls this script (optionally: dashboard-builder.sh --focus <id>)
#
# This script then:
#   - Renders an "install me" placeholder tab for any known skill with
#     no fragment file yet (not installed)
#   - Renders the real tab for any skill (known or unknown) that DOES
#     have a fragment file — so a brand new skill just needs to write
#     a fragment in the right shape, no changes needed here
#   - Assembles ONE shared CSS/JS shell, so no skill duplicates or drifts
#     from the others' look-and-feel
#   - Picks the initial active tab using: localStorage (what the human
#     actually last clicked) > --focus hint (which skill just ran)
#     > lowest `order` (deterministic default) — so there's no more
#     "whoever's cron fired last wins the whole page"
#
# Usage:
#   dashboard-builder.sh [--focus <tab-id>] [--output <path>]

set -euo pipefail

WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
FRAGMENTS_DIR="$WORKSPACE/memory/dashboard-fragments"
OUTPUT_FILE="$WORKSPACE/brain-dashboard.html"
FOCUS_ID=""

FORCE_BUILD=0
while [[ $# -gt 0 ]]; do
  case $1 in
    --focus) FOCUS_ID="$2"; shift 2 ;;
    --output) OUTPUT_FILE="$2"; shift 2 ;;
    --force) FORCE_BUILD=1; shift ;;
    *) shift ;;
  esac
done
# Single-flight amplification guard (C13): batch regenerators set
# BRAIN_DASHBOARD_DEFER_BUILD=1 so each organ fragment write does not
# trigger a full assembly; the batch owner runs one --force assembly.
if [ "${BRAIN_DASHBOARD_DEFER_BUILD:-0}" = "1" ] && [ "$FORCE_BUILD" != "1" ]; then
  exit 0
fi

mkdir -p "$FRAGMENTS_DIR"

# C6: fragment/identity fields are state-derived, never trusted markup.
# html_escape for every builder-interpolated text/attribute value;
# valid_frag_id gates ids before they reach HTML attributes, JS object
# keys, or filesystem paths (../ traversal via a crafted fragment id).
html_escape() {
    printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' -e 's/"/\&quot;/g' -e "s/'/\&#39;/g"
}
valid_frag_id() {
    [[ "$1" =~ ^[A-Za-z][A-Za-z0-9_-]{0,63}$ ]]
}
# Script-safe JSON: jq -c does not escape <, >, & — a state string holding
# </script> would break out of the inline <script>. \uXXXX forms are
# inert inside JSON strings and never appear in JSON structure.
script_safe_json() {
    sed -e 's/</\\u003c/g' -e 's/>/\\u003e/g' -e 's/&/\\u0026/g'
}
valid_frag_id "$FOCUS_ID" || FOCUS_ID=""

# Prevent this builder from racing the monolithic generate-dashboard.sh
# copies (hippocampus/amygdala/vta/basal-ganglia/acc-error/anterior-
# cingulate/insula), which write the same $OUTPUT_FILE directly. Both
# writers must hold this lock for their entire write.
exec 200>"$OUTPUT_FILE.lock"
if ! flock -w 10 200; then
  echo "dashboard-builder: another assembly in flight - skipping" >&2
  exit 0
fi

# Atomic publish (fix-all F-08 follow-through, 2026-11-28): assemble into a
# temp sibling and rename into place at the end. Readers (the dashboard
# server, the telemetry delivery) used to catch this file mid-assembly and
# serve/ship a truncated page — observed over the tunnel (audit F-08) and
# locally during a regenerate storm. The lock above stays on the real path;
# every write below targets $OUTPUT_FILE, which names the temp file until
# the publish step at the end of this script.
OUTPUT_FILE_REAL="$OUTPUT_FILE"
OUTPUT_FILE="$OUTPUT_FILE.tmp.$$"
trap 'rm -f "$OUTPUT_FILE"' EXIT

# ── Static registry of known AI Brain Series tabs ────────────────────────────
# order|id|label|icon|install_slug
# 23-organ roster (2026-12-19): original 19 + womb-memory, memory-well,
# mnemonic-membrane, subconscious. Every organ has a generate-dashboard.sh
# fragment writer.
REGISTRY="
3|subconscious|The Subconscious|🫀|subconscious
5|immuneSystem|Immune System|🛡️|immune-system-memory
10|hippocampus|Memory|🧠|hippocampus-memory
12|executive|Governance|🎛️|executive-function
15|prefrontal|Executive|🧭|prefrontal-cortex-memory
20|amygdala|Emotions|🎭|amygdala-memory
30|vta|Drive|⭐|vta-memory
40|basal|Habits|🎯|basal-ganglia-memory
50|acc_error|Errors|🔴|acc-error-memory
55|self_mod|Self-Mod|🛠️|self-mod-runner
60|acc_conflict|Conflicts|⚡|anterior-cingulate-memory
70|insula|Sense|🌡️|insula-memory
72|hypothalamus|Homeostasis|🌡️|hypothalamus-memory
75|heartbeat|Pulse|💓|heartbeat-memory
80|thalamus|Thalamus|🚦|thalamus-memory
85|social|Social|🫂|social-memory
88|claustrum|Binding|🧩|claustrum-memory
90|glymphatic|Clearance|🌊|glymphatic-memory
95|cerebellum|Precision|🎚️|cerebellum-memory
96|verification|Verification|🩺|verification-memory
97|memory_well|Memory Well|🕳️|memory-well
98|mnemonic|Membrane|🪞|mnemonic-membrane
99|womb|Womb|🤰|womb-memory
"

# ── Identify agent name / avatar (cosmetic header, not skill-specific) ───────
AGENT_NAME="Haxx"; AVATAR_PATH=""
IDENTITY_FILE="$WORKSPACE/IDENTITY.md"; [ -f "$IDENTITY_FILE" ] || IDENTITY_FILE="$HOME/IDENTITY.md"
if [ -f "$IDENTITY_FILE" ]; then
    AGENT_NAME=$(grep -E "^\*\*Name:\*\*|^- \*\*Name:\*\*" "$IDENTITY_FILE" | head -1 | sed 's/.*Name:\*\* *//' | sed 's/`//g' | tr -d '\r')
    AVATAR_RAW=$(grep -E "^\*\*Avatar:\*\*|^- \*\*Avatar:\*\*" "$IDENTITY_FILE" | head -1 | sed 's/.*Avatar:\*\* *//' | sed 's/`//g' | tr -d '\r' || true)
    if [ -n "$AVATAR_RAW" ]; then
        [[ "$AVATAR_RAW" == /* ]] || [[ "$AVATAR_RAW" == ~/* ]] && AVATAR_PATH="${AVATAR_RAW/#\~/$HOME}" || AVATAR_PATH="$WORKSPACE/$AVATAR_RAW"
    fi
fi
[ -z "$AGENT_NAME" ] && AGENT_NAME="Haxx"
if [ -z "$AVATAR_PATH" ] || [ ! -f "$AVATAR_PATH" ]; then
    for c in "$WORKSPACE/avatar.png" "$WORKSPACE/avatar.jpg"; do [ -f "$c" ] && AVATAR_PATH="$c" && break; done
fi
AVATAR_BASE64=""
if [ -n "$AVATAR_PATH" ] && [ -f "$AVATAR_PATH" ] && [ "$(stat -c %s "$AVATAR_PATH" 2>/dev/null || echo 999999999)" -le 2097152 ]; then
    MIME_TYPE="image/png"
    [[ "$AVATAR_PATH" == *.jpg || "$AVATAR_PATH" == *.jpeg ]] && MIME_TYPE="image/jpeg"
    AVATAR_BASE64="data:$MIME_TYPE;base64,$(base64 < "$AVATAR_PATH" | tr -d '\n')"
fi

# ── Build the ordered tab list: registry entries + any extra fragments ──────
# (Extra fragments let a brand-new/third-party skill show up with zero
#  changes to this script — it just needs to write a well-formed fragment.)
declare -a TAB_IDS=()
declare -a TAB_ORDERS=()
declare -a TAB_LABELS=()
declare -a TAB_ICONS=()
declare -a TAB_SLUGS=()

while IFS='|' read -r order id label icon slug; do
    [ -z "$id" ] && continue
    TAB_IDS+=("$id"); TAB_ORDERS+=("$order"); TAB_LABELS+=("$label"); TAB_ICONS+=("$icon"); TAB_SLUGS+=("$slug")
done <<< "$REGISTRY"

if [ -d "$FRAGMENTS_DIR" ]; then
    for f in "$FRAGMENTS_DIR"/*.json; do
        [ -e "$f" ] || continue
        [ "$(stat -c %s "$f" 2>/dev/null || echo 999999999)" -le 2097152 ] || continue
        fid=$(jq -r '.id // empty' "$f" 2>/dev/null) || continue
        valid_frag_id "$fid" || continue
        KNOWN=false
        for existing in "${TAB_IDS[@]}"; do [ "$existing" = "$fid" ] && KNOWN=true && break; done
        if [ "$KNOWN" = false ]; then
            forder=$(jq -r 'if (.order|type)=="number" then .order else 999 end' "$f" 2>/dev/null)
            flabel=$(jq -r '.label // .id' "$f" 2>/dev/null)
            ficon=$(jq -r '.icon // "🔹"' "$f" 2>/dev/null)
            TAB_IDS+=("$fid"); TAB_ORDERS+=("$forder"); TAB_LABELS+=("$flabel"); TAB_ICONS+=("$ficon"); TAB_SLUGS+=("$fid")
        fi
    done
fi

# Sort indices by TAB_ORDERS (stable, simple — tab counts are small)
SORTED_IDX=$(for i in "${!TAB_IDS[@]}"; do echo "${TAB_ORDERS[$i]} $i"; done | sort -n -k1,1 | awk '{print $2}')

# ── Shared CSS shell (canonical — every skill's tab uses these classes) ─────
cat > "$OUTPUT_FILE" << 'HTMLHEAD'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <!-- Auto-reload every 300s (fix-all F-06, 2026-11-28): the Desktop file:// copy has no server poller, so without this it fossilizes between deliveries; 300s matches the 5-min delivery cadence. The served copy keeps its mtime poller as well; tab state survives via localStorage. -->
    <meta http-equiv="refresh" content="300">
    <title>Brain Dashboard</title>
    <style>
        :root {
            --bg-dark: #09090b;
            --bg-card: rgba(24, 24, 27, 0.8);
            --bg-elevated: rgba(39, 39, 42, 0.6);
            --border: rgba(63, 63, 70, 0.5);
            --text: #fafafa;
            --text-secondary: #a1a1aa;
            --text-muted: #71717a;
            --accent: #a855f7;
            --accent-glow: rgba(168, 85, 247, 0.3);
            --cyan: #06b6d4;
            --pink: #ec4899;
            --amber: #f59e0b;
            --emerald: #10b981;
            --sense: #14b8a6;
            --sense-glow: rgba(20, 184, 166, 0.3);
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-dark);
            background-image:
                radial-gradient(ellipse at top, rgba(168, 85, 247, 0.08) 0%, transparent 50%),
                radial-gradient(ellipse at bottom right, rgba(6, 182, 212, 0.06) 0%, transparent 50%);
            color: var(--text);
            min-height: 100vh;
            padding: 24px 16px;
            line-height: 1.5;
        }
        .container { max-width: 480px; margin: 0 auto; }
        .header { display: flex; align-items: center; gap: 16px; margin-bottom: 24px; padding: 16px; background: var(--bg-card); border-radius: 16px; border: 1px solid var(--border); backdrop-filter: blur(12px); }
        .avatar-wrap { position: relative; }
        .avatar { width: 64px; height: 64px; border-radius: 50%; object-fit: cover; border: 2px solid var(--accent); box-shadow: 0 0 24px var(--accent-glow); }
        .avatar-placeholder { width: 64px; height: 64px; border-radius: 50%; background: linear-gradient(135deg, var(--accent) 0%, var(--cyan) 100%); display: flex; align-items: center; justify-content: center; font-size: 28px; box-shadow: 0 0 24px var(--accent-glow); }
        .status-dot { position: absolute; bottom: 2px; right: 2px; width: 14px; height: 14px; border-radius: 50%; border: 3px solid var(--bg-dark); }
        .header-info h1 { font-size: 1.25rem; font-weight: 600; }
        .header-info .subtitle { color: var(--text-muted); font-size: 0.8rem; margin-top: 2px; }
        .tabs { display: flex; gap: 6px; margin-bottom: 20px; flex-wrap: wrap; }
        .tab { flex: 1; min-width: 56px; padding: 10px 6px; border: none; background: var(--bg-card); border: 1px solid var(--border); color: var(--text-muted); font-size: 0.68rem; font-weight: 500; cursor: pointer; border-radius: 12px; transition: all 0.2s; backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: center; gap: 4px; }
        .tab:hover { background: var(--bg-elevated); border-color: rgba(168, 85, 247, 0.3); }
        .tab.active { background: linear-gradient(135deg, rgba(168, 85, 247, 0.2) 0%, rgba(6, 182, 212, 0.1) 100%); border-color: var(--accent); color: var(--text); box-shadow: 0 0 20px var(--accent-glow); }
        .tab-icon { font-size: 0.95rem; }
        .tab-content { display: none; animation: fadeIn 0.3s ease; }
        .tab-content.active { display: block; }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
        .card { background: var(--bg-card); border-radius: 16px; padding: 16px; margin-bottom: 12px; border: 1px solid var(--border); backdrop-filter: blur(12px); }
        .card-title { font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); margin-bottom: 12px; }
        .stats { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
        .stats-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; }
        .stats-4 { display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 8px; }
        .stat { background: var(--bg-elevated); border-radius: 12px; padding: 14px 10px; text-align: center; border: 1px solid var(--border); }
        .stat-val { font-size: 1.8rem; font-weight: 700; background: linear-gradient(135deg, var(--accent) 0%, var(--emerald) 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .stat-val-sm { font-size: 1.4rem; font-weight: 700; background: linear-gradient(135deg, var(--accent) 0%, var(--cyan) 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .stat-label { font-size: 0.65rem; color: var(--text-muted); margin-top: 3px; }
        .dim { display: flex; align-items: center; padding: 10px 0; border-bottom: 1px solid var(--border); }
        .dim:last-child { border: none; }
        .dim-icon { width: 28px; font-size: 1rem; }
        .dim-name { flex: 1; font-size: 0.82rem; font-weight: 500; }
        .dim-sub { font-size: 0.72rem; color: var(--text-muted); display: block; margin-top: 2px; }
        .dim-bar { width: 90px; height: 6px; background: var(--bg-elevated); border-radius: 3px; margin: 0 10px; overflow: hidden; flex-shrink: 0; }
        .dim-fill { height: 100%; border-radius: 3px; transition: width 0.5s ease; }
        .dim-val { width: 38px; text-align: right; font-size: 0.78rem; color: var(--text-secondary); font-variant-numeric: tabular-nums; }
        .list-item { display: flex; align-items: flex-start; gap: 10px; padding: 10px 0; border-bottom: 1px solid var(--border); }
        .list-item:last-child { border: none; }
        .badge { background: var(--bg-elevated); padding: 3px 8px; border-radius: 8px; font-size: 0.68rem; font-weight: 600; text-transform: capitalize; white-space: nowrap; border: 1px solid var(--border); flex-shrink: 0; }
        .badge-chunked, .badge-low { border-color: #10b981; color: #10b981; }
        .badge-active, .badge-moderate  { border-color: #f59e0b; color: #f59e0b; }
        .badge-forming, .badge-elevated { border-color: #f97316; color: #f97316; }
        .badge-critical { border-color: #dc2626; color: #f87171; }
        .list-text { flex: 1; font-size: 0.78rem; color: var(--text-secondary); line-height: 1.5; }
        .list-sub { font-size: 0.7rem; color: var(--text-muted); margin-top: 2px; }
        .steps { font-size: 0.7rem; color: var(--text-muted); margin-top: 3px; line-height: 1.5; }
        .step-arrow { color: var(--accent); margin: 0 2px; }
        .tags { display: flex; flex-wrap: wrap; gap: 8px; }
        .tag { background: var(--bg-elevated); padding: 6px 12px; border-radius: 20px; font-size: 0.75rem; color: var(--text-secondary); border: 1px solid var(--border); }
        .sup-tag { background: rgba(239,68,68,0.08); border-color: rgba(239,68,68,0.3); color: #f87171; font-size: 0.75rem; padding: 6px 12px; border-radius: 20px; border: 1px solid; }
        .flag-item { background: var(--bg-elevated); border-left: 3px solid var(--amber); border-radius: 0 10px 10px 0; padding: 10px 12px; margin-bottom: 8px; font-size: 0.78rem; }
        .quadrant { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
        .q-cell { background: var(--bg-elevated); border-radius: 12px; padding: 14px 10px; text-align: center; border: 1px solid var(--border); transition: all 0.3s; }
        .q-cell .emoji { font-size: 1.5rem; margin-bottom: 4px; }
        .q-cell .label { font-size: 0.75rem; font-weight: 500; }
        .q-cell.active { border-color: var(--accent); background: linear-gradient(135deg, rgba(168,85,247,0.15), rgba(236,72,153,0.1)); box-shadow: 0 0 20px var(--accent-glow); transform: scale(1.02); }
        .drive-meter { text-align: center; padding: 24px 16px; }
        .drive-val { font-size: 3.5rem; font-weight: 700; background: linear-gradient(135deg, var(--amber) 0%, #ef4444 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .drive-label { font-size: 0.85rem; color: var(--text-muted); margin-top: 4px; }
        .drive-bar { height: 8px; background: var(--bg-elevated); border-radius: 4px; margin-top: 16px; overflow: hidden; }
        .drive-fill { height: 100%; background: linear-gradient(90deg, var(--amber) 0%, #ef4444 100%); border-radius: 4px; transition: width 0.5s; box-shadow: 0 0 12px rgba(245,158,11,0.4); }
        .empty { color: var(--text-muted); text-align: center; padding: 20px; font-size: 0.85rem; }
        .install-prompt { text-align: center; padding: 32px 16px; }
        .install-prompt .icon { font-size: 3rem; margin-bottom: 12px; opacity: 0.4; }
        .install-prompt p { color: var(--text-muted); font-size: 0.9rem; margin-bottom: 8px; }
        .install-prompt code { display: inline-block; background: var(--bg-elevated); padding: 10px 16px; border-radius: 8px; font-size: 0.8rem; border: 1px solid var(--border); margin-top: 8px; }
        .footer { text-align: center; margin-top: 24px; padding-top: 16px; font-size: 0.7rem; color: var(--text-muted); }
        .footer a { color: var(--accent); text-decoration: none; }
        .footer a:hover { color: var(--pink); }
        .frag-stamp { text-align: right; font-size: 0.65rem; color: var(--text-muted); margin-bottom: 8px; font-variant-numeric: tabular-nums; }
        .statusbar { display: flex; align-items: center; gap: 14px; padding: 10px 14px; margin-bottom: 16px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; font-size: 0.72rem; color: var(--text-muted); flex-wrap: wrap; backdrop-filter: blur(8px); }
        .statusbar-item { display: flex; align-items: center; gap: 6px; }
        .statusbar-item.warn { color: #f59e0b; }
        .statusbar-item.auto { color: var(--emerald); }
        .statusbar-item.steward { color: var(--text-muted); }
        .autonomy-pill { padding: 2px 10px; border-radius: 20px; border: 1px solid var(--border); font-size: 0.68rem; font-weight: 600; letter-spacing: 0.04em; }
        .autonomy-pill.auto { border-color: rgba(16,185,129,0.5); color: var(--emerald); background: rgba(16,185,129,0.08); box-shadow: 0 0 10px rgba(16,185,129,0.25); }
        .autonomy-pill.steward { border-color: var(--border); color: var(--text-secondary); background: var(--bg-elevated); }
        .beat-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--text-muted); transition: background 0.3s, box-shadow 0.3s; }
        .beat-dot.alive { background: var(--emerald); box-shadow: 0 0 8px rgba(16,185,129,0.7); }
        .beat-dot.stale { background: var(--amber); box-shadow: 0 0 8px rgba(245,158,11,0.5); }
        .beat-dot.down { background: #ef4444; box-shadow: 0 0 8px rgba(239,68,68,0.6); }
        .regen-btn { margin-left: auto; background: var(--bg-elevated); border: 1px solid var(--border); color: var(--text-secondary); font-size: 0.72rem; font-weight: 600; padding: 6px 14px; border-radius: 10px; cursor: pointer; transition: all 0.2s; }
        .regen-btn:hover { border-color: var(--accent); color: var(--text); box-shadow: 0 0 12px var(--accent-glow); }
        .regen-btn:disabled { opacity: 0.5; cursor: wait; }
        .sparkline { display: inline-flex; align-items: flex-end; gap: 2px; height: 12px; }
        .spark-bar { width: 4px; border-radius: 1px; background: var(--text-muted); transition: height 0.4s ease; }
        .spark-bar.ok { background: var(--emerald); }
        .spark-bar.warn { background: var(--amber); }
        .spark-bar.bad { background: #ef4444; }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <div class="avatar-wrap">
HTMLHEAD

if [ -n "$AVATAR_BASE64" ]; then
    echo "            <img src=\"$AVATAR_BASE64\" class=\"avatar\">" >> "$OUTPUT_FILE"
else
    echo "            <div class=\"avatar-placeholder\">🧠</div>" >> "$OUTPUT_FILE"
fi


# ── Haxx link indicator: DATA-PLANE probe, never control-plane status ──────
# The link state baked into the status bar below comes ONLY from the
# heartbeat card's cached probe artifact (heartbeat-check-latest.json):
# its dashboard_tunnel check verifies the path end-to-end FROM codypc
# itself (HTTP 200 on codypc 127.0.0.1:18123 behind the REAL_PC identity
# guard), and the checker rewrites the artifact every card run (30 min).
# The builder never probes and never SSHes — it reads the cached result
# and its timestamp. Fresh (<=35m) pass = UP/green, fresh fail =
# DOWN/red, anything older or unreadable = UNKNOWN/amber, never green.
# HAXX_LINK_PROBE_FILE overrides the artifact path (fixture testing);
# ATLAS_LINK_PROBE_FILE remains accepted as a frozen alias.
HAXX_LINK_PROBE_FILE="${HAXX_LINK_PROBE_FILE:-${ATLAS_LINK_PROBE_FILE:-$HOME/workspace/memory-backups/heartbeat-check-latest.json}}"
read -r LINK_STATE LINK_DOT LINK_TIME <<< "$(HAXX_LINK_PROBE_FILE="$HAXX_LINK_PROBE_FILE" python3 - <<'PYEOF'
import json, os, sys
from datetime import datetime
from zoneinfo import ZoneInfo
PT = ZoneInfo("America/Los_Angeles")
try:
    d = json.load(open(os.environ["HAXX_LINK_PROBE_FILE"]))
    raw = d.get("ran_at", "")
    naive = datetime.strptime(raw.rsplit(" ", 1)[0], "%Y-%m-%d %H:%M:%S")
    when = naive.replace(tzinfo=PT)
    age_m = (datetime.now(PT) - when).total_seconds() / 60.0
    res = {r.get("check"): r.get("pass") for r in d.get("results", [])}
    ok = res.get("dashboard_tunnel")
    hhmm = when.strftime("%H:%M")
    if age_m > 35 or age_m < -5 or ok is None:
        print("unknown stale %s" % hhmm)
    elif ok:
        print("up alive %s" % hhmm)
    else:
        print("down down %s" % hhmm)
except Exception:
    print("unknown stale --:--")
PYEOF
)"
case "$LINK_STATE" in
  up)   LINK_TEXT="🔗 Haxx link UP · probe $LINK_TIME" ;;
  down) LINK_TEXT="🔗 Haxx link DOWN · probe $LINK_TIME" ;;
  *)    LINK_TEXT="🔗 Haxx link unknown — last probe $LINK_TIME" ;;
esac
case "$LINK_DOT" in alive|stale|down) ;; *) LINK_DOT="stale" ;; esac
AGENT_NAME_ESC=$(html_escape "$AGENT_NAME")
LINK_TEXT_ESC=$(html_escape "$LINK_TEXT")

cat >> "$OUTPUT_FILE" << HEADER
            <div class="status-dot" style="background: var(--accent);"></div>
        </div>
        <div class="header-info">
            <h1>$AGENT_NAME_ESC</h1>
            <div class="subtitle">Brain Dashboard</div>
        </div>
    </div>

    <div class="statusbar">
        <div class="statusbar-item"><span class="beat-dot" id="statusDot"></span><span id="statusBeat">💓 beat —</span></div>
        <div class="statusbar-item"><span id="statusJob">⚙️ job —</span></div>
        <div class="statusbar-item"><span id="statusFrags">🧩 fragments —</span></div>
        <div class="statusbar-item" id="statusSparkWrap" title="per-job success rate, most recent runs"><span id="statusSparkLabel">📈 —</span><span class="sparkline" id="statusSpark"></span></div>
        <div class="statusbar-item"><span id="statusHealth">✅ —</span></div>
        <div class="statusbar-item" id="statusAutoWrap" title="autonomy contract mode (deep-brain-kernel.py --autonomy)"><span id="statusAuto"><span class="autonomy-pill steward">🛡 steward</span></span></div>
        <div class="statusbar-item" id="statusDeferWrap" title="weekly self-mod cycle deferral"><span id="statusDefer">⏸ cycle —</span></div>
        <div class="statusbar-item" id="statusLinkWrap" title="Haxx link = codypc data plane, from the heartbeat card dashboard_tunnel probe (verified end-to-end from codypc itself); enrollment/control-plane state is never used"><span class="beat-dot $LINK_DOT" id="statusLinkDot"></span><span id="statusLink">$LINK_TEXT_ESC</span></div>
        <button class="regen-btn" id="regenBtn" title="Run every skill's sync-state.sh, then rebuild the dashboard">🔄 Regenerate</button>
    </div>

    <div class="tabs">
HEADER

# ── Tab buttons ───────────────────────────────────────────────────────────────
for i in $SORTED_IDX; do
    id="${TAB_IDS[$i]}"; label="${TAB_LABELS[$i]}"; icon="${TAB_ICONS[$i]}"
    valid_frag_id "$id" || continue
    echo "        <button class=\"tab\" data-tab=\"$(html_escape "$id")\"><span class=\"tab-icon\">$(html_escape "$icon")</span> $(html_escape "$label")</button>" >> "$OUTPUT_FILE"
done
echo "    </div>" >> "$OUTPUT_FILE"
echo "" >> "$OUTPUT_FILE"

# ── Tab content + collected JS ───────────────────────────────────────────────
JS_STATE_ENTRIES=""
JS_SCRIPTS=""

for i in $SORTED_IDX; do
    id="${TAB_IDS[$i]}"; label="${TAB_LABELS[$i]}"; icon="${TAB_ICONS[$i]}"; slug="${TAB_SLUGS[$i]}"
    valid_frag_id "$id" || continue
    valid_frag_id "$slug" || slug="$id"
    FRAG_FILE="$FRAGMENTS_DIR/$id.json"

    echo "    <!-- $(html_escape "$label") tab -->" >> "$OUTPUT_FILE"
    echo "    <div class=\"tab-content\" id=\"tab-$(html_escape "$id")\">" >> "$OUTPUT_FILE"

    if [ -f "$FRAG_FILE" ]; then
        # Data-age stamp (fix-all F-05, 2026-11-28; fix-run-#3 F-1): surface
        # the fragment's own state timestamp so a tab fed by quiet organs is
        # visibly older than a live one. Uses the fragment DATA's timestamp
        # (never the file mtime — writers re-emit stale state into fresh
        # files). Fragments whose data carries no timestamp key get no stamp
        # rather than a fake one. "data as of" is the last REAL WRITE
        # (.lastUpdated), never the last consultation (.lastConsultedAt):
        # the drain's step-7 readers stamp lastConsultedAt on EVERY drain,
        # including rounds whose pipelines wrote nothing, so preferring it
        # made a failed encode round invisible (09:55 drain: Errors tab
        # showed 18:33:05Z over 18:07:28Z data). When both exist and
        # differ, the consultation time is shown alongside, honestly
        # labelled, so the consultation signal is kept, not hidden.
        FRAG_ASOF=$(jq -r '.data | (.lastUpdated // .lastConsultedAt // .lastRun // .scoredAt // .lastGate // .lastCycle // .lastEvent // .lastBeat // "")' "$FRAG_FILE" 2>/dev/null)
        [ "$FRAG_ASOF" = "null" ] && FRAG_ASOF=""
        FRAG_CONSULTED=$(jq -r '.data | (.lastConsultedAt // "")' "$FRAG_FILE" 2>/dev/null)
        [ "$FRAG_CONSULTED" = "null" ] && FRAG_CONSULTED=""
        if [ -n "$FRAG_ASOF" ]; then
            if [ -n "$FRAG_CONSULTED" ] && [ "$FRAG_CONSULTED" != "$FRAG_ASOF" ]; then
                echo "        <div class=\"frag-stamp\">data as of $(html_escape "$FRAG_ASOF") &middot; consulted $(html_escape "$FRAG_CONSULTED")</div>" >> "$OUTPUT_FILE"
            else
                echo "        <div class=\"frag-stamp\">data as of $(html_escape "$FRAG_ASOF")</div>" >> "$OUTPUT_FILE"
            fi
        fi
        # .html/.script are inlined verbatim BY DESIGN: a fragment writer
        # is trusted code (same trust as a skill script). State DATA is
        # not — it is script-safe-encoded below and escaped at render.
        jq -r '.html // ""' "$FRAG_FILE" >> "$OUTPUT_FILE"
        FRAG_DATA=$(jq -c '.data // {}' "$FRAG_FILE" | script_safe_json)
        FRAG_SCRIPT=$(jq -r '.script // ""' "$FRAG_FILE")
        JS_STATE_ENTRIES="${JS_STATE_ENTRIES}    \"$id\": $FRAG_DATA,
"
        JS_SCRIPTS="${JS_SCRIPTS}
// --- $id ---
try { (() => {
$FRAG_SCRIPT
})(); } catch (e) { console.error('[brain-dashboard] $id tab script failed:', e); }
"
    else
        ICON_ESC=$(html_escape "$icon"); LABEL_ESC=$(html_escape "$label"); SLUG_ESC=$(html_escape "$slug")
        cat >> "$OUTPUT_FILE" << INSTALLPROMPT
        <div class="card">
            <div class="install-prompt">
                <div class="icon">$ICON_ESC</div>
                <p><strong>${LABEL_ESC}</strong> hasn't published a dashboard fragment yet</p>
                <p style="font-size:0.85em;opacity:0.7">(installed skills not yet migrated to the fragment format run their own generate-dashboard.sh instead)</p>
                <code>clawdhub install $SLUG_ESC</code>
            </div>
        </div>
INSTALLPROMPT
        JS_STATE_ENTRIES="${JS_STATE_ENTRIES}    \"$id\": { installed: null },
"
    fi

    echo "    </div>" >> "$OUTPUT_FILE"
    echo "" >> "$OUTPUT_FILE"
done

{
cat << 'FOOTER'
    <div class="footer">Part of the <a href="https://github.com/ImpKind">AI Brain Series</a> 🧠</div>
</div>
<script>
FOOTER

# First tab id by order (deterministic fallback)
FIRST_ID=""
for i in $SORTED_IDX; do FIRST_ID="${TAB_IDS[$i]}"; break; done

cat << JSDATA
const state = {
$JS_STATE_ENTRIES};
const FOCUS_HINT = $(jq -Rn --arg v "$FOCUS_ID" '$v' | script_safe_json);
const FIRST_TAB = $(jq -Rn --arg v "$FIRST_ID" '$v' | script_safe_json);
JSDATA

cat << 'JSCORE'

function activateTab(id) {
    const btn = document.querySelector(`.tab[data-tab="${id}"]`);
    const content = document.getElementById('tab-' + id);
    if (!btn || !content) return false;
    document.querySelectorAll('.tab').forEach(x => x.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(x => x.classList.remove('active'));
    btn.classList.add('active');
    content.classList.add('active');
    return true;
}

document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => {
    activateTab(t.dataset.tab);
    try { localStorage.setItem('brainDashboardTab', t.dataset.tab); } catch (e) {}
}));

// Initial tab precedence: what the human last actually clicked (localStorage)
// > which skill's pipeline just regenerated this file (FOCUS_HINT)
// > lowest-order tab (deterministic default)
let savedTab = null;
try { savedTab = localStorage.getItem('brainDashboardTab'); } catch (e) {}
activateTab(savedTab) || activateTab(FOCUS_HINT) || activateTab(FIRST_TAB);

// ── Live status bar: daemon heartbeat + last job + fragment count ──────
// Backed by the serve-mode server's /__daemon + /__fragments endpoints; the
// Regenerate button POSTs to /__regenerate with the server-injected token.
// Works when served by scripts/serve-dashboard.sh; degrades to static text
// when the file is opened directly (fetch fails are swallowed).
const STATUS_POLL_MS = 10000;
const escHtml = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmtAgo = (iso) => {
  if (!iso) return '—';
  const s = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000));
  if (s < 60) return s + 's ago';
  if (s < 3600) return Math.round(s / 60) + 'm ago';
  if (s < 86400) return Math.round(s / 3600) + 'h ago';
  return Math.round(s / 86400) + 'd ago';
};

function setStatus(id, text, cls) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = text;
  el.className = 'statusbar-item' + (cls ? ' ' + cls : '');
}

function renderJobSparkline(d) {
  const wrap = document.getElementById('statusSparkWrap');
  const spark = document.getElementById('statusSpark');
  const label = document.getElementById('statusSparkLabel');
  if (!wrap || !spark) return;
  const hist = (d.jobs && d.jobs.history) || {};
  const jobs = Object.keys(hist).sort((a, b) => (hist[b].runs - hist[a].runs) || a.localeCompare(b));
  if (!jobs.length) {
    label.textContent = '📈 no runs yet';
    spark.innerHTML = '';
    return;
  }
  const shown = jobs.slice(0, 6);
  const bars = shown.map(j => {
    const h = hist[j];
    const pct = Math.round((h.success_rate || 0) * 100);
    const cls = pct >= 90 ? 'ok' : pct >= 50 ? 'warn' : 'bad';
    const height = Math.max(2, Math.round((h.success_rate || 0) * 12));
    return '<span class="spark-bar ' + cls + '" style="height:' + height + 'px" title="' + escHtml(j) + ': ' + pct + '% (' + h.runs + ' runs)"></span>';
  }).join('');
  label.textContent = '📈 ' + shown.length + ' job' + (shown.length === 1 ? '' : 's');
  spark.innerHTML = bars;
}

function pollStatus() {
  fetch('/__daemon?t=' + Date.now(), { cache: 'no-store', headers: window.__DASH_TOKEN ? {'X-Dashboard-Token': window.__DASH_TOKEN} : {} })
    .then(r => r.json())
    .then(d => {
      const dot = document.getElementById('statusDot');
      if (dot) {
        const ageH = (d.heartbeat && d.heartbeat.lastBeat)
          ? (Date.now() - new Date(d.heartbeat.lastBeat).getTime()) / 3600000
          : 999;
        dot.className = 'beat-dot ' + (ageH < 2 ? 'alive' : ageH < 24 ? 'stale' : 'down');
      }
      setStatus('statusBeat', '💓 beat ' + ((d.heartbeat && d.heartbeat.lastBeat) ? fmtAgo(d.heartbeat.lastBeat) : '—'));
      const lj = d.summary && d.summary.lastJobRun;
      setStatus('statusJob', lj ? '⚙️ ' + lj.name + ' · ' + fmtAgo(lj.at) : '⚙️ no runs yet');
      if (d.summary && d.summary.unhealthyJobs && d.summary.unhealthyJobs.length) {
        setStatus('statusHealth', '⚠️ ' + d.summary.unhealthyJobs.length + ' unhealthy', 'warn');
      } else {
        setStatus('statusHealth', '✅ all healthy');
      }
      const autoEl = document.getElementById('statusAuto');
      if (autoEl) {
        const a = d.autonomy || {};
        const mode = a.mode === 'auto_mode' ? 'auto' : 'steward';
        const ev = a.evidence || {};
        const evTxt = 'streak ' + (ev.clean_streak ?? '—') + '/' + (ev.clean_streak_target ?? '—')
          + ' · unhealthy ' + (ev.unhealthy_jobs ?? '—')
          + ' · rollbacks ' + (ev.auto_rollbacks_in_window ?? '—') + '/' + (ev.max_auto_rollbacks ?? '—');
        autoEl.innerHTML = '<span class="autonomy-pill ' + mode + '">' + (mode === 'auto' ? '🤖 auto' : '🛡 steward') + '</span>';
        const wrap = document.getElementById('statusAutoWrap');
        if (wrap) wrap.title = (mode === 'auto' ? 'auto_mode: pipeline may self-deploy on schedule' : 'steward_mode: human consulted for deploys') + ' — ' + evTxt;
      }
      // Deferral alert: when the weekly self-mod cycle deferred (steward_mode
      // + full_review), proposal-cycle-tick.sh bumps this marker so a steward
      // who expected the cycle to run sees it waited instead of silently no-op'ing.
      const deferEl = document.getElementById('statusDefer');
      if (deferEl) {
        const df = d.lastDeferral;
        if (df && df.deferred !== false) {
          setStatus('statusDefer', '⏸ cycle deferred', 'warn');
          const dw = document.getElementById('statusDeferWrap');
          if (dw) dw.title = (df.autonomy_mode || '?') + ' + ' + (df.review_mode || '?') + ' — the weekly cycle waited for the human at ' + (df.at ? fmtAgo(df.at) : '?') + ' (' + (df.reason || '') + ')';
        } else {
          setStatus('statusDefer', '⏸ cycle —');
        }
      }
      renderJobSparkline(d);
    })
    .catch(() => { setStatus('statusBeat', '💓 daemon offline'); });

  fetch('/__fragments?t=' + Date.now(), { cache: 'no-store', headers: window.__DASH_TOKEN ? {'X-Dashboard-Token': window.__DASH_TOKEN} : {} })
    .then(r => r.json())
    .then(d => {
      setStatus('statusFrags', '🧩 ' + d.count + ' fragments');
      const sig = (d.fragments || []).map(f => f.id + ':' + f.mtime_ns).join('|');
      if (window.__fragSig && sig && sig !== window.__fragSig) { location.reload(); return; }
      if (sig) window.__fragSig = sig;
    })
    .catch(() => {});
}

const regenBtn = document.getElementById('regenBtn');
if (regenBtn) {
  regenBtn.addEventListener('click', () => {
    // Regenerate is a mutation with its OWN credential
    // (DASHBOARD_REGEN_TOKEN on the server), distinct from any read
    // token and never injected into the page or set as a cookie.
    // The operator supplies it once per browser session; the custom
    // headers also serve as the CSRF defense (cross-origin forms and
    // simple requests cannot set them).
    let regenToken = null;
    try { regenToken = sessionStorage.getItem('brainDashRegenToken'); } catch (e) {}
    if (!regenToken) {
      regenToken = window.prompt('Regenerate token (DASHBOARD_REGEN_TOKEN):');
      if (!regenToken) return;
      try { sessionStorage.setItem('brainDashRegenToken', regenToken); } catch (e) {}
    }
    regenBtn.disabled = true;
    regenBtn.textContent = '♻️ Regenerating…';
    fetch('/__regenerate', {
      method: 'POST',
      headers: { 'X-Dashboard-Regen-Token': regenToken, 'X-Dashboard-CSRF': '1' },
    })
      .then(r => {
        if (r.status === 401 || r.status === 403) {
          try { sessionStorage.removeItem('brainDashRegenToken'); } catch (e) {}
          regenBtn.disabled = false;
          regenBtn.textContent = '🔄 Regenerate';
          console.warn('regenerate rejected — check DASHBOARD_REGEN_TOKEN');
          return;
        }
        return r.json();
      })
      .then(d => { if (d) location.reload(); })
      .catch(err => { regenBtn.disabled = false; regenBtn.textContent = '🔄 Regenerate'; console.error(err); });
  });
}

pollStatus();
setInterval(pollStatus, STATUS_POLL_MS);
JSCORE

echo "$JS_SCRIPTS"

cat << 'JSEND'
</script>
</body>
</html>
JSEND
} >> "$OUTPUT_FILE"

# Publish atomically (see the lock block above): the assembled temp file
# replaces the live page in one rename, so no reader ever sees a partial
# generation. Preserve the previous page's permissions across the rename.
[ -f "$OUTPUT_FILE_REAL" ] && { chmod --reference="$OUTPUT_FILE_REAL" "$OUTPUT_FILE" 2>/dev/null; chown --reference="$OUTPUT_FILE_REAL" "$OUTPUT_FILE" 2>/dev/null; } || true
mv -f "$OUTPUT_FILE" "$OUTPUT_FILE_REAL"
OUTPUT_FILE="$OUTPUT_FILE_REAL"
trap - EXIT

# ── Placeholder sanity check (fix-all F-10, 2026-11-28) ─────────────────────
# Fragment HTML renders stat values as literal "0"/"0%" sentinels that the
# fragment's own JS must overwrite from its data. If a writer ever renames an
# element id (or drops the filler), the face shows a zero indistinguishable
# from a real zero — silently. At generation time, verify every sentinel
# element id is referenced (as a quoted string) by its own fragment's script;
# log a loud warning per offender to the dashboard log. NEVER fail generation
# for this — a warned page beats no page.
DASH_LOG="$(dirname "$WORKSPACE")/logs/aibrain-dashboard.log"
FRAGMENTS_DIR="$FRAGMENTS_DIR" DASH_LOG="$DASH_LOG" python3 - <<'PYEOF10' || true
import glob, json, os, re
from datetime import datetime

frag_dir = os.environ.get("FRAGMENTS_DIR", "")
log_path = os.environ.get("DASH_LOG", "")
ph_re = re.compile(
    r'<(?:div|span)[^>]*class="(?:stat-val|stat-val-sm|drive-val)"'
    r'[^>]*id="([^"]+)"[^>]*>(0%?)</(?:div|span)>'
)
warnings = []
for path in sorted(glob.glob(os.path.join(frag_dir, "*.json"))):
    try:
        frag = json.load(open(path))
    except Exception:
        continue
    script = frag.get("script", "") or ""
    for pid, sentinel in ph_re.findall(frag.get("html", "") or ""):
        if ("'%s'" % pid) not in script and ('"%s"' % pid) not in script:
            warnings.append((frag.get("id", os.path.basename(path)), pid, sentinel))
if warnings and log_path:
    try:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        ts = datetime.now().astimezone().isoformat(timespec="seconds")
        with open(log_path, "a") as fh:
            for fid, pid, sentinel in warnings:
                fh.write(
                    "%s [dashboard-builder] ⚠️ PLACEHOLDER WARNING: fragment "
                    "'%s' element #%s holds sentinel '%s' in static HTML and "
                    "no script in the fragment references it — the face will "
                    "render a silent zero for this field.\n"
                    % (ts, fid, pid, sentinel)
                )
    except Exception:
        pass
PYEOF10

echo "🧠 Dashboard generated: $OUTPUT_FILE"
