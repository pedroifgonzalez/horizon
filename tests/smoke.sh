#!/usr/bin/env bash
# Quickshell resolves local QML imports relative to the shell root.
set -euo pipefail
cd "$(dirname "$0")/.."
profile=$(mktemp -d)
trap 'rm -rf -- "$profile"' EXIT
mkdir "$profile/home"
cp -R ui assets backend config tests/Smoke.qml "$profile/"
QT_QPA_PLATFORM=offscreen HOME="$profile/home" timeout 25 quickshell -n -p "$profile/Smoke.qml" 2>&1 | tee "$profile/output"
grep -q 'Feed ready true' "$profile/output"
