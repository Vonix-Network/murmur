# Vonix custom-mod deployment (VG, DG, VSU, Viscord, VonixCore, ...)

_Source: `devops/pterodactyl-game-server-ops/SKILL.md` split from staged optimization 20260702T230816Z._

For deploying **Vonix-authored jars** to prod servers (not FTB modpack updates), **load `references/vonix-mod-deploy-sequence.md`** — WeedMeister's canonical 4-phase sequence:

1. **Pre-flight staging audit** — scan `/root/DEV/*` for other Vonix mods with newer versions than what's deployed; stage them into the same wave to spare players multiple restarts.
2. **Jar upload + old-version sweep** — upload new, delete every old version of the same mod. `fleet_deploy.py` handles both atomically.
3. **Missing-dependency check** — read the new jar's `META-INF/mods.toml`, verify every mandatory dep (Architectury API, VonixCore, LuckPerms, etc.) is already on the server; upload missing deps FIRST.
4. **Player-safe restart with cron-driven countdown + post-stop watchdog** — 15 min minimum window, cron-scheduled tellraws (agentless during window so agent-crash doesn't skip a warning), agent-driven watchdog after `stop` fires to force-kill stuck shutdowns and verify clean restart with mod success line grep.

**IMPORTANT — stop-then-start watchdog (WeedMeister standing rule, 2026-07-02):**
The agent MUST always send `power start` after any stop sequence, regardless of what the state-check reports. Some servers (BMC5 `58bc95ef`, Otherworld `bbd71a5e`) hang in a state where the Ptero API says "not offline" even after kill, but ARE offline; sending `start` recovers. Never leave a server offline because a status check disagreed with reality. Recovery sequence: `stop` → 60s wait → resend `stop` if not offline → 60s → `kill` → 45s → ALWAYS `start`. If start signal returns ok=True but state doesn't change within 8s, retry the start once.

Never begin a deploy until you have tested and confirmed all requested requirements. Tellraws affect player gameplay — never spam. `fd02e4d8` (Cobblemon Journeys) NEVER targeted.
