#!/usr/bin/env bash
# Pack a release build into wasify-browser-<version>-linux-x64.tar.xz in ./build/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${CHROMIUM_DIR:-$HOME/chromium}/src/out/Wasify-${1:-release}"
VERSION="$(tr -d '[:space:]' < "$ROOT/chromium_version.txt")"
NAME="wasify-browser-$VERSION-linux-x64"
STAGE="$ROOT/build/$NAME"

rm -rf "$STAGE" && mkdir -p "$STAGE"
cd "$OUT"
for f in chrome chrome_crashpad_handler chromedriver icudtl.dat resources.pak \
         chrome_100_percent.pak chrome_200_percent.pak v8_context_snapshot.bin \
         libEGL.so libGLESv2.so libvk_swiftshader.so libvulkan.so.1 vk_swiftshader_icd.json \
         libqt5_shim.so libqt6_shim.so; do
  if [ -e "$f" ]; then cp -a "$f" "$STAGE/"; fi
done
cp -a chrome_sandbox "$STAGE/chrome-sandbox"
cp -a locales "$STAGE/"
cp "$ROOT/LICENSE" "$STAGE/LICENSE.wasify"

cd "$ROOT/build"
tar -cJf "$NAME.tar.xz" "$NAME"
sha256sum "$NAME.tar.xz" > "$NAME.tar.xz.sha256"
echo "$ROOT/build/$NAME.tar.xz"
