#!/bin/sh
# Flatten LWJGL native .so files into <instance>/natives for a headless Forge client.
#
# Usage: extract-natives.sh <instance_dir> <lwjgl_version>
#
# The native jars nest their content under linux/x64/org/lwjgl/... so a plain `unzip -d natives`
# leaves the .so files buried and LWJGL cannot find them. Find and flatten instead.
set -eu

BASE="$1"
VER="$2"
DEST="$BASE/natives"

rm -rf "$DEST"
mkdir -p "$DEST"
TMP=$(mktemp -d)

for j in $(find "$BASE/libraries/org/lwjgl" -name "*-natives-linux.jar" -path "*$VER*"); do
  unzip -o -q "$j" -d "$TMP" 2>/dev/null || true
done

find "$TMP" -name '*.so' -exec cp -n {} "$DEST/" \; 2>/dev/null || true
rm -rf "$TMP"

COUNT=$(ls "$DEST"/*.so 2>/dev/null | wc -l)
echo "extracted $COUNT native .so files into $DEST"
test "$COUNT" -gt 0 || { echo "ERROR: no natives extracted" >&2; exit 1; }
