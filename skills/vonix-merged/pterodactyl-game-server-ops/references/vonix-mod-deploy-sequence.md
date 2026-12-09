# Vonix custom-mod deployment sequence (WeedMeister canonical order)

**Standing rule from WeedMeister (2026-07-02).** Follow this sequence exactly whenever deploying VonixGuardian, DragonGuard, VSU, Viscord, VonixCore, or any other Vonix-authored / Vonix-forked mod jar to prod servers.

The invariant across all four phases: **never touch a server until all requirements from the prior phase are proven met.** Tellraws affect player gameplay and must be optimally spaced. Never begin a deploy until you have tested and confirmed all requested requirements.

## Phase 0 — Local build preference (VPS, not CI)

**WeedMeister's standing preference (2026-07-02):** *"You should have built the jar on this VPS it would have been faster for verifying it and uploading after."*

When you have Vonix mod source in `/root/DEV/<mod>/`, prefer **local `./gradlew build` on this VPS** over `git tag && push && wait for CI`. Local build gives:
- Faster feedback (~30s-2min per module vs. 4+min CI cold-cache rebuild)
- Immediate jar for verification/hashing on the same host that will upload it
- Zero exposure to CI runner drift, upstream mirror flakes, or GH Actions queue

Use CI only when (a) the user asks, (b) you're publishing an actual GH release with signed jars, or (c) you need cross-runner reproducibility for a supply-chain reason. Do NOT reflex-tag-and-let-CI-build; that's the wrong instinct for iterative deploys.

