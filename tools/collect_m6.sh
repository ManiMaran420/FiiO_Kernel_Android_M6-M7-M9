#!/usr/bin/env bash
# Read-only ADB diagnostics. Default output excludes detailed app/audio inventory.
# --full adds potentially private runtime diagnostics; redact before sharing.
set -euo pipefail
adb get-state
for command in 'uname -a' 'cat /proc/version' 'cat /proc/cpuinfo' 'cat /proc/meminfo' 'cat /proc/partitions' 'cat /proc/swaps' 'getprop ro.build.version.release' 'getprop ro.product.cpu.abilist' 'getprop ro.board.platform' 'getprop ro.hardware' 'ls -l /dev/block/by-name' 'ls -l /dev/block/platform' 'ls /system/lib/hw' 'ls /vendor/lib/hw'; do
  printf '\n### %s\n' "$command"
  adb shell "$command" || printf 'Unavailable\n'
done

if [[ "${1:-}" == --full ]]; then
  for command in 'dumpsys meminfo' 'dumpsys media.audio_flinger' 'dumpsys media.audio_policy'; do
    printf '\n### %s\n' "$command"
    adb shell "$command" || printf 'Unavailable\n'
  done
fi
