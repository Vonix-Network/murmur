# VonixGuardian ↔ CoreProtect parity reference

Durable feature-diff table for VG parity/hotfix waves. When someone asks
"what does CP do that VG doesn't yet?" or "is X in scope?", this is the
answer without re-scraping docs.coreprotect.net. Refresh after every
CP major (23.x → 24.x → 25.x) and after every VG minor.

Live snapshot of the full comparison lives in-repo at
`/root/DEV/VonixGuardian/docs/COREPROTECT-COMPARISON.md` (auto-generated
from this workflow; commit it to the branch before shipping any parity
wave — CoderRabbit will flag drift).

Reference CP version: **v23.x public + v24 Patreon features** (docs.coreprotect.net as of 2026-07-01).
Reference VG version: **v1.1.5-entity-filter** HEAD (VanillaGrieferSet landing).

---

## 1. What's 1:1 already (don't reinvent)

- Root command tree: `/vg` primary + `/co` + `/guardian` aliases resolve to the same Brigadier tree.
- Every subcommand: `help`, `inspect`(`i`), `lookup`(`l`), `rollback`(`rb`),
  `restore`(`rs`), `purge`, `reload`, `status`, `consumer pause|resume`, `near`, `undo`.
- Filter tokens: `u:` `t:` `r:` `a:` `i:` `e:` — every combining form.
  VG adds `w:<world>` as first-class (CP folds it into `r:#world_<key>`).
- Actor sentinels: `u:#fire`, `u:#tnt`, `u:#creeper`, `u:#explosion`.
- Hashtag flags: `#preview`, `#count`, `#verbose`, `#silent`, `#optimize`.
- Action tokens: full set including `+`/`-` variants; alias `a:login` → `+session`, `a:logout` → `-session`, `a:inventory` → deposit+withdraw.
- Radius shortcuts: `r:#global`, `r:#world_<key>`, `r:#nether`, `r:#overworld`, `r:#end`.
- Purge safety floors (24h console / 30d in-game) enforced source-side in `PurgeEngine` (v1.1.0 CRITICAL fix).
- Vanilla-mob whitelist for `LivingDestroyBlockEvent`: Enderman / EnderDragon / Wither / Ravager / Silverfish / Turtle / Fox / Zombie / FallingBlock / WindCharge / BreezeWindCharge (v1.1.5 `VanillaGrieferSet.DEFAULT_ALLOWLIST`).

## 2. Where VG is AHEAD of CP (protect these, they're the moat)

