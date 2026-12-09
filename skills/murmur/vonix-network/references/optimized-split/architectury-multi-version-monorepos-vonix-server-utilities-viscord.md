# Architectury multi-version monorepos (Vonix Server Utilities, Viscord)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

Vonix maintains Architectury mods as **4-version monorepos** at `~/DEV/<ModName>-Architectury/`. Each monorepo contains four sibling template directories — `<modname>-1.18.2-fabric-forge-template`, `-1.19.2-fabric-forge-template`, `-1.20.1-fabric-forge-template`, `-1.21.1-fabric-neoforgetemplate` — with structurally identical `common/src/main/java/` trees that diverge only on Mojang's API drift between MC versions.

**Java + loader split:** 1.18.2/1.19.2/1.20.1 = Java 17 + Forge+Fabric. 1.21.1 = Java 21 + NeoForge+Fabric. Both JDKs are installed on `servercheap` at `/usr/lib/jvm/java-{17,21}-openjdk-amd64`. Gradle wrapper at `gradle-8.14-bin.zip` per template.

### The port-note discipline (mandatory for any new Architectury feature)

When implementing a new feature in ONE template (typically 1.21.1 since it's the headline version), tag **every line that touches a version-specific Mojang API** with an inline `// PORT-NOTE: <what's-specific>` comment. The porting agent (a subagent dispatched per remaining version) greps for these markers and patches them mechanically.

Without `// PORT-NOTE:` discipline, the port becomes a full re-read of every file. With it, three parallel subagents each finish their version in ~5 min, mostly through `sed`-style search-replace.

**Stable across all 4 versions (no PORT-NOTE needed):**
- Brigadier (`Commands.literal`, `CommandSourceStack`)
- `LevelResource.ROOT`
- `ChatFormatting` enum
- LuckPerms API 5.4 (`LuckPermsProvider.get()`, all node/group surface)
- `java.net.http.HttpClient`
- Click/Hover events (`ClickEvent.Action.OPEN_URL`, `COPY_TO_CLIPBOARD`, `HoverEvent.Action.SHOW_TEXT`)

**Known drift table (PORT-NOTE these every time):**

| Surface | 1.21.1 | 1.20.1 / 1.19.2 | 1.18.2 |
|---|---|---|---|
| `MinecraftServer.getServerDirectory()` returns | `Path` | `File` (wrap with `.toPath()`) | `File` (wrap with `.toPath()`) |
| `Component.literal("x")` | ✅ | ✅ | ❌ — use `new TextComponent("x")` + `import net.minecraft.network.chat.TextComponent` |
| `Component.empty()` | ✅ | ✅ | ❌ — use `new TextComponent("")` |
| `Entity.sendSystemMessage(comp)` | ✅ | ✅ | ❌ — use `entity.sendMessage(comp, net.minecraft.Util.NIL_UUID)` |
| `CommandSourceStack.sendSuccess(Supplier<Component>, bool)` | ✅ | ✅ | ❌ — pre-1.20.2 takes `(Component, bool)` directly, no Supplier |
| Item registry surface (`DataComponents.CONTAINER`, `ItemContainerContents`) | ✅ (1.20.5+) | ❌ — use legacy NBT (`Items` / `BlockEntityTag.Items` list tags) | ❌ — same legacy NBT path |
| User-Agent string `MC/<ver>` in mod HTTP client | hardcoded `MC/1.21.1` | must search-replace per template | must search-replace per template |

When you finish a 1.21.1 build, **before dispatching ports**, grep your own work: `grep -rn '// PORT-NOTE:' common/src/main/java`. The count is what the porting agents will find. Verify it matches the drift table above; add markers for anything missed.

### Dispatching the 3 ports in parallel

Standard recipe (operator standing approval applies):

```
delegate_task tasks=[
  {goal: "Port 1.21.1 → 1.20.1", toolsets:["file","terminal"], context: <drift table + file list>},
  {goal: "Port 1.21.1 → 1.19.2", ...},
  {goal: "Port 1.21.1 → 1.18.2 — note Component API rewrite is biggest, mixin config rebuild may be needed", ...}
]
```

Each subagent should:
1. Copy all new packages from 1.21.1 to target's common/src/main/java
2. Overwrite the modified files (Database, EventHandler, ModConfig, all command files)
3. `sed`-rewrite the drift table entries for that target's MC version
4. Patch build.gradle + mods.toml + fabric.mod.json for optional deps (LuckPerms, etc.)
5. For 1.18.2 specifically: check mixin config file state — see "1.18.2 mixin pitfall" below

### 1.18.2 mixin pitfall

The 1.18.2 template historically shipped with `vonix_server_utils.mixins.json` (stale, pointing at non-existent `network.vonix.utils.mixin` package) and no `vonix_server_utilities.mixins.json`. The mod doesn't actually use mixins at runtime — both fabric.mod.json and forge mods.toml reference a file that wasn't there. Resolution applied 2026-06-21:

- Delete `common/src/main/resources/vonix_server_utils.mixins.json` (the stale one)
- Create `common/src/main/resources/vonix_server_utilities.mixins.json` with empty arrays:
  ```json
  {
    "required": false,
    "package": "network.vonix.serverutilities.mixin",
    "compatibilityLevel": "JAVA_17",
    "mixins": [],
    "client": []
  }
  ```

If you ever ADD real mixin classes to 1.18.2, populate the `mixins`/`client` arrays — not before.

### Local boot-test before deploying VSU (mandatory)

Only local MC server is `/root/test-berk` (HTTYD, MC 1.18.2 Forge 40, JDK 17 — Java 21 crashes scan). Boot-test fresh VSU jars there against the FULL modpack before any deploy; recipe + Tebex rank-apply proof chain in `references/vsu-local-boot-test.md`. 3 prod bugs caught this way 2026-06-23 (BOM in Forge `mods.toml`, unrelocated `org.slf4j.event` export, LuckPerms 5.5 javafml-41 floor vs Forge 40) — all in `references/architectury-mod-shadow-relocation.md`.

### Build all four jars

```bash
JDK17=/usr/lib/jvm/java-17-openjdk-amd64
JDK21=/usr/lib/jvm/java-21-openjdk-amd64
export GRADLE_OPTS="-Xmx2G -Dorg.gradle.daemon=false"

# Long-running — use background=true + notify_on_complete=true.
# First build downloads MC + Architectury per template (10-30 min total cold).
for v in 1.18.2-fabric-forge-template 1.19.2-fabric-forge-template 1.20.1-fabric-forge-template; do
  cd ~/DEV/<Mod>-Architectury/<mod>-$v && JAVA_HOME=$JDK17 PATH=$JDK17/bin:$PATH ./gradlew --no-daemon build
done
cd ~/DEV/<Mod>-Architectury/<mod>-1.21.1-fabric-neoforgetemplate && JAVA_HOME=$JDK21 PATH=$JDK21/bin:$PATH ./gradlew --no-daemon build
```

Final jars land at `<template>/{fabric,forge,neoforge}/build/libs/*.jar`. The dev/sources/shadow variants are larger — pick the main jar (typically the smallest non-dev jar > 50 KB).

### Vonix Server Utilities ↔ Venary integration model (reference, 2026-06-21)

When extending VonixSU with new server-link features, the **Venary side** (already live in `server/modules/minecraft/index.js`) provides:
- Mod-facing routes under `validateApiKey` middleware (reuses `mc_servers.api_key`): `/minecraft/server-config`, `/minecraft/players/:uuid/ranks`, `/minecraft/audit`, plus existing `/link/generate`, `/verify-player`, `/login`, `/players/sync`
- Admin routes under `authenticateToken + requireAdmin`: `/api/admin/minecraft/:server_id/features`, `/api/admin/donation-ranks-mc`, `/api/admin/minecraft/:server_id/audit`

Mod side polls `/server-config` every 60s, caches locally, fail-opens to last known state. LuckPerms detection via `LuckPermsProvider.get()` in try/catch — if absent, donation_ranks feature self-disables with one-time log warning. Per-feature Brigadier gating via `.requires(FeatureGate.requires("<key>"))` — toggling a feature off in dashboard fires `server.getCommands().sendCommands(player)` on next poll cycle, refreshing command trees within ~1 tick.

Schema lives in migration 020: `mc_server_features`, `donation_ranks_mc` (extends existing `donation_ranks` table that already had `luckperms_group` column), `mc_audit`. Full schema + route signatures: `/var/www/VenaryService/docs/VONIX-SU-INTEGRATION.md`. Admin UI: `/var/www/VenaryService/docs/VONIX-SU-ADMIN-UI.md`.

### Viscord is the chat formatter, not LuckPerms

For in-chat rendering of donation rank prefixes/colors, **Viscord** is the integration point — not VonixSU. Viscord-Architectury at `~/DEV/Viscord-Architectury/` is the Vonix-owned chat bridge (vanilla MC + Discord webhook). It reads `server.prefix` (static label like `[MC]`) and webhook format strings but as of 2026-06-21 does **not** read LuckPerms meta. Two paths to wire LP-aware chat:

1. **Extend Viscord** (~80 lines per version × 4 versions): on chat event, call `LuckPermsProvider.get().getUserManager().getUser(uuid).getCachedData().getMetaData().getPrefix()`, prepend to outgoing message with color from `meta.color` value.
2. **VonixSU + tab list only**: apply LP prefix to display name and tab list, leave chat to whatever's installed. Doesn't render in chat without (1).

If the operator says "chat colors aren't working" after a donation rank rollout, the answer is almost always "Viscord doesn't read LP yet" — not a VonixSU bug.