For multi-module Vonix mods (Architectury templates, VG's 8 loader cells) prefer parallel subagent fan-out per `delegating-parallel-builds` skill — one subagent per template/cell — over serial `./gradlew build` at the repo root.

## Phase 1 — Pre-flight staging audit

Before any upload, check whether **other Vonix mods** have pending updates and stage them for the same wave. Rolling one mod at a time when three have new releases costs the players three restarts instead of one.

For each Vonix-authored mod in `/root/DEV/`:

```bash
for mod in /root/DEV/{VonixGuardian,DragonGuard,VSU,Viscord,VonixCore,PheonixRouter,VonAI}; do
    [ -d "$mod" ] || continue
    name=$(basename "$mod")
    cd "$mod"
    # Local version
    local_ver=$(grep -E '^mod_version=|^version\s*=' gradle.properties 2>/dev/null | head -1 | cut -d= -f2)
    # Latest GH release
    remote_ver=$(gh release view --json tagName -q .tagName 2>/dev/null | sed 's/^v//')
    # Currently-deployed on FTB Architects (canonical Forge 1.20.1 reference)
    echo "$name: local=$local_ver, latest_release=$remote_ver"
done
```

Then for each target server, list its current `/mods/` directory and compare against the wave manifest:

```python
from pterolib import discover_panels, api_get
for p in discover_panels():
    if p.name not in ('pterodactyl', 'pterodactyl2'): continue
    data = api_get(p, f'servers/{sid}/files/list', params={'directory': '/mods'})
    for f in data.get('data', []):
        name = f.get('attributes', {}).get('name', '')
        if any(t in name.lower() for t in ['vonix', 'dragonguard', 'viscord', 'vsu']):
            print(f"{sid}: {name}")
```

**Any mismatch** → stage that mod for update in the same wave. Do not proceed to Phase 2 until the wave manifest is agreed with the user.

### Pitfall: untagged local builds already running in prod

Fleet snapshots regularly show mod versions on servers that **do not correspond to any GH release**. Real example (2026-07-02): FTB Architects was running `viscord-forge-4.2.2.jar` while the latest GH release was `v4.2.0` and no `v4.2.2` git tag existed. The 4.2.2 jar was a hand-built local artifact from `/root/DEV/Viscord-Architectury/*-fabric-forge-template/forge/build/libs/` that had been uploaded without a release cut.

**When a deployed version does not match a GH release, do NOT assume it's "wrong":**

1. `find /root/DEV -name "<modid>-*<version>*.jar" 2>/dev/null` — look for the local build source.
2. `cd /root/DEV/<mod> && grep -E "^mod_version" **/gradle.properties` — see if working tree already declares that version.
3. `cd /root/DEV/<mod> && git log --oneline --all -20` — look for a fix/ branch or unpushed commits that produced the build.
4. Ask the user before either bumping past it (destructive) or rolling back (also destructive).

The correct path is usually: commit the working tree → tag the version that's already in prod → cut a proper GH release → then roll the same jar (now with a signed release + SHA256SUMS artifact) to the rest of the fleet. This gets git/GH aligned with reality instead of forcing reality to match git.

Similarly, before deploying VG 1.2.0-numbered artifacts, we discovered the FTBAE 1.2.0 was an intermediate wave-4 build (not the wave-5-integrated tree). Bumping to `1.2.1` was the right call to preserve version integrity: never overwrite a shipped version number with different bytes, even privately.

## Phase 2 — Jar upload + conflict removal

For every target server, before any restart-affecting action:

1. **Upload the new jar** to `/mods/` via `pterolib.upload_file` (or `fleet_deploy.py`).
2. **Delete every old version of the SAME mod** — the fleet_deploy `stem` mechanism handles this; verify no `-1.2.0`, `-1.1.8`, etc. of the same mod remain alongside the new jar. Multiple versions of the same mod are the #1 cause of `ResolutionException` / `Failed to boot`.
3. **Do not restart yet.** Uploaded jars are inert until the JVM restarts.

`fleet_deploy.py` handles both upload + old-jar sweep atomically per server — prefer it over hand-scripted sequences.

### Pitfall: `default_delete_pattern` regex must match ALL jar naming shapes

`fleet_deploy.py`'s `default_delete_pattern(stem)` regex is what decides which existing jars get swept. Historical mistake (2026-07-02): the regex was `^{stem}-(forge|neoforge|fabric)(?:-mc[\d.]+)?-[\d.]+.jar$`, which required either a bare version (`vg-forge-1.2.1.jar`) or an mc-PREFIXED version (`vg-forge-mc1.20.1-1.2.1.jar`), but NOT the extremely common shape `vg-forge-1.20.1-1.2.1.jar` (bare MC version, no `mc` prefix). Result: dry-run showed `to_delete=0` even when a legit-old jar existed, so the sweep silently no-op'd and the target server ended up with two versions side-by-side.

The correct regex covers three MC-segment shapes:

```python
loader = r"(?:forge|neoforge|fabric)"
mc_seg = r"(?:-(?:mc)?\d+\.\d+(?:\.\d+)?)?"   # bare 1.20.1 OR mc1.20.1 OR absent
ver_seg = r"\d+(?:\.\d+)*(?:[-.][A-Za-z0-9]+)*"
rx = re.compile(rf"^{re.escape(stem)}-{loader}{mc_seg}-{ver_seg}(?:\s*\(\d+\))?\.jar(?:\.bak)?$", re.IGNORECASE)
```

**Always run `--dry-run` first** and eyeball the `to_delete` column. If a server has an old version you know about and dry-run shows `to_delete=0`, the regex is wrong — do NOT proceed. Fix the regex and re-verify before deploy.

## Phase 3 — Missing-dependency check

Before restarting, verify every dep the new jar needs is already present on the server.

For a Forge/NeoForge mod:

1. Unzip the new jar locally, read `META-INF/mods.toml`, extract the `[[dependencies.<modid>]]` blocks with `mandatory = true`.
2. Compare against the server's `/mods/` file list.
3. **If any mandatory dep is missing** (Architectury API, VonixCore, etc.), upload the dep jar FIRST, then proceed.

```python
import zipfile
def read_mods_toml(jar_path):
    with zipfile.ZipFile(jar_path) as zf:
        return zf.read('META-INF/mods.toml').decode('utf-8', 'replace')

# For each dep listed with mandatory = true, check server /mods/ has a matching modid file.
```

Common dep patterns for Vonix mods:
- **Architectury API** — required by many multi-loader forks
- **VonixCore** (if pulled out into a shared jar)
- **LuckPerms** — required for full permission integration but soft-dep in code
- **JEI/REI** — only client-side, ignore server-side

Never assume a dep is present because it was there yesterday — modpack updates and admin actions can prune mods.

## Phase 4 — Player-safe restart with cron-driven countdown

1. **Poll live player count** (never trust a snapshot older than ~60s):

```python
# Send `list` and parse `Players Online: N/MAX` from latest.log
```

2. **If 0 players AND user pre-authorized** → straight to restart (Phase 4b, no countdown).

3. **If N players > 0** → announced restart with cron-driven tellraws:

### Countdown window sizing

| Players | Minimum window | Tellraw cadence |
|---|---|---|
| 1–3 | 15 min | T-15, T-10, T-5, T-1, T-0 |
| 4–10 | 15–20 min | T-15, T-10, T-5, T-1, T-0 |
| 11+ | 20–30 min | T-20, T-15, T-10, T-5, T-1, T-0 |

**15 minutes is the absolute floor** — never shorter no matter the "urgency" (WeedMeister standing directive). Every 5 minutes minimum tellraw. Optimally-spaced messages are part of the safety guarantee — tellraw spam is nearly as disruptive as no warning at all.

### Cron-driven, agentless during window

The agent schedules the countdown as **cron jobs** (one per tellraw + one for `stop`), then **releases control** during the window. Cron is per-tellraw so an agent crash or session-close mid-window does not silently skip a warning.

```bash
# Example: 15-min window, T-0 = 2026-07-02 05:00 UTC
# Cron entries (system crontab or root user crontab):
45 04 * * *  cd /root && tellraw <sid> "T-15 warning here"
50 04 * * *  cd /root && tellraw <sid> "T-10 warning here"
55 04 * * *  cd /root && tellraw <sid> "T-5 final warning"
59 04 * * *  cd /root && tellraw <sid> "T-1 SAVE NOW"
00 05 * * *  cd /root && send_console <sid> "stop"
```

Preferred implementation: `announce_restart.py` **or** a purpose-built cron writer that emits N + 1 crontab entries at scheduled monotonic times. Whichever is chosen, the countdown MUST survive the agent going away.

### Post-stop watchdog (agent-driven, mandatory)

After the `stop` cron fires, the agent MUST resume and:

1. **Poll `current_state` every 5s** for up to 120s expecting `stopping` → `offline`.
2. **If still `stopping` at 120s** → dispatch `power kill` immediately, then re-poll for `offline`.
3. **If `offline` reached** (either gracefully or via kill) → dispatch `power start`.
4. **Poll `current_state`** every 5s for up to 300s expecting `starting` → `running`.
5. **Once `running`** → fetch `/logs/latest.log`, grep for the mod's success line (`VonixGuardian online`, `DragonGuard initialised`, `<Mod> initialized`) AND `Failed to boot` = 0 AND `ResolutionException` = 0.
6. **Only then** report success. `current_state == running` alone is NOT proof of a working deploy.

If any step fails, page WeedMeister immediately with the exact log excerpt — do NOT auto-remediate a boot failure without authorization.

### Discord announcements

Before the window (embed color = yellow):
```
🔧 Scheduled Restart — <Server>
Maintenance restart at <t:TIMESTAMP:t> (<t:TIMESTAMP:R>).
Reason: <deploying VG X.Y.Z + <other mods staged>>
```

After successful boot (embed color = green):
```
✅ <Server> back online
Deployed: VG X.Y.Z<, DG Y.Y.Y, ...>
```

If boot failed → embed color = red, brief description, tag WeedMeister for triage.

## Verification-first mindset

Before starting Phase 1, the agent MUST have:

- ✅ Confirmed the new jar builds locally (or SHA-verified from GH release)
- ✅ Confirmed **all requirements the user requested** were actually delivered (not just declared "done")
- ✅ Confirmed the target server list (Cobblemon Journeys `fd02e4d8` NEVER targeted)
- ✅ Confirmed dep audit for every mod in the wave
- ✅ Confirmed player-safety window sizing

Deploys that skip verification are the #1 source of on-fleet incidents. The tellraw spam a bad deploy causes on 20+ players outweighs any speed benefit from cutting corners.

## Related references + scripts

- `scripts/fleet_status.py` — **ONE-CALL** consolidated fleet snapshot: per-server state, MC/loader, live player count, and Vonix-mod inventory with detected versions (VG, DG, VSU, Viscord, VonixCore, LuckPerms, Architectury, Sinytra Connector). Replaces ~5 separate MCP calls per server with a single script call. Always skips `fd02e4d8` unless `--include-cobblemon`. Use this for Phase 1 mod-version audit and Phase 4 pre-restart player-count re-poll instead of composing calls by hand.
- `scripts/fleet_deploy.py` — atomic per-server upload + old-jar sweep. Use `--dry-run` first and eyeball the `to_delete` column (see regex pitfall in Phase 2).
- `references/announced-restart-workflow.md` — full countdown script mechanics
- `references/fleet-rollout-discipline.md` — Rule 1 (canary before fanout) + Rule 2 (re-poll between actions)
- `references/never-mutate-live-players-to-test.md` — read-only diagnostic posture
- `references/ftbae-architects-exodus-update-runbook.md` — worked FTBAE-specific example
