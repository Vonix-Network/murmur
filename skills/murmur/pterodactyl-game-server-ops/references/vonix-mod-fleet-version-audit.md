# Vonix mod fleet version audit

Use this when WeedMeister asks whether servers are "fully updated" for Vonix mods, without authorizing deployment. This is a read-only audit: do not upload, delete, restart, or run player-affecting commands.

## Scope

- Always exclude Cobblemon Journeys (`fd02e4d8`) unless explicitly authorized.
- Include both panels (`pterodactyl` + `pterodactyl2`) via the fleet tooling; do not assume panel1 only.
- Treat "Vonix mods" as the Vonix-owned/forked jars actually present on each server, commonly:
  - `vonixguardian`
  - `vonix_server_utilities`
  - `viscord`
  - `LuckPerms-*+vonix.*`
  - server-specific Vonix forks such as `isleofberk-*`
  - optional forked utility mods such as `packanalytics-*`

## Fast live survey

Prefer one compact survey call rather than per-server `/mods` listings:

```bash
python3 /root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/fleet_survey.py --json \
  --filter vonix --filter viscord --filter deadlockfix --filter dragonguard --filter packanalytics \
  > /tmp/vonix_fleet_survey.json
```

Then summarize only the matching jar names per server; avoid dumping `_other` unless investigating a server-specific fork name that the filters missed. `fleet_survey.py` already skips Cobblemon Journeys through `EXCLUDED_SERVER_IDS`, but verify if you use a custom script.

For state/MC/loader context without changing player state, run:

```bash
python3 /root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/ptero_fleet.py --json --skip fd02e4d8 --no-players
```

Use `--no-players` for pure read-only version audits; player counts are only needed before mutations/restarts.

## Determine latest versions

Do not trust stale `RELEASE-*` directories. Compare against git HEAD/tags or `gradle.properties` in the live repos:

```bash
# Examples of version sources
/root/DEV/VonixGuardian/gradle.properties                         # mod_version
/root/DEV/Vonix-Server-Utilities-Architechtury/*/gradle.properties # mod_version per MC cell
/root/DEV/Viscord-Architectury/*/gradle.properties                 # mod_version per MC cell
/root/DEV/IsleOfBerk-Vonix/gradle.properties                       # mod_version
/root/DEV/workbench/PackAnalytics/gradle.properties                # mod.version
```

Also verify local repos are synced with their remotes before declaring a version "latest":

```bash
git -C /root/DEV/<repo> rev-parse HEAD
git -C /root/DEV/<repo> ls-remote <remote-url> <branch-or-tag>
git -C /root/DEV/<repo> tag --sort=-v:refname | head
```

## Interpretation patterns

- A server is not fully updated if any present Vonix-owned jar is below the current latest compatible version for that MC/loader.
- Duplicate jars count as an issue even if the latest jar is present (e.g. `viscord-4.2.2` alongside `viscord-4.2.0`), because the old jar may still be loaded or cause conflicts.
- If a jar file omits the `mc<version>` segment (e.g. `vonix_server_utilities-forge-1.6.0.jar`), infer MC/loader from the server context but still compare the mod version suffix.
- For forked utility mods with unclear local tags (e.g. PackAnalytics), report observed versions separately unless you have a synced tag/release source proving the latest.

## Final-answer shape

Be concise. The user usually wants pass/fail and blockers, not the full audit log:

1. Start with **Verdict: Yes/No**.
2. Name the global blocker first if one exists (e.g. "VSU latest is 1.6.1; every checked server is still 1.6.0").
3. Provide a small per-server table with only stale/duplicate findings and OK notes for major jars.
4. State that no changes/restarts were made.
