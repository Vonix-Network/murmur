#!/usr/bin/env bash
# Render VonixGuardian's REAL command output without a Minecraft server.
#
# The chat formatters depend on MC's Component and the loader cells have no test
# source set, so there is no unit-test path to the bytes a player sees. But the
# core-side formatters are plain Java: compile them and execute them.
#
# Use this to answer "is the command output readable?" with literal evidence
# instead of an opinion, and to diff current vs proposed wording.
#
# Usage:  ./render-command-output.sh /path/to/vonixguardian
# Then add a probe class beside it that constructs real state and prints it.

set -euo pipefail
REPO="${1:?usage: render-command-output.sh <repo-root>}"
OUT="${TMPDIR:-/tmp}/vg-render"
CORE="$REPO/core/src/main/java"

[ -d "$CORE" ] || { echo "not a VG tree: $CORE missing" >&2; exit 1; }
rm -rf "$OUT"; mkdir -p "$OUT"

# 3rd-party deps come from the Gradle cache; do not vendor them.
CP=$(find "$HOME/.gradle/caches" -name 'gson-*.jar' -o -name 'slf4j-api-*.jar' 2>/dev/null | tr '\n' ':')
[ -n "$CP" ] || echo "WARN: gson/slf4j not found in gradle cache; engine-side classes will fail" >&2

# String-returning formatters compile from sourcepath alone.
javac -d "$OUT" -sourcepath "$CORE" \
  "$CORE/network/vonix/guardian/core/command/MutationOutcomeFormatter.java"

# Anything that reaches the engine additionally needs the classpath deps.
javac -cp "$OUT:$CP" -d "$OUT" -sourcepath "$CORE" \
  "$CORE/network/vonix/guardian/core/rollback/RollbackPlan.java"

cat > "$OUT/Probe.java" <<'JAVA'
import network.vonix.guardian.core.query.*;
import network.vonix.guardian.core.rollback.*;
import network.vonix.guardian.core.command.MutationOutcomeFormatter;
import java.util.*;

public class Probe {
    // ACTION: the RollbackResult record is wide. Read its component order from
    // core/.../rollback/RollbackResult.java before trusting this call — a
    // transposed argument compiles fine when the types line up and silently
    // prints affected=0 while you believe you modelled 318.
    static RollbackResult mk(boolean preview, RollbackResult.Status st,
                             int affected, int planned, int skipped,
                             int failed, int comp, int repair,
                             long batch, boolean closed) {
        QueryFilter f = new QueryFilter(List.of(),
            System.currentTimeMillis() - 3_600_000L, null, 10, null, 0, 0, 0,
            List.of(), List.of(), List.of(), false, false, preview, false,
            false, false, null, Set.of());
        List<Long> aff = new ArrayList<>(), skp = new ArrayList<>();
        for (long i = 1; i <= affected; i++) aff.add(i);
        for (long i = 1; i <= skipped; i++) skp.add(1000 + i);
        return new RollbackResult(UUID.randomUUID(), RollbackResult.Mode.ROLLBACK,
            preview, aff, skp, planned, planned, f, st, batch, failed, comp,
            repair, closed);
    }

    public static void main(String[] a) {
        System.out.println("--- applied ---");
        for (String l : MutationOutcomeFormatter.lines("Rollback",
                mk(false, RollbackResult.Status.SUCCESS, 318, 320, 2, 0, 0, 0, 17, true), null))
            System.out.println(l);

        System.out.println("\n--- preview ---");
        for (String l : MutationOutcomeFormatter.lines("Rollback",
                mk(true, RollbackResult.Status.SUCCESS, 318, 320, 2, 0, 0, 0, 0, false), null))
            System.out.println(l);

        System.out.println("\n--- needs repair ---");
        for (String l : MutationOutcomeFormatter.lines("Rollback",
                mk(false, RollbackResult.Status.REPAIR_REQUIRED, 310, 320, 2, 8, 0, 8, 19, false), null))
            System.out.println(l);
    }
}
JAVA

javac -cp "$OUT:$CP" -d "$OUT" "$OUT/Probe.java"
java -cp "$OUT:$CP" Probe

echo
echo "Compiled classes in $OUT — add more probes there."