- Forge / NeoForge / Fabric × 4 MC versions (CP is Bukkit-only + a Fabric side-build).
- PostgreSQL backend (CP doesn't ship one).
- **Universal modded-attribution chain**: `TamableAnimal → OwnableEntity → Projectile shooter → passenger → nearest recent interactor`. Row schema carries both `source_tag` (sentinel) AND `actor_uuid` (attributed rider) — CP has neither column.
- `#sentinel` vocabulary (`#mob:<key>`, `#natural`, `#natural:raid`, `#tnt`).
- **`EntityBlockChangeCoalescer`** (v1.1.4) — producer-side `(actor, world, x, y, z)` dedup with 500ms window. Required because Forge `LivingDestroyBlockEvent` is a **prospective query** event (fires on every mob tick per block-in-collision-box); a single HTTYD dragon fires ~200k/sec. CP's Bukkit `EntityChangeBlockEvent` is genuine-change-only so CP doesn't need this.
- **39-entry `ActionType` taxonomy** — includes `HOPPER_PUSH`/`HOPPER_PULL`, `STRUCTURE_GROW`, `PORTAL_CREATE`, `CHUNK_POPULATE`, `HANGING_PLACE`/`HANGING_BREAK`, `ENTITY_INTERACT`, `ENTITY_CHANGE_BLOCK`, `ITEM_CRAFT`. See `core/src/main/java/network/vonix/guardian/core/action/ActionType.java`.
- Admin-configurable `entityChangeAllowlist` for modded griefers (v1.1.5) — CP can't express this because it doesn't run on Forge.
- `vonixguardian.command.viewothers` permission node — scopes lookups to caller unless granted. CP has no equivalent.
- Fail-fast config validator (one exception listing every problem) vs CP's soft per-key defaulting.

## 3. Where VG is BEHIND CP (backlog — real gaps)

Ranked by user-visible pain:

1. **`/vg reload` handler is a stub in 1.0.0**. Command exists, ACKs, but doesn't re-read the file. Every field is restart-required until this lands. CP does full live reload.
2. **No DB migration tool**. CP: `/co migrate-db` (Patreon-only, SQLite↔MySQL). VG: none.
3. **No auto-purge daemon**. CP: `auto-purge: 180d` + `auto-purge-time: 03:30` (Patreon-only). VG: operator must cron `/vg purge`.
4. **No per-world config overrides**. CP: `world_the_nether.yml` shadows root `config.yml` per-world. VG: only `worldBlacklist` (drop-all-events).
5. **No user/entity blacklist file**. CP: `blacklist.txt` supports `Notch`, `#tnt`, `/help`, `minecraft:stone`, `minecraft:creeper`, composite `minecraft:shears@#dispenser`. VG: only `worldBlacklist`, `blockBlacklist`, `sourceBlacklist` — exact-match, no globs, no user/entity variants.
6. **No child permissions**. CP has 11 `coreprotect.lookup.<category>` negative-perm gates (`.block`, `.chat`, `.click`, `.command`, `.container`, `.inventory`, `.item`, `.kill`, `.near`, `.session`, `.sign`, `.username`). VG has one `command.lookup` node.
7. **No live WorldEdit selection integration** for `r:#worldedit`. Parsed as tab-completion suggestion; falls back to unbounded scope. (No CP-quality WE-for-modded to bridge to.)
8. **No decimal/range time syntax**. CP accepts `t:2.5h` and `t:1h-2h`. VG accepts combined (`t:1d12h`) only.
9. **Sign edits via mixin** — VG 1.0.4 P0 list still flagging front/back + dye-color signs from 1.20+ for the 1.0.5 mixin wave.
10. **Fabric `BLOCK_PLACE` parity** — VG 1.0.4 P0 list: full Fabric block-place coverage still behind mixin wave.
11. **No published maven repo** — GitHub Releases only. Third parties can't `implementation "network.vonix:vonixguardian:X"`.
12. **No third-party integration ecosystem** — CP has ~15 documented plugins (WorldEdit, CoreProtect TNT, CPTL time-lapse, Watson, WildInspect, M0-CoreCord Discord bridge, BlocksHub, Axiom, etc.). VG: zero.
13. **No `/co teleport` or `/co give`** — CP has both permission-gated. VG has neither.

## 4. Deliberate NOT-implementing (design decisions, not gaps)

- **Bukkit / Paper build.** CP owns that space; VG exists for the loaders CP doesn't cover. Don't propose a Bukkit port.
- **Networking API** (`coreprotect.networking` remote-lookup RPC). Out of scope for v1.x.
- **Hytale build.** CP has one; VG will not.

## 5. Interop matrix (which tool for which server)

| Server type | Tool | Reason |
|---|---|---|
| Paper / Spigot / Purpur | CoreProtect | Native platform, mature ecosystem |
| Fabric (pure) | VonixGuardian | Uniform 1.18.2→1.21.1 + modded attribution |
| Forge 1.18.2/1.19.2/1.20.1 | VonixGuardian | CP does not target Forge |
| NeoForge 1.21.1 | VonixGuardian | CP does not target NeoForge |
| Sinytra Connector (hybrid) | VonixGuardian | VG has explicit Connector hardening (v1.0.1/1.0.2 fixes) |
| Hytale | CoreProtect | Dedicated Hytale build; VG doesn't target |

## 6. Modded-specific bugs VG had to fix that CP will never see

For context when triaging a VG hotfix — if it's in this list it is a modded-loader problem, not a CP parity gap:

- JNI relocation trap on shaded SQLite (v1.0.0 — JIJ the driver, don't relocate).
- `module-info.class` JPMS leak breaking Sinytra Connector boot (v1.0.1 — Shadow exclude both top-level and `META-INF/versions/*/module-info.class`).
- `MinecraftServer.getServerDirectory()` return-type drift from Connector remap (v1.0.1 — reflective resolve accepting both `Path` and `File`).
- `EntityType.getType()` SRG-vs-Mojmap resolution flood on deep-modded packs (v1.0.2 — `MethodHandles.publicLookup()` chain + rate-limited WARN).
- NeoForge `RegisterCommandsEvent` firing on `Worker-Main-*` before `Guardian.boot()` (v1.0.0 — deferred-and-replay dispatcher).
- JDBC drivers not on classpath by default (v1.1.1 — JIJ `mysql-connector-j` 8.4.0 + `postgresql` 42.7.4).
- `CREATE INDEX IF NOT EXISTS` MySQL-vs-MariaDB dialect drift (v1.1.2 — see companion reference `cross-dialect-jdbc-schema-bootstrap.md`).
- Sinytra Connector `Commands.literal()` remap breaks command tree registration (v1.0.1 known issue, engine functional).

## 7. Refresh procedure

When CP publishes a new major or VG ships a minor:

1. `web_extract` on `docs.coreprotect.net/commands/`, `/config/`, `/permissions/`, `/api/`, `/auto-purge/`, `/tools-integrations/`.
2. Diff `core/src/main/java/network/vonix/guardian/core/action/ActionType.java` — count entries, check for new tokens.
3. `git log --oneline` on VG main since last refresh; walk each `feat(...)` / `fix(...)` commit and slot new capabilities into §2 or removed gaps from §3.
4. Update this file, update `docs/COREPROTECT-COMPARISON.md` in-repo, commit both together with `docs(cp-parity): refresh matrix vs CP <X.Y>` on a `docs/cp-parity-<date>` branch.
5. Never let the two drift — CoderRabbit and CP users read the in-repo one, future agents read this one.
