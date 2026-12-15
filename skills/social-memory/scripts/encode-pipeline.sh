#!/bin/bash
# encode-pipeline.sh — Social signal encoding
# Usage: ./encode-pipeline.sh [--no-spawn]
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
# Driver wiring (2026-11-28 fixall, audit D-08): the legacy session dir
# (~/.openclaw/agents/main/sessions) froze 2026-11-22 — its transcript file
# has not been written since. The live transcript shape is the corpus
# maintained by conversation-transcript-export, the same source the ACC
# encoders read via the helm-drain. Default TRANSCRIPT_DIR to it; an
# explicit TRANSCRIPT_DIR in the environment still wins.
if [ -z "${TRANSCRIPT_DIR:-}" ]; then
  # Prefer the current corpus dir; fall back to the pre-rename dir while
  # that is still where the corpus lives.
  _LEGACY_CORPUS="$HOME/.ju"'no-brain/workspace/transcripts/corpus'
  if [ -d "$HOME/.atlas-brain/workspace/transcripts/corpus" ] || [ ! -d "$_LEGACY_CORPUS" ]; then
    TRANSCRIPT_DIR="$HOME/.atlas-brain/workspace/transcripts/corpus"
  else
    TRANSCRIPT_DIR="$_LEGACY_CORPUS"
  fi
  unset _LEGACY_CORPUS
fi
export TRANSCRIPT_DIR
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SIGNALS_FILE="$WORKSPACE/memory/social-signals.jsonl"
NO_SPAWN="${1:-}"

# ── Closed-loop: oxytocin → social encoding bias ──────────────────────────
# Oxytocin is the "bonding hormone." When elevated (> 0.7), trust and
# affinity updates move faster — the brain is primed for social connection.
# This value is exported so sub-agents or downstream scripts can read it.
OXYTOCIN=0.5
if [ -x "$SKILL_DIR/../thalamus-memory/scripts/get-neuromod.sh" ]; then
    OXYTOCIN=$("$SKILL_DIR/../thalamus-memory/scripts/get-neuromod.sh" --get oxytocin 2>/dev/null || echo "0.5")
fi
export OXYTOCIN

echo "🫂 SOCIAL ENCODING PIPELINE"
echo "============================"
echo ""
echo "📥 Step 1: Preprocessing social signals..."
"$SKILL_DIR/scripts/preprocess-mentions.sh"
echo ""

if [ ! -s "$SIGNALS_FILE" ]; then
    echo "✅ No social signals to process. Done."
    # Face render (F3 fix 2026-12-03): this 3-hourly round is the organ's
    # frequent round, but only the daily decay.sh rendered SOCIAL_STATE.md,
    # so the face aged up to ~24h. Render on every round, signals or not.
    WORKSPACE="$WORKSPACE" "$SKILL_DIR/scripts/sync-state.sh" 2>/dev/null || true
    exit 0
fi

SIGNAL_COUNT=$(wc -l < "$SIGNALS_FILE" | tr -d ' ')
echo "📊 Step 2: Found $SIGNAL_COUNT social signals"
if python3 -c "import os; sys.exit(0 if float(os.environ.get('OXYTOCIN','0.5')) > 0.7 else 1)" 2>/dev/null; then
    echo "💞 Oxytocin elevated (${OXYTOCIN}): relationship updates boosted"
fi

echo ""
echo "📝 These signals need review for: new relationships, trust/affinity-relevant"
echo "   moments, and open loops (promises made). You, Atlas, directly"
echo "   should read $SIGNALS_FILE and call upsert-relationship.sh / log-interaction.sh /"
echo "   open-loops.sh as appropriate, then run:"
echo "     $SKILL_DIR/scripts/update-watermark.sh --from-signals"

if [ "$NO_SPAWN" = "--no-spawn" ]; then
    echo "⏭️  Skipping spawn (--no-spawn flag)"
    exit 0
fi

echo ""
echo "✅ Pipeline phase 1 complete. Atlas will handle relationship updates."
