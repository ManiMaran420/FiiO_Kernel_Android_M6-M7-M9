#!/usr/bin/env bash
# Acquire the official stock OTA only; exact digest verification happens before extraction.
set -euo pipefail
out="${1:-stock.zip}"
if [[ -e "$out" ]]; then echo "Refusing to overwrite $out" >&2; exit 1; fi
if ! curl --fail --location --proto '=https' --proto-redir '=https' --retry 2 --connect-timeout 30 --max-time 480 --max-filesize 1073741824 --output "$out" 'https://m6pack.fiio.net/1.0.3/m6-ota-1.0.4.zip'; then
  rm -f "$out"
  curl --fail --location --proto '=https' --proto-redir '=https' --retry 2 --connect-timeout 30 --max-time 480 --max-filesize 1073741824 --output "$out" 'https://drive.usercontent.google.com/download?id=1wepS_qez85dntPc63ASmrezdAtrzVTIg&export=download&confirm=t'
fi
echo "18aade002af1f2822c27fa3d55a76b980e628a864aceb0ada4c52b8977fece9c  $out" | sha256sum --check
