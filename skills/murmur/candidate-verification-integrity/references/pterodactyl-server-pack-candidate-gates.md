# Pterodactyl server-pack candidate gates

Use this reference for operator-supplied Minecraft server-pack updates that must boot-test before a production upload.

## Candidate packet

Record, before review:

- source archive path, byte size, SHA-256, and ZIP integrity;
- exact pack root and complete recursive file manifest;
- Forge/Minecraft/Java launch identity from the archive and launch script;
- exact injected production component JAR names, byte sizes, SHA-256 values, and Forge metadata;
- isolated `server.properties` port/world values;
- boot log and structured boot evidence paths;
- production effect state: upload, restart, backup, world mutation, and local cleanup all explicitly performed/not performed.

## Required runtime gates

Require fresh packaged-runtime evidence for:

- Forge/Minecraft launch and `Done (...)` readiness;
- VonixGuardian loading, `online`, command registration, and bootstrap completion;
- Vonix Server Utilities identity/load;
- LuckPerms version and `Successfully enabled`;
- Viscord `init` completion;
- no crash report or fatal termination.

A source archive, JAR presence, worker report, process exit code, or generic loaded-mod count is not runtime acceptance.

## Java mismatch gate

If the pack documentation requires Java 17 and the observed boot uses Java 21, keep the candidate `OPERATOR_ACTION_REQUIRED` unless independent evidence proves compatibility for this exact pack and launch path. The successful boot may be recorded as evidence, but it does not silently close the JDK gate.

## Client-dist noise

A Create/Forge RuntimeDistCleaner client-class exception may be treated as nonfatal only when the exact log shows:

1. `Done (...)` occurred first;
2. no crash report or fatal termination followed;
3. the exception is bounded/one-shot rather than recurring;
4. it matches the known dedicated-server client-dist failure shape.

Do not use this rule to dismiss a pre-`Done` exception, a repeated runtime failure, or a crash hidden by a clean wrapper exit.

## Manifest freshness

Reports generated inside the candidate root change its path inventory. Either finalize them before hashing and pinning, or explicitly exclude them under a documented manifest recipe. If a verifier finds an extra report/manifest or any hash/path drift, the prior verdict is stale and a successor pin is mandatory.

## Grok advisory route

When the owner requests Grok 4.5, prefer the approved Routera OpenAI route with exact model `xai/grok-4.5` for non-sensitive advisory review. Verify HTTP success, returned model identity, complete structured output, candidate pin, and effect withholding. Grok evidence can classify a Java mismatch or explain a post-`Done` warning, but it cannot replace an exact locked Sol gate where policy requires Sol.
