#!/usr/bin/env bash
# Build Wasify Browser from a prepared tree (run `just prepare` first).
#   scripts/build.sh          # dev build: quicker, for checking patches
#   scripts/build.sh release  # release build: is_official_build
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KIND="${1:-dev}"
CHROMIUM_DIR="${CHROMIUM_DIR:-$HOME/chromium}"
SRC="$CHROMIUM_DIR/src"
OUT="out/Wasify-$KIND"
export PATH="$CHROMIUM_DIR/depot_tools:$PATH"

case "$KIND" in dev|release) ;; *) echo "unknown build kind: $KIND (dev or release)" >&2; exit 2 ;; esac

mkdir -p "$SRC/$OUT"
{
  cat "$ROOT/flags.gn"
  if [ "$KIND" = release ]; then cat "$ROOT/flags.release.gn"; fi
} > "$SRC/$OUT/args.gn"

cd "$SRC"
gn gen "$OUT"
autoninja -C "$OUT" chrome chrome_sandbox chromedriver
echo "Built $SRC/$OUT/chrome"
