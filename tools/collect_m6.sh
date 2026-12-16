#!/usr/bin/env bash
# Read-only ADB diagnostics.
set -euo pipefail
adb get-state
for command in 'uname -a' 'cat /proc/version' 'cat /proc/cpuinfo' 'cat /proc/meminfo' 'cat /proc/partitions' 'cat /proc/swaps' 'getprop ro.build.version.release' 'getprop ro.product.cpu.abilist' 'getprop ro.board.platform' 'getprop ro.hardware' 'ls -l /dev/block/by-name' 'ls -l /dev/block/platform' 'ls /system/lib/hw' 'ls /vendor/lib/hw' 'dumpsys meminfo' 'dumpsys media.audio_flinger' 'dumpsys media.audio_policy'; do
  printf '\n### %s\n' "$command"
  adb shell "$command" || printf 'Unavailable\n'
done
