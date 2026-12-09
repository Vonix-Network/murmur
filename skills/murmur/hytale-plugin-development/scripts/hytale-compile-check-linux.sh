#!/usr/bin/env bash
# Linux per-cell compile gate for Hytale port lanes — the box/CI variant.
# The sibling scripts/hytale-compile-check.sh is Windows-flavored (cygpath,
# Adoptium discovery); this one targets /usr JDKs and POSIX paths. Parallel
# workers authoring disjoint packages must prove their code compiles WITHOUT
# running gradle (concurrent builds fight over build/ and .gradle/).
#
# Usage (from the repo root):
#   bash scripts/hytale-compile-check-linux.sh hytale/src/main/java/<pkg>/<cell> [...]
#
# Env overrides: HYTALE_JDK, HYTALE_API_JAR, HYTALE_CORE_JAR, HYTALE_SRC_ROOT, HYTALE_RELEASE
# Exit 0 = zero javac errors. Prints COMPILE_GATE=PASS|FAIL and the log path.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

JDK="${HYTALE_JDK:-/usr/lib/jvm/java-25-openjdk-amd64}"
API_JAR="${HYTALE_API_JAR:-$HOME/DEV/vg-hytale-deps/Server-0.7.4.jar}"
SRC_ROOT="${HYTALE_SRC_ROOT:-$REPO_ROOT/hytale/src/main/java}"
RELEASE="${HYTALE_RELEASE:-21}"

if [ -z "${HYTALE_CORE_JAR:-}" ]; then
  CORE_JAR="$(ls -1 "$REPO_ROOT"/core/build/libs/*.jar 2>/dev/null | grep -v -- '-sources' | grep -v -- '-javadoc' | head -1)"
else
  CORE_JAR="$HYTALE_CORE_JAR"
fi

[ -x "$JDK/bin/javac" ] || { echo "COMPILE_GATE=ERROR missing jdk at $JDK (set HYTALE_JDK)"; exit 2; }
[ -f "$API_JAR" ] || { echo "COMPILE_GATE=ERROR missing Hytale API jar at $API_JAR"; exit 2; }
[ -n "$CORE_JAR" ] && [ -f "$CORE_JAR" ] \
  || { echo "COMPILE_GATE=ERROR missing core jar (parent must build core first)"; exit 2; }
[ "$#" -ge 1 ] || { echo "COMPILE_GATE=ERROR no source roots given"; exit 2; }

OUT="$REPO_ROOT/.buildlogs/cc/$(date +%s)-$$"
mkdir -p "$OUT/classes"
CP="$API_JAR:$CORE_JAR"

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
