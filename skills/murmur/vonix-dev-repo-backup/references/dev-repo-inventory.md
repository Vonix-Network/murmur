# /root/DEV — Repository Inventory

Last verified: 2026-07-21. Always re-sweep before migration — things change.

## Symlinks in /root/DEV

| Symlink | Target | GitHub remote |
|---|---|---|
| `AdminDashboard` | `/var/www/VonixAdmin` | ⚠️ DEAD (target doesn't exist) |
| `DiscordDashboard` | `/var/www/VonixDisAdmin` | ⚠️ DEAD (target doesn't exist) |
| `LandingSite` | `/var/www/VonixNetworkHome-v13-work` | `Vonix-Network/vonix-network-home` ✅ |
| `TradingAgent` | `/var/www/tradurai` | `Vonix-Network/tradurai` ✅ |
| `VeltSupport` | `/opt/veltsupport` | `Vonix-Network/VeltSupport` ✅ |
| `Venary` | `/var/www/VenaryService` | `Vonix-Network/Venary2` ✅ |
| `VonixInference` | `/var/www/VonAI` | `Vonix-Network/VonAI` ✅ |

## Real directories — backed up (have remote)

| Directory | GitHub repo | Notes |
|---|---|---|
| `AsyncLocator-1.18.2-Reforged` | `Vonix-Network/AsyncLocator-1.18.2-Reforged` | |
| `DragonGuard` | `Vonix-Network/DragonGuard` | |
| `GeckoLib-Refined` | `Vonix-Network/GeckoLib-Refined` | branch `1.18` default + `1.19` pushed |
| `GeckoLib-Refined-1.19` | ← worktree of GeckoLib-Refined | branch `1.19` on same remote |
| `IsleOfBerk-Vonix` | `Vonix-Network/IsleOfBerk-Vonix` | |
| `KrakenCLIAgent` | `Vonix-Network/KrakenCLIAgent` | |
| `OffTheGrid-BrewingFix` | `Vonix-Network/OffTheGrid-BrewingFix` | |
| `OffTheGrid-BrewingRestore` | `Vonix-Network/OffTheGrid-BrewingRestore` | |
| `Skyhook` | `Vonix-Network/Skyhook` | |
| `Viscord-Architectury` | `Vonix-Network/Viscord-Architectury` | |
| `Vonix-Server-Utilities-Architechtury` | `Vonix-Network/Vonix-Server-Utilities-Architechtury` | |
| `VonixAndroid` | `Vonix-Network/VonixAndroid` | init'd + pushed 2026-07-21 |
| `VonixGuardian` | `Vonix-Network/VonixGuardian` | |
| `discord-panel` | `Vonix-Network/discord-panel` | |
| `mcpanel-mcp` | `Vonix-Network/mcpanel-mcp` | sprint branches |
| `routera-reseller` | `Vonix-Network/routie` | |
| `tectonic-agents` | `Vonix-Network/tectonic-agents` | |
| `vonix-ai-ops-control` | `Vonix-Network/vonix-ai-ops-control` | sprint branches |
| `vonix-ai-ops-discord` | `Vonix-Network/vonix-ai-ops-discord` | |
| `vonix-ai-ops-infra` | `Vonix-Network/vonix-ai-ops-infra` | sprint branches |
| `vonix-ai-ops-web` | `Vonix-Network/vonix-ai-ops-web` | sprint branches |
| `vonix-ai-ops-web-e` | `Vonix-Network/vonix-ai-ops-web-e` | worktree snapshot backup |
| `vonix-ai-ops-worker` | `Vonix-Network/vonix-ai-ops-worker` | |

## Backup-only snapshots (pushed 2026-07-21)

| Directory | GitHub repo | Notes |
|---|---|---|
| `VeltSupport` (`/opt/veltsupport`) | `Vonix-Network/VeltSupport` | 64MB zip included, warned but pushed |
| `sb4-water-orb-hotfix` | `Vonix-Network/sb4-water-orb-hotfix` | NeoForge hotfix mod |
| `berk-bot-test` | `Vonix-Network/berk-bot-test` | RCON tester scripts |
| `workbench` | `Vonix-Network/workbench` | sub-projects; Blahaj/sophref/viscord/vonix-mod-hotfixes as gitlinks |
| `WebullTrader` | `Vonix-Network/WebullTrader` | Planning docs only |
| `luckperms-work` | `Vonix-Network/luckperms-work` | Audit work; vonix-luckperms variants as gitlinks |
| `geckolib-refined-work` | `Vonix-Network/geckolib-refined-work` | Upstream ref; geckolib-1.18-upstream as gitlink |
| `berk-staging` | `Vonix-Network/berk-staging` | Isle of Berk staging mods/config |

## Intentionally skipped

| Directory | Reason |
|---|---|
| `Claux/` | Just `cloudflared-linux-amd64.deb` — not a codebase |
| `VG-dist/` | Compiled artifact dir — regenerable from VonixGuardian |
| `VSU-dist/` | Compiled artifact dir — regenerable from VSU |
| `Viscord-dist/` | Compiled artifact dir — regenerable from Viscord-Architectury |
| `VeltSupport.old-2026-07-07/` | Old backup — backup of a backup |
| `berk-staging-server/` | Live server runtime (world data, banned lists, ops.json) |
| `isleofberk-decomp/` | Decompiled jar work — not original source |
| `review/` | Contains third-party LuckPerms clone — not Vonix source |

## Vonix AI Ops suite (one product, 5 repos)

All 5 repos form the MCPanel / Vonix AI Ops product:

| Repo | Role | Live status |
|---|---|---|
| `vonix-ai-ops-web` | Next.js 15 frontend, port 3220 | ✅ LIVE |
| `vonix-ai-ops-control` | Rust/Axum control plane, port 3221 | ✅ LIVE |
| `vonix-ai-ops-infra` | Docker Compose, nginx, systemd, contracts | Config only |
| `vonix-ai-ops-discord` | Per-tenant Discord bot | Scaffolded, not live |
| `vonix-ai-ops-worker` | Per-tenant Hermes AI worker | Scaffolded, not live |
