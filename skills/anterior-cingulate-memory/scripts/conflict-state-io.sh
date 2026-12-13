#!/usr/bin/env bash
# Shared lock convention: the same sibling .lock used by safe-write.sh.
# Source this helper; caller owns the lock across read/modify/replace.
acc_lock_state() {
  exec 201>"${STATE_FILE}.lock" || return 1
  if ! flock -x -w 15 201; then
    echo "ACC: conflict-state lock unavailable" >&2
    exec 201>&-
    return 1
  fi
}
acc_unlock_state() {
  exec 201>&-
}
acc_replace_state() {
  local temp
  temp=$(mktemp "${STATE_FILE}.tmp.XXXXXX") || return 1
  if ! printf '%s\n' "$1" > "$temp" ||
     ! jq -e 'type == "object"' "$temp" >/dev/null ||
     ! chmod --reference="$STATE_FILE" "$temp" ||
     ! mv -f -- "$temp" "$STATE_FILE"; then
    rm -f -- "$temp"
    return 1
  fi
}
