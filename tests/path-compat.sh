#!/bin/bash
# Convert temporary paths only when running in a Cygwin/MSYS shell.
# On Linux, mktemp already returns the native path Python and child tools need.
path_to_python() {
  if command -v cygpath >/dev/null 2>&1; then
    cygpath -am "$1"
  else
    printf '%s\n' "$1"
  fi
}

path_to_posix() {
  if command -v cygpath >/dev/null 2>&1; then
    cygpath -u "$1"
  else
    printf '%s\n' "$1"
  fi
}
