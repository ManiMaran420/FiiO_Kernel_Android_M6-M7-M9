#!/usr/bin/env bash
# Explicitly invoked, no daemon, no root escalation, no forced process kills.
set -euo pipefail
jar="${1:?Usage: dot_process_limit.sh /path/to/dot-process-limit.jar get|set [2|4|-1]}"
shift
case "$*" in "get"|"set 2"|"set 4"|"set -1") ;; *) echo "Invalid command" >&2; exit 1;; esac
prop() { adb shell getprop "$1" | tr -d '\r'; }
[[ "$(prop ro.product.device)" == smdk7270 && "$(prop ro.product.model)" == "FiiO M6" && "$(prop ro.build.version.release)" == 7.0 ]] || { echo "Expected Android 7 FiiO M6" >&2; exit 1; }
remote="/data/local/tmp/dot-process-limit-$$.jar"
trap 'adb shell rm -f "$remote" >/dev/null 2>&1 || true' EXIT
adb push "$jar" "$remote" >/dev/null
# shell must already have the framework permission; failure is intentional otherwise.
adb shell "CLASSPATH=$remote app_process /system/bin org.dot.m6.tools.ProcessLimit $*"
