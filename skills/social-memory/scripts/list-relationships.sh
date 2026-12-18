#!/bin/bash
# list-relationships.sh — Usage: list-relationships.sh [--type human|ai_agent]
set -e
WORKSPACE="${WORKSPACE:-${BRAIN_WORKSPACE:-$HOME/workspace/harness}}"
STATE_FILE="$WORKSPACE/memory/social-state.json"
[ ! -f "$STATE_FILE" ] && { echo "❌ No social state found"; exit 1; }

TYPE_FILTER=""
[ "$1" = "--type" ] && TYPE_FILTER="$2"

# Type filter is data via --arg, never spliced into the jq program.
COUNT=$(jq --arg tf "$TYPE_FILTER" '[.relationships | to_entries[] | select($tf == "" or .value.type == $tf)] | length' "$STATE_FILE")
[ "$COUNT" -eq 0 ] && { echo "No relationships recorded."; exit 0; }

jq -r --arg tf "$TYPE_FILTER" '.relationships | to_entries[] | select($tf == "" or .value.type == $tf) | "\(.key): \(.value.name) (\(.value.type), trust \(.value.trust), affinity \(.value.affinity), \(.value.interactionCount) interactions)"' "$STATE_FILE"
