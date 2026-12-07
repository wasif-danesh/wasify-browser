#!/usr/bin/env bash
# Quick checks on a built browser: it starts, says its name and version, and renders a page.
#   scripts/smoke_test.sh [dev|release]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KIND="${1:-dev}"
CHROME="${CHROMIUM_DIR:-$HOME/chromium}/src/out/Wasify-$KIND/chrome"
VERSION="$(tr -d '[:space:]' < "$ROOT/chromium_version.txt")"
PROFILE="$(mktemp -d)"
trap 'rm -rf "$PROFILE"' EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }

[ -x "$CHROME" ] || fail "no browser at $CHROME"

got="$("$CHROME" --version)"
echo "version: $got"
case "$got" in "Wasify Browser $VERSION"*) ;; *) fail "expected 'Wasify Browser $VERSION'" ;; esac

# --no-sandbox only here: CI VMs often block the user namespaces the sandbox needs.
dom="$("$CHROME" --headless=new --no-sandbox --user-data-dir="$PROFILE" --disable-gpu \
  --dump-dom 'data:text/html,<title>t</title><p id=x>wasify-ok</p>')"
grep -q 'wasify-ok' <<<"$dom" || fail "page did not render"
echo "page renders"
echo "Smoke test passed."
