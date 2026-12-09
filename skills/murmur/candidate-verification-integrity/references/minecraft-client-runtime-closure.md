# Minecraft client runtime closure

Use this reference for exact packaged Forge/Minecraft client verification when a candidate is tested with third-party Mixins or multiple mapping domains.

## Evidence levels

Keep these gates separate:

1. **Artifact identity** — the staged mod JAR is the exact pinned artifact; record path, size, SHA-256, and the complete staged mod inventory.
2. **Loader/Mixin reachability** — Forge/ModLauncher discovers the candidate and reaches Mixin preparation/application. This can prove that a repaired conflict is no longer encountered, but it is not a client boot.
3. **Client initialization** — the actual client main path reaches Minecraft client initialization and graphics/LWJGL/GLFW setup under the required Java and loader lane.
4. **User-path/runtime health** — the client reaches the requested screen or disposable world/user path and shuts down cleanly.

A pass at a lower level must never be promoted to a higher level. If the process fails in an unrelated third-party Mixin before client initialization, report the candidate conflict gate separately from the client-runtime blocker.

## Mapping and launch-domain discipline

ForgeGradle userdev/client runs and production/SRG-style launches are different runtime domains. Before classifying a failure, record:

- launch target (`forgeclientuserdev` versus `forgeclient`);
- exact Minecraft/Forge JAR path actually supplied through both the launcher classpath and any `legacyClassPath.file`;
- mapping/refmap mode and remapping file;
- Java executable/version from the authoritative runtime log;
- working directory and staged `mods/` path.

If a third-party refmap or Mixin is SRG-targeted but the harness supplies an official-mapped userdev artifact, an unrelated `@Shadow`/target-name failure is a harness-domain blocker until a production-style client launch proves otherwise. Do not silently treat it as a candidate defect or “repair” the third-party JAR.

## Third-party failure boundary

When the log identifies a third-party Mixin/config as the fatal target:

- verify that the candidate’s own conflict signature is absent or present independently;
- preserve the exact third-party error and artifact identity;
- do not remove arbitrary third-party Mixins, change their priorities, or edit the dependency JAR merely to make the harness continue;
- a test-only altered dependency may isolate a hypothesis, but it cannot satisfy default-packaged acceptance and must be reported as non-authoritative;
- use the dependency’s documented compatibility configuration only when that configuration is part of the declared test/user scenario, and record the changed configuration explicitly.

## Java and disposable-wrapper closure

Force the required JDK explicitly for both the wrapper and child process: set `JAVA_HOME` and prepend the matching JDK `bin` directory to `PATH`. Read the Java version from the runtime log; do not infer it from the shell environment or wrapper intent.

A runtime wrapper must record the child PID, wait for the authoritative readiness/Done marker, request a clean stop, and verify that the child exited. If the wrapper itself exits nonzero while the child log shows readiness, inspect the wrapper cleanup path and process state before classifying the runtime. Never report success while a disposable child remains running.

## Acceptance disposition

For a required exact client gate, return `BLOCKED` when any of the following is missing:

- exact packaged artifact identity;
- correct mapping/launch domain;
- actual client initialization evidence;
- required user-path evidence or clean shutdown.

A clean server boot, Mixin preparation, source presence, or absence of one named exception is useful evidence, but none independently closes the exact client acceptance gate.
