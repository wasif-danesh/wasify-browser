#!/usr/bin/env bash
# Get Chromium source at the version in chromium_version.txt (first time or after a bump).
# Uses depot_tools, without git history. Folder: $CHROMIUM_DIR (default ~/chromium).
#   scripts/fetch.sh                 # fetch or move to the pinned version
#   scripts/fetch.sh --install-deps  # also install Chromium's build packages (sudo, first time)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="$(tr -d '[:space:]' < "$ROOT/chromium_version.txt")"
CHROMIUM_DIR="${CHROMIUM_DIR:-$HOME/chromium}"
DEPOT_TOOLS="$CHROMIUM_DIR/depot_tools"

mkdir -p "$CHROMIUM_DIR"
if [ ! -d "$DEPOT_TOOLS" ]; then
  git clone --depth=1 https://chromium.googlesource.com/chromium/tools/depot_tools.git "$DEPOT_TOOLS"
fi
export PATH="$DEPOT_TOOLS:$PATH"
export DEPOT_TOOLS_UPDATE=1

cd "$CHROMIUM_DIR"
if [ ! -f .gclient ]; then
  cat > .gclient <<GCLIENT
solutions = [{
  "name": "src",
  "url": "https://chromium.googlesource.com/chromium/src.git",
  "managed": False,
  "custom_deps": {},
  "custom_vars": {"checkout_pgo_profiles": False},
}]
target_os = ["linux"]
GCLIENT
fi

# Undo our patches first, so the sync starts from clean files.
if [ -d src/.git ]; then
  python3 "$ROOT/scripts/prepare.py" --src src --reset-only
fi

echo "Syncing Chromium $VERSION into $CHROMIUM_DIR/src"
gclient sync --revision "src@refs/tags/$VERSION" --no-history --shallow -D --force --reset --nohooks
git -C src fetch --depth=1 origin "+refs/tags/$VERSION:refs/tags/$VERSION"

if [ "${1:-}" = "--install-deps" ]; then
  src/build/install-build-deps.sh --no-prompt --no-chromeos-fonts
fi

gclient runhooks
echo "Chromium $VERSION is ready in $CHROMIUM_DIR/src"
