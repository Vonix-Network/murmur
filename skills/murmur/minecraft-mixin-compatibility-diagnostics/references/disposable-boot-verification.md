# Proving a mixin applies: disposable boot verification

Requirement this serves: *"Compile success proves nothing about mixin application."*
A mixin that cannot bind its shadow or target compiles, packages, and passes every
source gate, then aborts boot on a real server. This file is the concrete recipe.

## Do not hand-roll it — the loader ships an installer

A disposable server of the exact loader/MC lane is one command pair away. No
modpack, no client.

```bash
D=/tmp/vgboot; rm -rf "$D"; mkdir -p "$D/mods"; cd "$D"

# Installer coordinates come from the loader, not from memory.
curl -sL -o forge-installer.jar \
  "https://maven.minecraftforge.net/net/minecraftforge/forge/<MC>-<FORGE>/forge-<MC>-<FORGE>-installer.jar"
java -jar forge-installer.jar --installServer

echo 'eula=true' > eula.txt
printf 'level-type=flat\nonline-mode=false\nmax-tick-time=-1\n' > server.properties
cp <candidate>.jar mods/
```

Use `--installServer` (not `--installClient`) so no graphics stack is involved.
`level-type=flat` and `max-tick-time=-1` keep the boot short and stop a slow world
from being mistaken for a hang.

## The trap: the generated `run.sh` ignores `JAVA_HOME`

`run.sh` ends with a **bare** `java`:

```sh
java @user_jvm_args.txt @libraries/net/minecraftforge/forge/<MC>-<FORGE>/unix_args.txt "$@"
```

A bare `java` resolves from `PATH`, so `JAVA_HOME=/path/to/jdk17 ./run.sh` silently
launches whatever JDK happens to be first on `PATH`. On a host where a newer JDK
dominates, that produces a wall of

```
Error loading class: java/lang/invoke/MethodHandles$Lookup
  (IllegalArgumentException: Unsupported class file major version 69)
...
Caused by: ClassMetadataNotFoundException: java.lang.Integer
```

which reads exactly like a broken mixin and is **not one** — it is the wrong JVM
reading its own class library. Two tells that separate it from a real mixin defect:

- the failing class is a JDK class (`java/lang/...`, `java.lang.Integer`), never a
  Minecraft or mod class;
- the `ModLauncher ... starting: java version` line names the wrong JVM.

Invoke the JDK binary directly instead — never `JAVA_HOME=... ./run.sh`:

```bash
/usr/lib/jvm/java-<N>-openjdk-amd64/bin/java \
  @user_jvm_args.txt \
  @libraries/net/minecraftforge/forge/<MC>-<FORGE>/unix_args.txt \
  nogui > boot.log 2>&1
```

Reach for an explicit path even when the version looks correct; it removes a whole
class of "is this the mixin or the JVM" ambiguity from the read.

## Pass/fail criteria

Read the log, not the exit code alone. A pass needs **all** of:

| Signal | Meaning |
|---|---|
| `ModLauncher ... starting: java version <expected>` | correct JVM confirmed |
| the mod's own boot line (e.g. `Booting <Mod> v<ver>`) | the mod initialised, not just loaded |
| `Done (<n>s)!` | server reached readiness |
| zero `MixinApplyError` / `InvalidMixinException` / `ClassMetadataNotFoundException` | no transform failure |

Do **not** require a `Mixing <Mixin> into <Target>` line — it only appears under
`-Dmixin.debug.verbose=true`, so its absence is normal on a production-config boot.

A grep that answers "did the mixin fail" in one shot:

```bash
grep -cE 'MixinApplyError|InvalidMixinException|ClassMetadataNotFoundException|@Shadow.*was not located' boot.log
# 0 = clean; anything else, read the Caused by: chain
```

## Make the gate's exit status able to fail

A self-check that prints `RESULT=FAIL` but exits 0 is not a gate: any shell or CI step keying on the
exit code reads a failed verification as success. That is the same false pass the guard was written to
remove, sitting inside the guard.

Three traps, all observed:

- **`MinecraftServer.halt(boolean)` is not an exit-code parameter.** Its argument is `waitForServer`,
  and `true` calls `serverThread.join()`. Calling it from the server thread — which is where
  `ServerStartedEvent` fires — joins the thread onto itself and **hangs forever**. The failure path
  deadlocks instead of reporting a failure.
- **`System.exit(1)` can be swallowed by NeoForge's shutdown teardown.** The process was observed
exiting 0 despite the call. Set the status with `Runtime.getRuntime().halt(1)` after `halt(false)`.
- **Flush stdout before `Runtime.halt`.** It skips shutdown hooks, so a buffered log line — the one
  carrying the verdict — is lost.

```java
event.getServer().halt(false);
if (!passed) {
    System.out.flush();                     // halt() skips shutdown hooks
    Runtime.getRuntime().halt(1);
}
```

Then prove **both** branches: run once expecting 0 and once expecting non-zero, and read the shell's
`$?` rather than only grepping the log. A verdict exercised only on its passing branch is untested.

### Forcing the failure branch

Do not force it by removing a required dependency. Deleting the host mod aborts server init with
`Failed to initialize server` **before** `ServerStartedEvent` fires, so the check never runs, the log
carries zero self-check lines, and the process exits with whatever the crash path produced — a result
that looks like evidence and is not. Add a property-gated synthetic failure instead
(`-D<mod>.selfcheck.forceFail=true`) and assert the real not-found path separately in the decision
tests.

### A short boot does not apply every mixin

A mixin whose target class is never loaded stays **armed but unapplied**: the plugin logs
`<Mixin> ENABLED (target ... present)` with no matching `applied` line. A five-second `Done (` proves
nothing about that mixin. Force-load the target (resolve it reflectively) before checking for the
generated member, and report which guard is proven by which run — never present one run's evidence as
covering a guard it could not have touched.

## What compiled-class checks can and cannot prove

`strings`/`javap` on the packaged class proves **what was written into the file** —
that the SRG name and descriptor are present. It cannot prove Mixin **bound** them,
because binding happens at class-load against the runtime's mapping. Use bytecode
inspection to confirm the repair was packaged; use the boot to confirm it works.
Both, in that order, or neither claim is complete.

## Reporting

State the lane you booted (`MC / loader / Java`) and quote the four pass signals.
Say explicitly that other cells were not booted — a clean 1.18.2 Forge boot is not
evidence for a 1.21.1 NeoForge cell, even when the source is shared.
