# Live isolated Hermes profile activation and read-back

Use this recipe when a public Discord Hermes/Venix-like bot must receive an already-accepted training/config update live.

## Contract

- Treat live activation as R3: it changes a production service and user-visible behavior.
- Source acceptance is not live installation. Prove the chain:
  `source -> staged/shared pack -> isolated HERMES_HOME -> restarted unit -> platform connection -> independent verification`.
- Keep the target narrow. Identify the actual service and profile from systemd metadata; never assume the root/admin gateway is the target.
- Do not read, print, or transmit `.env`, tokens, API keys, HMAC values, raw message bodies, private transcripts, or secret-bearing URLs.
- A verification result never authorizes a separate effect such as Minecraft server mutation, publishing, billing, credential changes, or Discord messaging.

## Evidence-first activation sequence

1. **Pin the target and scope.** Record the target unit, profile home, source bridge, intended files, and explicit live authority in a non-secret preflight note.
2. **Discover the live unit.** Use `systemctl list-units` and `systemctl show` to confirm `ExecStart`, `--profile`, `WorkingDirectory`, `MainPID`, and active state. Do not rely on a service name remembered from another deployment.
3. **Back up before writes.** Archive the profile files that will be replaced and separately back up config before a display/config edit. Preserve unrelated state and concurrent work.
4. **Refresh the source bridge first.** If training is generated from a shared-learning source, synchronize that source before installing the target profile. Capture the source manifest hash and safe count metadata.
5. **Install into the isolated profile.** Use the project’s installer/provisioner. Read back the installed manifest and inventory. Do not equate a successful installer exit with a healthy gateway.
6. **Validate before restart.** Require every managed inventory path to exist, canonical skill frontmatter to pass, the required class tracks to be present, `SOUL.md` to contain the load order/authority rules, and a context-threat scan to be clean.
7. **Apply only explicitly requested runtime presentation changes.** For Discord reasoning summaries, use Hermes’s per-platform resolver keys (`display.platforms.discord.show_reasoning` and, when requested, `reasoning_style: subtext`). Prove the effective resolver output; a YAML key merely existing is insufficient. Do not silently change model effort, providers, or other platforms.
8. **Restart only the scoped unit.** If the current terminal is inside the gateway, a direct `systemctl restart` may be blocked by the self-affecting command guard. Use an authored one-shot local/external shell script containing only the scoped restart and read-back checks; then verify the new PID and `ExecMainStartTimestamp`.
9. **Prove the user path.** Require a fresh platform-connected event after the restart (for Discord, the bot connected/ready event), current `active/running`, and no post-boundary startup/fatal/traceback/error-severity signals. Service-active alone is not user-path health.
10. **Independent gate.** Have a separate read-only verifier check the current bytes/state, not the parent’s report. If an unmanaged extra file appeared concurrently, preserve it, classify it, and rerun the gate against the current tree rather than using stale counts.

## Count and inventory reconciliation

Installers commonly maintain a managed inventory that excludes profile-local skills created by another session. Compare three sets separately:

- managed inventory declared count
- managed inventory paths present
- all actual `SKILL.md` files

An extra valid skill is not a reason to delete or overwrite it. Report it as unmanaged/concurrent, validate it independently, and avoid claiming `inventory count == filesystem count` unless the sets truly match.

## Verification record

The final report should include:

- target unit, profile home, new PID, restart count, and start timestamp
- effective per-platform setting(s), not raw secret-bearing config
- managed inventory and actual validated skill counts
- source/installed manifest comparison and safe digest
- threat-scan result and required SOUL markers
- fresh platform connection evidence and post-restart error classification
- backup path(s)
- the independent verifier verdict
- whether an end-user message was actually sent; never imply one from a connection log

The parent `SKILL.md` points here from its live isolated-profile activation section. Keep deployment-specific paths and timestamps in the session evidence record, not in this reusable class-level recipe.
