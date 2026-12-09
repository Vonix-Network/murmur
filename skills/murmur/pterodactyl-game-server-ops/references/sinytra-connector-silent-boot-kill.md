# Sinytra Connector + new mod = silent boot kill (no crash report)

A failure mode that **does not produce a crash report** and **does not show a JVM dump**. Catches you off-guard because the deployed mod boots fine in isolation tests.

## Symptom signature

- Server boots, log progresses normally up through Forge mod discovery + JarInJar resolution.
- Log shows the new mod loaded, sqlite-jdbc / sub-jars unpacked, JarJar dependency resolution complete.
- Sinytra Connector starts its module-layer rewrite hacks (`org.sinytra.connector.service.hacks.ModuleLayerMigrator`).
- Log truncates after `Successfully made module <NAME> transformable` — typically 10–30 lines into the Connector load phase.
- JVM dies silently within ~10 seconds. `current_state` flips to `offline`.
- **No `crash-reports/crash-*.txt` created.** Most recent crash file in the directory is days/weeks old.
- **No FML error message** in the log tail.
- Wings shows offline → ptero-monitor classifies as `phantom` → auto-restart loop until you intervene.

## When to suspect this

Any time you've added a new mod to a Forge server and observe:
1. The boot log truncates mid-Sinytra Connector phase.
2. The crash-reports directory has no new file from the boot attempt.
3. The exact same server boots clean after removing your mod from `/mods`.

If all three are true, this is the failure mode. Do not waste time grepping for stack traces — there are none.

## Why this happens (hypothesis, not confirmed root cause)

Sinytra Connector aggressively rewrites the JPMS module graph at boot to translate Fabric mod metadata into Forge's module layer. Mods that themselves introduce new JPMS-visible packages (via `jarJar`-nested JDBC drivers, slf4j-api, kotlin runtime, etc.) can race with Connector's layer rewriter. The JVM hits a JPMS resolution exception during layer construction, but the exception is thrown so early in the boot lifecycle that the crash-report writer hasn't been initialised yet — the JVM exits with no dump. Wings sees the process disappear and marks the server offline.

A simple "this jar boots in 8 isolation tests" matrix will NEVER catch this, because the Connector load phase + the prod modpack's exact mix of JarJar-nested libraries is what triggers the layer-rewriter conflict.

## The canonical example (2026-06-29)

**VonixGuardian v1.0.0** (`vonixguardian-forge-1.20.1-1.0.0.jar`, ~14 MB):
- Built clean against MC 1.20.1 Forge.
- Internal jar fixture: 8 jars × 8 boot tests, all green, including 1.20.1 Forge in isolation.
- Deployed to **Linggango** (1.20.1 Forge, Sinytra Connector beta.47) and **Otherworld** (1.20.1 Forge, Sinytra Connector beta.46).
- Both servers: log truncates at `[org.sinytra.connector.service.hacks.ModuleLayerMigrator/]: Successfully made module authlib transformable` then JVM exits silently. No crash report. Boot loops on every wings auto-restart.
- The 4 player-facing servers that were going to receive VG (Berk, Protocol Zero, SB4, Sunlit) were caught BEFORE their countdown fired and the jars removed pre-restart — zero player impact.

**The fix in that session: remove the jar.** No client-side workaround — VG needs a Connector-compatible build or a hard "do not install on a server running Sinytra Connector" line in its README. The root cause investigation is deferred to a forge-mod-maintenance-fork session.

## Diagnostic shortcut

When you see this signature:

```bash
# 1. Confirm log truncates mid-Connector phase
# Pull /logs/latest.log via the signed-download URL fallback (it's usually big)
# Look for last line containing 'org.sinytra.connector' — if it's a ModuleLayerMigrator
# success line and nothing follows, you're in this failure mode.

# 2. Confirm no new crash report
# mcp_pterodactyl_list_files directory=/crash-reports
# Sort by modified_at. If newest is days old AND server tried to boot in the last 5 min,
# the JVM died before the crash-writer could fire.

# 3. Diff the /mods listing
# Was your new jar the only addition since the last clean boot? Remove it, retry boot,
# confirm clean boot. That's your proof.
```

## Prevention

The skill's `Pre-deployment test server` section is the prevention. Mirror prod's `/mods` + `/config` to a parity test server BEFORE shipping any new mod to production. The mirror script is `scripts/mirror_prod.py`. The full recipe is in the SKILL.md "Pre-deployment test server" section.

**Specifically for Sinytra Connector environments:** parity-test on a server that includes Connector + every JarJar-bundling mod from prod. Isolation testing is necessary but not sufficient. The list of mods to mirror is at minimum:
- The Connector jar from prod's `/mods` (exact version match)
- Every mod from prod that does its own JarJar nesting (look for mods >5 MB; they usually bundle deps)
- Your new mod

If the parity-mirror boot fails the same way, you have your reproduction. Iterate the fix offline; never iterate on prod with players.

## Related references

- `references/forge-crash-triage.md` — stack-trace driven crashes (with crash reports). Different failure class. Use that when there IS a crash report.
- `references/neoforge-test-server-standup.md` — NeoForge 1.21.1 test server recipe. Same principles, different installer Maven.
- `scripts/mirror_prod.py` — recursive parallel mirror of any remote dir via signed download URLs. Use this to build the parity test server.

## See also

- `forge-mod-maintenance-fork` skill — when the diagnosis points at "your mod is incompatible with Connector," that's the workflow for forking, patching, rebuilding, and shipping a fix.
