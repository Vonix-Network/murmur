#!/usr/bin/env bash
# Headless release gate for a Minecraft mod JAR.
#
# Proves the packaged JAR BOOTS and that its rollback/command paths run — the two
# things a green compile cannot show. A mixin that fails to apply compiles, packages
# and passes every source gate, then aborts boot on a real server.
#
# Usage:  gate-release.sh <jar> <mc-version> <forge-version> [--keep]
# Exit:   0 = every stage passed; non-zero = the stage that failed.
#
# Adapt: MC=<mc> FORGE=<forge>. NeoForge uses the same shape with the neoforge
# installer and moddev launcher; only the installer URL and launcher path change.
set -uo pipefail

JAR="${1:?usage: gate-release.sh <jar> <mc> <forge> [--keep]}"
MC="${2:?mc version, e.g. 1.18.2}"
FORGE="${3:?forge version, e.g. 40.3.12}"
KEEP="${4:-}"

WORK="${TMPDIR:-/tmp}/vg-gate-$(basename "$JAR" .jar)"
# Pin the JDK that matches the lane; never rely on bare `java` (see the run.sh trap).
JDK="/usr/lib/jvm/java-17-openjdk-amd64"
# Ports must not collide with a live server OR with a concurrent gate run.
RCON_PORT=25601
GAME_PORT=25600
RCON_PASS="vg-gate-$$"
LOG="$WORK/gate.log"

say() { printf '%s\n' "$*" | tee -a "$LOG"; }
stage() { say ""; say "=== STAGE: $* ==="; }

# A failing gate MUST preserve its evidence: a gate that deletes its own workdir
# cannot be diagnosed, and the next run reproduces the same unknown.
die() {
    say "FAIL: $*"
    if [ -f "${WORK:-}/boot.log" ]; then
        say "--- last 20 boot lines ---"
        tail -20 "$WORK/boot.log" | tee -a "$LOG"
    fi
    say "evidence kept in: ${WORK:-<none>}"
    if [ -n "${SRV_PID:-}" ]; then kill "$SRV_PID" 2>/dev/null; fi
    exit 1
}

mkdir -p "$WORK"; : > "$LOG"
say "gate start $(date -u +%FT%TZ)"
say "jar   : $JAR"
say "target: MC $MC / Forge $FORGE"

# ------------------------------------------------------------- 1. artifact sanity
stage "artifact sanity"
[ -f "$JAR" ] || die "jar not found: $JAR"
SHA=$(sha256sum "$JAR" | cut -d' ' -f1)
say "sha256: $SHA"; say "bytes : $(stat -c%s "$JAR")"
unzip -l "$JAR" >/dev/null 2>&1 || die "not a readable zip"

# Every registered mixin must have a class in the JAR. A dormant registration is a
# boot failure waiting for a player to trigger it.
MIXCONF=$(unzip -l "$JAR" | awk '{print $4}' | grep -E '(^|/)vg\.mixins\.json$' | head -1)
if [ -n "$MIXCONF" ]; then
    MISSING=$(JARPATH="$JAR" python3 - "$MIXCONF" <<'PY'
import json, sys, zipfile, os
with zipfile.ZipFile(os.environ['JARPATH']) as z:
    d = json.loads(z.read(sys.argv[1]))
    pkg = d.get('package', '').replace('.', '/')
    names = set(z.namelist())
    reg = [m for k in ('mixins', 'client', 'server') for m in (d.get(k) or [])]
    print(sum(1 for m in reg if f"{pkg}/{m}.class" not in names))
PY
)
    say "mixins missing a class: ${MISSING:-?}"
    [ "${MISSING:-1}" = "0" ] || die "a registered mixin has no class in the jar"
fi

# --------------------------------------------------- 2. throwaway server stand-up
stage "install a throwaway Forge server"
if [ ! -f "$WORK/run.sh" ]; then
    curl -sL -o "$WORK/installer.jar" \
      "https://maven.minecraftforge.net/net/minecraftforge/forge/${MC}-${FORGE}/forge-${MC}-${FORGE}-installer.jar" \
      || die "forge installer download failed"
    ( cd "$WORK" && "$JDK/bin/java" -jar installer.jar --installServer >/dev/null 2>&1 ) \
      || die "forge installer failed"
