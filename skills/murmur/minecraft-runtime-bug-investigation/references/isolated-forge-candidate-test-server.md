# Isolated Forge candidate test server

Use when the owner wants a **joinable test IP for an accepted Forge candidate** and the live product loader/version does not match.

## Identity split

Pin two identities separately:

1. **Candidate** — Minecraft, Forge, Java, artifact path, SHA-256.
2. **Named live product** — HTTYD / Wings of Berk / Isle of Berk / panel server ID.

IF those identities disagree on Minecraft or loader, THEN do not inject the candidate into the live product. Isolated host only.

Verified 2026-08-16 mismatch:

- Live `Wings of Berk` (`9d78d4e1`): Minecraft **1.21.1 NeoForge**, existing `c2me-neoforge-mc1.21.1-*`.
- Accepted C2ME port: Minecraft **1.18.2 Forge 40.3.11**, Java 17, `threaded-horizons-mc1.18.2-0.1.0-alpha.1.jar` SHA-256 `5b3bf4383be9fc5f5dde7ba997802a3512dd14226170157d268b9effcc169e1a`.

## Target order

1. Isolated dedicated server on this host: new directory, unused port, fresh world.
2. New Pterodactyl server only if a create/allocation effector and approved application credential already exist.
3. Never overwrite a live HTTYD world to host the test.

IF Pterodactyl tools are client-only and no application provisioning key is configured, THEN report `BLOCKED:effector` for panel creation.

## Isolated host gates

Reuse a same-MC/loader dedicated-server scaffold (`libraries/`, `unix_args.txt`, `run.sh`). Do **not** copy old `world/`, `logs/`, or `crash-reports/`.

Before reporting a join IP:

1. Staged mods JAR SHA-256 matches the accepted pin.
2. Launch uses the matching Java binary (1.18–1.20 → Java 17). PATH `java` is not proof.
3. Fresh `server.properties`: unused port, `online-mode=true`, `enforce-secure-profile=true`, `allow-flight=true`, `max-tick-time>=180000`.
4. Open only that TCP port in ufw with an explicit comment.
5. Verify process alive, `ss` `*:PORT` LISTEN, this-run `Done (`, and a public status handshake against the host public IP returning the expected version.

Do not report a different product's panel allocation as the test endpoint.

## What not to claim

- `Done (` is readiness, not player-path or performance proof.
- First-boot `Can't keep up!` during spawn warmup is not a crash.
- Handshake with 0 players is not TPS/chunk-gen acceptance.
- Isolated success does not authorize production deploy or pack injection.

## 1.18.2 Forge launch that worked

```text
/usr/lib/jvm/java-17-openjdk-amd64/bin/java @user_jvm_args.txt @libraries/net/minecraftforge/forge/1.18.2-40.3.11/unix_args.txt nogui
```

Public status handshake protocol for 1.18.2 is **758**. Leave the JVM as a true background daemon and poll logs for `Done (` instead of waiting for process exit.
