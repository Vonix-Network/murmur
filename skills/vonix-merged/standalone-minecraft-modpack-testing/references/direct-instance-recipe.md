# Direct-instance recipe

Use a unique root and port for every run; substitute only pinned values.

```bash
RUN_ROOT=/tmp/mc-direct-test-<run-id>
PACK=/path/to/pinned-server-pack.zip
VG=/path/to/pinned-vonixguardian.jar
PORT=<unused-local-port>
mkdir -p "$RUN_ROOT"
unzip -q "$PACK" -d "$RUN_ROOT"
cp -- "$VG" "$RUN_ROOT/mods/"
```

Record source and artifact identity before launch:

```bash
sha256sum "$PACK" "$VG"
unzip -p "$VG" fabric.mod.json > "$RUN_ROOT/vonixguardian-fabric.mod.json" 2>/dev/null || true
```

Inspect the extracted metadata with a JSON tool or a bounded script; verify the ID, version, environment, dependency ranges, Minecraft version, and Java requirement before proceeding.

Configure only disposable state. Preserve the pack's launcher contract and change only test values needed to isolate it:

```bash
printf 'eula=true\n' > "$RUN_ROOT/eula.txt"
printf 'server-port=%s\nlevel-name=world_direct_test\nonline-mode=false\nenforce-secure-profile=false\nmotd=Vonix direct test\nmax-players=1\n' "$PORT" > "$RUN_ROOT/server.properties"
printf '%s\n' '-Xms2G' '-Xmx6G' '-XX:+UseG1GC' > "$RUN_ROOT/user_jvm_args.txt"
mkdir -p "$RUN_ROOT/logs"
```

Launch with the pack's own server script or exact launcher arguments from its manifest. Do not invent a loader command. Capture output:

```bash
cd "$RUN_ROOT"
setsid bash ./startserver.sh 2>&1 | tee logs/direct-instance.log &
LAUNCHER_PID=$!
printf '%s\n' "$LAUNCHER_PID" > launcher.pid
```

If the pack has no script, resolve the exact Fabric/Forge/NeoForge launcher contract from its files before starting; do not guess a `server.jar` or `unix_args` path.

Readiness and failure checks must be based on the intended loader's log format. Typical signals are `Done (` or `For help, type`; fatal signals include `Crash report`, `Exception in thread`, `FATAL`, and an immediate process exit. Also require the VonixGuardian-specific load/online/bootstrap lines for the tested release.

After the test:

```bash
kill -TERM "$(cat "$RUN_ROOT/launcher.pid")" 2>/dev/null || true
sleep 2
pgrep -af -- "$(basename "$RUN_ROOT")|$RUN_ROOT" || true
ss -ltn "sport = :$PORT" || true
du -sh "$RUN_ROOT"
rm -rf -- "$RUN_ROOT"
test ! -e "$RUN_ROOT"
df -h /tmp
```

If the launcher spawns a child Java process, identify it by parent/command line before signaling; never use a broad `pkill -f java`. If the root, PID, or listener is ambiguous, do not remove it.
