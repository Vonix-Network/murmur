# Residual Scaffold and Bridge Gates

Use these gates when a NeoForge candidate was previously proven only by a minimal compile or has parallel pending/ported source trees.

## Source activation

1. Identify the actual compiled source set from `build.gradle` before editing.
2. Compare `src/main/java` with any retained `src/ported/java` tree by relative path.
3. If both trees are intentionally retained, apply behavior changes to the compiled tree first and either mirror the pending tree or explicitly record why it remains pending.
4. After editing, scan every source tree and processed output for the removed scaffold class, placeholder messages, `@Mod` annotations, and stale comments.

## Sole-entrypoint gate

- Search all compiled Java sources for `@Mod` and confirm exactly one NeoForge entrypoint.
- Inspect the main JAR and assert the real entrypoint class is present and the scaffold class is absent.
- Do not treat metadata alone as proof of entrypoint selection; NeoForge may discover duplicate annotated classes.

## Accessory command gate

- Reuse the existing reflection/capability bridge rather than adding a direct hard dependency on an optional accessory API.
- Resolve the complete accessory inventory, including empty slots, and retain handler references for the GUI lifetime.
- Open a real menu backed by a container; mirror writes to the underlying handler and report success only when the menu opens.
- If the optional API is absent, the inventory is empty, or the handler is read-only, send a specific functional status message and return failure. Never emit a "not fully mapped" scaffold message.
- A compatibility provider that cannot exist on the target may remain an explicit `Optional.empty()` no-op only when the source comments document the removed platform/API and the active providers cover the supported modern paths.

## Build evidence

Run a clean compile and jar after the final edit, not before. Record the exact Gradle executable/cwd/exit status. Inspect the final JAR for the real entrypoint, bridge/helper classes, metadata, mixins, and absence of the scaffold class. Compute the hash only after this final build; earlier hashes are stale evidence.
