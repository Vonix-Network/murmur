#!/usr/bin/env bash
# Per-cell compile gate for a Hytale plugin lane.
#
# Why: parallel workers authoring disjoint packages in one tree must be able to prove
# their code compiles WITHOUT running gradle (concurrent builds fight over build/ and
# .gradle/). This compiles only the given source roots against the real server API jar
# plus the parent's prebuilt bundled classpath, into a private per-run directory.
#
# Usage (from the repo root):
#   bash scripts/hytale-compile-check.sh hytale/src/main/java/<pkg>/capture [more roots...]
#
# Env overrides: HYTALE_JDK, HYTALE_API_JAR, HYTALE_BUNDLED_JAR, HYTALE_SRC_ROOT, HYTALE_RELEASE
#
# Exit 0 = zero javac errors. Prints COMPILE_GATE=PASS|FAIL and the log path.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# javac is a NATIVE binary on Windows: hand it a native (C:/...) root, never /c/...
REPO_ROOT="$(cygpath -m "$REPO_ROOT" 2>/dev/null || echo "$REPO_ROOT")"

JDK="${HYTALE_JDK:-}"
if [ -z "$JDK" ]; then
  for c in "C:/Program Files/Eclipse Adoptium"/*hotspot "$HOME/AppData/Local/Programs/Eclipse Adoptium"/*hotspot; do
    [ -x "$c/bin/javac" ] || [ -f "$c/bin/javac.exe" ] && JDK="$c" && break
  done
fi
API_JAR="${HYTALE_API_JAR:-$HOME/hytale-deps/Server.jar}"
BUNDLED_JAR="${HYTALE_BUNDLED_JAR:-}"
SRC_ROOT="${HYTALE_SRC_ROOT:-$REPO_ROOT/hytale/src/main/java}"
RELEASE="${HYTALE_RELEASE:-25}"

[ -n "$JDK" ] && { [ -x "$JDK/bin/javac" ] || [ -f "$JDK/bin/javac.exe" ]; } \
  || { echo "COMPILE_GATE=ERROR missing jdk (set HYTALE_JDK)"; exit 2; }
[ -f "$API_JAR" ] || { echo "COMPILE_GATE=ERROR missing Hytale API jar at $API_JAR"; exit 2; }
if [ -z "$BUNDLED_JAR" ]; then
  BUNDLED_JAR="$(ls -1 "$REPO_ROOT"/hytale/build/libs/*[!s].jar 2>/dev/null | head -1)"
fi
[ -n "$BUNDLED_JAR" ] && [ -f "$BUNDLED_JAR" ] \
  || { echo "COMPILE_GATE=ERROR missing bundled classpath jar (parent must build first)"; exit 2; }
[ "$#" -ge 1 ] || { echo "COMPILE_GATE=ERROR no source roots given"; exit 2; }

OUT="$REPO_ROOT/.buildlogs/cc/$(date +%s)-$$"
mkdir -p "$OUT/classes"
CP="$API_JAR;$BUNDLED_JAR;$REPO_ROOT/hytale/build/classes/java/main"

FILES=()
for arg in "$@"; do
  if [ -d "$arg" ]; then
    while IFS= read -r f; do FILES+=("$f"); done < <(find "$arg" -name '*.java' -type f | sort)
  elif [ -f "$arg" ]; then
    FILES+=("$arg")
  else
    echo "COMPILE_GATE=ERROR not a file or directory: $arg"; exit 2
  fi
done
[ "${#FILES[@]}" -ge 1 ] || { echo "COMPILE_GATE=ERROR no .java files found in given roots"; exit 2; }

echo "COMPILE_GATE=START roots=$* files=${#FILES[@]}"
"$JDK/bin/javac" -nowarn -encoding UTF-8 --release "$RELEASE" \
  -cp "$CP" -sourcepath "$SRC_ROOT" -d "$OUT/classes" "${FILES[@]}" 2>&1 | tee "$OUT/javac.log"
rc=${PIPESTATUS[0]}
if [ "$rc" -eq 0 ]; then
  echo "COMPILE_GATE=PASS classes=$(find "$OUT/classes" -name '*.class' | wc -l) log=$OUT/javac.log"
else
  echo "COMPILE_GATE=FAIL errors=$(grep -c 'error:' "$OUT/javac.log") log=$OUT/javac.log"
fi
exit "$rc"
