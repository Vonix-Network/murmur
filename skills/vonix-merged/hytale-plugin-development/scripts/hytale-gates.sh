#!/usr/bin/env bash
# Gate ladder 1+2 for a Hytale plugin jar: server-codec manifest parse, then linkage.
#
# Usage (from the repo root):  bash scripts/hytale-gates.sh [path-to-plugin-jar]
# Env overrides: HYTALE_JDK, HYTALE_API_JAR
#
# Runs on the JVM that builds the lane (JDK 25 here) against the real server jar, so it
# needs no Hytale install and no assets. Gate 3 (PLUGIN_LOAD_VERIFIED) still needs assets
# and is NOT covered by this script.
#
# A non-empty `unresolved:` list is only a defect when the classes are ours: shading a
# library drags in its optional integrations (HikariCP hibernate/metrics/javassist, log4j
# OSGi activators). Exclude those in the jar task, then this gate goes clean.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
JDK="${HYTALE_JDK:-/usr/lib/jvm/java-25-openjdk-amd64}"
API_JAR="${HYTALE_API_JAR:-$HOME/hytale-deps/Server.jar}"
PLUGIN_JAR="${1:-$(ls -1 "$REPO_ROOT"/*/build/libs/*.jar 2>/dev/null | head -1)}"
OUT="$REPO_ROOT/.buildlogs/gates/$(date +%s)-$$"
mkdir -p "$OUT"

[ -x "$JDK/bin/javac" ] || { echo "GATES=ERROR missing jdk at $JDK (set HYTALE_JDK)"; exit 2; }
[ -f "$API_JAR" ] || { echo "GATES=ERROR missing Hytale API jar at $API_JAR"; exit 2; }
[ -f "$PLUGIN_JAR" ] || { echo "GATES=ERROR missing plugin jar ($PLUGIN_JAR)"; exit 2; }

echo "PLUGIN_JAR=$PLUGIN_JAR"
echo "SHA256=$(sha256sum "$PLUGIN_JAR" | cut -d' ' -f1)"
echo "SIZE=$(stat -c%s "$PLUGIN_JAR")"

cat > "$OUT/GateRunner.java" <<'JAVA'
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.*;
import java.util.*;
import java.util.jar.*;

public final class GateRunner {
    public static void main(String[] args) throws Exception {
        Path apiJar = Paths.get(args[0]);
        Path pluginJar = Paths.get(args[1]);

        // ---- Gate 1: manifest.json at jar root, parsed by the SERVER's own codec ----
        String manifestText;
        try (JarFile jf = new JarFile(pluginJar.toFile())) {
            JarEntry e = jf.getJarEntry("manifest.json");
            if (e == null) { System.out.println("MANIFEST_PARSE_VERIFIED=FAIL reason=manifest.json not at jar root"); return; }
            manifestText = new String(jf.getInputStream(e).readAllBytes(), java.nio.charset.StandardCharsets.UTF_8);
        }
        String main;
        try {
            org.bson.Document doc = org.bson.Document.parse(manifestText);
            var parsed = com.hypixel.hytale.common.plugin.PluginManifest.CODEC.decode(doc.toBsonDocument());
            main = String.valueOf(parsed.getMain());
            System.out.println("MANIFEST_PARSE_VERIFIED=PASS group=" + parsed.getGroup() + " name=" + parsed.getName()
                    + " version=" + parsed.getVersion() + " main=" + main);
        } catch (Throwable t) {
            System.out.println("MANIFEST_PARSE_VERIFIED=FAIL: " + t);
            t.printStackTrace(System.out);
            return;
        }

        // ---- Gate 2: linkage. Resolve every class in the plugin jar ----
        URL[] urls = { apiJar.toUri().toURL(), pluginJar.toUri().toURL() };
        try (URLClassLoader cl = new URLClassLoader(urls, ClassLoader.getPlatformClassLoader())) {
            List<String> classes = new ArrayList<>();
            try (JarFile jf = new JarFile(pluginJar.toFile())) {
                for (JarEntry e : Collections.list(jf.entries())) {
                    String n = e.getName();
                    if (n.endsWith(".class") && !n.startsWith("META-INF/") && !n.contains("module-info"))
                        classes.add(n.substring(0, n.length() - 6).replace('/', '.'));
                }
            }
            int resolved = 0;
            List<String> failures = new ArrayList<>();
            for (String cn : classes) {
                try {
                    Class<?> c = Class.forName(cn, false, cl);
                    c.getDeclaredMethods(); c.getDeclaredFields(); c.getDeclaredConstructors();
                    resolved++;
                } catch (Throwable t) {
                    failures.add(cn + " :: " + t.getClass().getSimpleName() + ": " + t.getMessage());
                }
            }
            // Superclass chain compared BY NAME: API classes sit in a different loader,
            // so isAssignableFrom is a false negative.
            String chain;
            try {
                Class<?> mc = Class.forName(main, false, cl);
                String sup = mc.getSuperclass() == null ? "null" : mc.getSuperclass().getName();
                chain = sup.endsWith("plugin.JavaPlugin") ? "PASS" : "FAIL super=" + sup;
            } catch (Throwable t) { chain = "FAIL " + t; }
            System.out.println("LINKAGE_VERIFIED=" + (failures.isEmpty() ? "PASS" : "FAIL")
                    + " resolved=" + resolved + "/" + classes.size() + " superchain=" + chain);
            for (String f : failures) System.out.println("  unresolved: " + f);
        }
    }
}
JAVA

# The runner needs bson on its own classpath; it is already in the Gradle cache.
M2="$HOME/.gradle/caches/modules-2/files-2.1"
BSON=$(find "$M2" -name 'bson-*.jar' ! -name '*sources*' 2>/dev/null | head -1)
CP="$API_JAR${BSON:+:$BSON}"

"$JDK/bin/javac" -nowarn -d "$OUT/classes" -cp "$CP" "$OUT/GateRunner.java" 2>&1 | tail -5
[ "${PIPESTATUS[0]}" -eq 0 ] || { echo "GATES=ERROR gate runner failed to compile (bson=$BSON)"; exit 2; }

"$JDK/bin/java" -cp "$OUT/classes:$CP" GateRunner "$API_JAR" "$PLUGIN_JAR" 2>&1 | tail -30
echo "GATE_LOG=$OUT"