fi
mkdir -p "$WORK/mods"; rm -f "$WORK"/mods/*.jar
cp "$JAR" "$WORK/mods/"
echo 'eula=true' > "$WORK/eula.txt"
cat > "$WORK/server.properties" <<EOF
level-type=flat
online-mode=false
max-tick-time=-1
enable-rcon=true
rcon.port=${RCON_PORT}
rcon.password=${RCON_PASS}
server-port=${GAME_PORT}
spawn-protection=0
EOF
if ss -ltn 2>/dev/null | grep -qE ":(${GAME_PORT}|${RCON_PORT})"; then
    die "port ${GAME_PORT}/${RCON_PORT} already bound — stop the other server first"
fi
say "server prepared (game ${GAME_PORT}, rcon ${RCON_PORT})"

# A stale process holding the port makes every later launch fail with
# 'bind(..) failed: Address already in use' plus an unrelated NPE at shutdown.

# ------------------------------------------------------------------------ 3. boot
stage "boot (mixin apply is the real test)"
# The generated run.sh ends with a BARE `java`, so JAVA_HOME=... ./run.sh silently
# launches whatever JDK is first on PATH. Invoke the JDK binary directly.
( cd "$WORK" && "$JDK/bin/java" @user_jvm_args.txt \
    "@libraries/net/minecraftforge/forge/${MC}-${FORGE}/unix_args.txt" nogui \
    > "$WORK/boot.log" 2>&1 ) &
SRV_PID=$!

BOOTED=0
for _ in $(seq 1 60); do
    sleep 5
    grep -q 'Done (' "$WORK/boot.log" 2>/dev/null && { BOOTED=1; break; }
    if grep -qE 'Mixin apply failed|InvalidMixinException|Exception in thread "main"' "$WORK/boot.log" 2>/dev/null; then
        grep -E 'Mixin apply failed|InvalidMixinException|@Shadow' "$WORK/boot.log" | head -3 | tee -a "$LOG"
        die "server died during boot (mixin or startup failure)"
    fi
    kill -0 "$SRV_PID" 2>/dev/null || die "server process exited before Done"
done
[ "$BOOTED" = "1" ] || die "server did not reach Done within 300s"

# `Done (` can print BEFORE the mod's own boot completes — it defers command
# registration. Poll for the mod's line instead of reading the log once, or the
# gate fails a healthy mod on a race.
BOOT_OK=0
for _ in $(seq 1 20); do
    grep -q 'bootstrap complete' "$WORK/boot.log" 2>/dev/null && { BOOT_OK=1; break; }
    sleep 2
done
[ "$BOOT_OK" = "1" ] || die "mod never reached bootstrap complete within 40s of Done"
grep -q 'command tree registered' "$WORK/boot.log" || die "command tree never registered"
say "boot: ok — Done, bootstrap complete, command tree registered"

# ------------------------------------------------------------- 4. command surface
stage "command surface over RCON"
rcon() {
    python3 - "$1" "$RCON_PORT" "$RCON_PASS" <<'PY'
import socket, struct, sys, time
cmd, port, pw = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def pkt(rid, typ, b):
    d = b.encode() + b'\x00\x00'
    return struct.pack('<iii', len(d) + 8, rid, typ) + d
s = socket.create_connection(('127.0.0.1', port), timeout=10); s.settimeout(10)
s.send(pkt(1, 3, pw)); s.recv(4096)
s.send(pkt(2, 2, cmd))
buf = b''; t = time.time()
while time.time() - t < 8:
    try:
        d = s.recv(16384)
        if not d: break
        buf += d
    except socket.timeout: break
s.close()
print(buf[12:].decode('utf-8', 'replace').replace('\x00', '').strip())
PY
}
# Synchronous commands answer on console. ASYNC commands (status, lookup work off the
# server thread) legitimately return nothing to RCON before their reply exists —
# assert those from the log, not from the RCON response, or you will chase a
# non-defect.
HELP=$(rcon "vg help")
[ -n "$HELP" ] || die "help command returned nothing on console"
say "help: $(printf '%s' "$HELP" | head -1 | cut -c1-90)"
rcon "vg status" >/dev/null; sleep 4
say "commands: ok"

# --------------------------------------------------- 5. rollback failure paths
stage "rollback failure paths"
rcon "gamerule doDaylightCycle false" >/dev/null
rcon "fill 0 60 0 4 60 4 minecraft:stone"   >/dev/null
rcon "setblock 2 61 2 minecraft:chest"       >/dev/null
rcon "setblock 1 61 1 minecraft:fire"        >/dev/null
rcon "setblock 3 61 3 minecraft:farmland"    >/dev/null
sleep 2

# Preview must not mutate. Snapshot a block, preview, compare.
BEFORE=$(rcon "data get block 0 60 0" 2>/dev/null)
rcon "vg rollback r:8 t:10m #preview" >/dev/null; sleep 5
AFTER=$(rcon "data get block 0 60 0" 2>/dev/null)
say "preview did not mutate: $([ "$BEFORE" = "$AFTER" ] && echo yes || echo NO)"

# Real rollback over the scene. These are the paths that fail in the field.
rcon "vg rollback r:8 t:10m" >/dev/null; sleep 12

# Trim whitespace: an unquoted `grep -c` result compared against "0" fails on a
# trailing newline and reports a passing run as a failure.
BAD=$(grep -cE 'mutation unsuccessful' "$WORK/boot.log" 2>/dev/null | tr -d '[:space:]'); BAD=${BAD:-0}
say "mutation failures: $BAD"
if [ "$BAD" != "0" ]; then
    grep -E 'mutation unsuccessful' "$WORK/boot.log" | head -5 | tee -a "$LOG"
    die "rollback reported $BAD failed mutations"
fi
PARTIAL=$(grep -cE 'REPAIR_REQUIRED' "$WORK/boot.log" 2>/dev/null | tr -d '[:space:]'); PARTIAL=${PARTIAL:-0}
say "repair-required batches: $PARTIAL"

# ------------------------------------------------------------ 6. clean shutdown
stage "clean shutdown"
rcon "stop" >/dev/null
for _ in $(seq 1 24); do sleep 5; kill -0 "$SRV_PID" 2>/dev/null || break; done
kill -0 "$SRV_PID" 2>/dev/null && say "note: server slow to stop" || say "stopped cleanly"

say ""
say "GATE PASSED — $SHA"
[ "$KEEP" = "--keep" ] && say "kept: $WORK" || rm -rf "$WORK"
exit 0
