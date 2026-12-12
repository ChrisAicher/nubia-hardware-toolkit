#!/bin/sh
# Development diagnostic only; not a runtime dependency.
set -eu
config=${1:-04002001}
case "$config" in
    0400200[1-7]|0400300[1-7]) ;;
    *) printf '%s\n' 'Use a known constant or breathing preset (04002001–04002007 or 04003001–04003007).' >&2; exit 2 ;;
esac
cleanup() { adb shell service call ColorfulLightService 2 i32 0 s16 "$config"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
adb shell service call ColorfulLightService 2 i32 1 s16 "$config"
printf '%s\n' 'Press Enter to exit preview.'
read -r _
