---
name: minecraft-server-mod-client-safety
description: Use when a server mod touches the client or client-loaded content — screens, GUIs, commands, handshakes, or resource-pack/guidebook generation at the wrong load phase.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-server-mod-client-safety sha256:1af6e709bcf5300d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft server mod client safety

For server-side mods that still touch the client: menus/screens, command output, per-player feature
gating, or **client-loaded content** (guidebooks, resource/data-pack assets) that the server cannot
author at runtime. A dedicated-server boot does not exercise `Dist.CLIENT` code or the client
resource-reload path, so defects in this area survive
testing and reach the user directly. Treat **"server-verified" as a distinct claim from
"boot-verified"**, and say which side you actually ran.

Use `headless-forge-client-boot-gate` to actually boot a client and prove the client path.

## Diagnose a rejected client-to-server handshake without changing clients first

1. Read the client exception and stack to identify the rejected payload ID, sending mod, and connection phase. A send rejected by the client networking registry can produce no corresponding server exception.
2. Inspect the live server's exact installed JAR and metadata; compare its side/classifier with the publisher's documented client/server installation pair for the *same* Minecraft, loader, and mod release. Identical mod IDs or versions do not prove the two sides contain the same payload registrations.
3. If the installed server artifact is the client distribution, propose replacing only that server artifact with the matching server distribution as a reversible candidate. Do not tell players to remove or upgrade their client mod when the intended contract is unchanged client packs. Do not treat the packaging mismatch as proof of complete causality until the exact pair is tested.
4. Verify the corrected pair with a genuine client join and sustained play, not a server boot marker or a brief `joined the game` line. Separate diagnosis, candidate, production effect authority, and observed fix in the owner report.

## Defect classes that a server boot cannot catch

### 1. Deferred registry entry resolved during mod construction

A client factory wired from the `@Mod` constructor (commonly
`DistExecutor.safeRunWhenOn(Dist.CLIENT, () -> Client::init)`) calls `X.MENU_TYPE.get()` before the
registry phase fires:

```
NullPointerException: Registry Object not present: <modid>:<entry>
  at DeferredRegister$Entry.get(...)
  at <Client>.init(...)
  at <Mod>.<init>(...)          <- mod constructor, before registration
```

The mod is marked `ERROR`, and the loader then withholds every later lifecycle event
(`Cowardly refusing to send event ... to a broken mod state`) — so the visible crash report is a
consequence of the first line.

**Fix:** register screen factories from `FMLClientSetupEvent`, which fires after registration:

```java
@Mod.EventBusSubscriber(modid = MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class ClientSetup {
    @SubscribeEvent
    public static void onClientSetup(FMLClientSetupEvent event) {
        event.enqueueWork(() -> MenuRegistry.registerScreenFactory(Menu.MENU_TYPE.get(), Screen::new));
    }
}
```

Check for an already-correct sibling first: if one client class registers via a subscriber and another
registers inline from the constructor, the inline one is the defect and the sibling is the template.

### 2. Domain exception escaping a command handler

The user sees only the loader's generic *"An unexpected error occurred when trying to execute the
command"*, because the real exception propagated out of the Brigadier handler. A plain validation
failure (insufficient funds, below-minimum bid, bad id) then reads as a broken command.

**Fix:** wrap every handler so expected failures become readable messages:

```java
private static int run(CommandSourceStack source, Action action) {
    try { return action.run(source); }
    catch (DomainException | MoneyException e) { source.sendFailure(new TextComponent(msg(e))); return 0; }
    catch (IllegalArgumentException e)        { source.sendFailure(new TextComponent("rejected: " + e.getMessage())); return 0; }
}
```

Apply the same to GUI button handlers — a silently failing button is the same defect. Compare sibling
command classes: the one that does not wrap its handlers is the bug site.

### 3. A read-only command that demands a player

`getPlayerOrException()` throws for console and command blocks. A search or listing command needs no
player identity, so demanding one blocks admins from inspecting state and makes the feature look broken.

```java
private static UUID viewerId(CommandSourceStack source) {
    ServerPlayer p = source.getEntity() instanceof ServerPlayer sp ? sp : null;
    return p == null ? CONSOLE_VIEWER : p.getUUID();
}
```

`CommandSourceStack.getPlayer()` does **not** exist on 1.18.2 — use `getPlayerOrException()` or the
`getEntity() instanceof ServerPlayer` pattern. Reserve the player requirement for genuinely per-player
state (saved filters, pagination memory); a command that needs no player must not require one.

### 4. Client-mod detection that breaks in singleplayer

A client->server "hello" handshake is the obvious capability check — and it is wrong on its own. In
singleplayer and LAN the client and server are the **same process**, so the packet has no connection to
travel over and never arrives. A handshake-only check reports "no client mod" for a player who has it
installed, and the GUI silently degrades to the text fallback. The owner reports this as the mod "not
detecting" the client in singleplayer.

**Fix:** treat an integrated server as positive proof, and keep the decision pure so it is testable
without a Minecraft runtime:

```java
@ExpectPlatform
public static boolean isIntegratedServer() {          // per loader
    if (!isClientProcess()) return false;
    MinecraftServer server = currentServer();          // Forge: ServerLifecycleHooks.getCurrentServer()
    return server != null && !server.isDedicatedServer();
}

public static boolean decideHasClientMod(boolean handshakeReceived, boolean integratedServer) {
    return handshakeReceived || integratedServer;
}
```

| handshake | integrated | result |
|---|---|---|
| yes | any | modded -> GUI |
| no | yes | modded -> GUI (singleplayer/LAN) |
| no | no | vanilla -> text fallback (unknown remote) |

Keep the fail-safe default for *remote* players — an unknown remote client must still get the fallback
rather than a menu it cannot construct. Clear the registry on server stop so a world switch cannot
inherit stale identities.

### 5. Trying to inject client-loaded content from server code

Book/guide content, textures, models, language files, and most "guidebook" pages are **client-side
resources**, loaded from `data/<ns>/<contentdir>/` on the resource-reload path — not at server start.
A dedicated-server-side mod cannot author or inject them at runtime: the server never owns that load
phase, and a vanilla client holds no such content at all. Feature requests phrased as "on server
startup, generate pages into <guidebook>" are therefore unsatisfiable as written, no matter how
capable the requesting mod is.

Recognize the shape before scoping work:

- Content directories under `data/` or `assets/` that a *client* renders (guidebooks, Patchouli
  `patchouli_books/`, quest mods, JEI/REI plugin data) are resource/data-pack content.
- The same mod's own data is frequently read through a **reload listener**
  (`*ReloadListener`, `AddReloadListenerEvent`), which fires on datapack/resource reload — a different
  lifecycle phase from `ServerStartingEvent`/`ServerStartedEvent`.
- "The mod already knows the full set at reload time" is an argument for generating content *from the
  same source data*, not for generating it *at server startup*.

**Fix:** generate the content as a build/staging artifact, or as an offline generator that reads the
source definitions and emits the resource tree for the pack to ship. That is deterministic, diffable,
reviewable, and carries no runtime risk. A runtime-generation design is only viable when the content is
server-authoritative and delivered over the network to a client that can render it — rare for guidebooks.

State the load-phase mismatch explicitly when declining the naive design. Do not silently reinterpret a
"generate at startup" request into a different architecture without telling the owner which premise
changed and why.

Separate **where the content lives** from **who consumes it**: a request that also involves selling,
trading, or distributing the result is an economy/distribution decision with its own authority, not part
of the content-generation feature. Keep it out of scope until the generation mechanism is settled.

### 6. A server-only mod that never declares itself server-only

A mod that is genuinely server-side still has to say so in its metadata, or the loader
demands it from every client. Forge and NeoForge apply a mod-list version check by
default: without `displayTest`, a vanilla client is refused at connect with a
missing-mods screen. The server looks broken to every player and the audit/admin mod
appears to be the cause.

This defect passes every gate that does not actually join a client — the jar builds, mixins
register, the suite is green, and the class is never loaded on a dedicated server, so no
boot log can reveal it. It is reported by a human, not by a test.

```toml
# META-INF/mods.toml  and  META-INF/neoforge.mods.toml  — REQUIRED for server-side mods
displayTest = "IGNORE_ALL_VERSION"
```

Fabric spells the same fact differently and gets it right by default in most templates —
verify rather than assume:

```json
// fabric.mod.json
"environment": "server"
```

Audit every loader manifest in the repo, not just the one you are building. The key is
per-cell metadata, so it goes missing independently in each cell and a single fixed cell
proves nothing:

```bash
for f in $(find . -name 'mods.toml' -o -name 'neoforge.mods.toml' | grep -v /build/); do
  printf '%-52s displayTest=%s\n' "$f" "$(grep -c displayTest "$f")"
done
# any 0 is a cell whose clients will be turned away
```

A manifest/side test in `core/src/test` that reads every cell's metadata is the durable
fix — the key is invisible to compile and to unit tests, so only a manifest assertion
keeps a later refactor from dropping it.

Distinguish this from the reverse case: a mod that *does* have a client half must not
set `IGNORE_ALL_VERSION` for the whole mod, or mismatched companion clients connect and
fail confusingly deeper in. If only some payloads need a client, gate them on a channel
presence check (see the handshake sections above) instead of the manifest.

### A registered network channel re-imposes the client requirement the manifest removed

`displayTest` alone does not make the client optional. Forge's `NetworkRegistry.newSimpleChannel`
takes two version predicates, and passing a strict comparator (`PROTOCOL::equals`, or any
`version -> version.equals(...)`) **rejects every peer that does not carry the channel** — which is
every vanilla client. Forge reports it as the server likely requiring a channel the client does not
have, and refuses the join.

So a mod can pass a manifest audit, ship zero client classes, and still lock every unmodded player
out, because the channel registry enforces its own presence check independently of the mod list.

```java
// WRONG - vanilla peers are rejected
NetworkRegistry.newSimpleChannel(ID, () -> PROTOCOL, PROTOCOL::equals, PROTOCOL::equals);

// RIGHT - peers without the channel are tolerated; only version-mismatched ones are checked
version -> NetworkRegistry.ACCEPTVANILLA.equals(version) || PROTOCOL.equals(version)
```

**Prefer deleting the channel over fixing the predicate** when nothing consumes it. A chat-only
admin surface needs no client networking, and an unused channel buys nothing while adding a second,
independent way to block joins. Ask what reads the payload before writing any of it; no consumer
means the whole feature is dead weight with a failure mode attached.

Find the mechanism in the loader's own bytecode rather than guessing when a kick message is
unexplained:

```bash
# decode printable strings out of the class that owns the check
python3 - <<'PY'
import re
d = open('net/minecraftforge/network/NetworkRegistry.class','rb').read().decode('latin-1')
for s in re.findall(r'[ -~]{6,}', d):
    if any(k in s for k in ('VANILLA','ACCEPT','Channel')): print(repr(s))
PY
```

That surfaces `ACCEPTVANILLA`, `listRejectedVanillaMods`, and the exact user-facing string, which is
faster and more certain than reasoning about what the loader should do.

A vanilla client cannot construct a custom `MenuType`, so `openMenu(...)` with one breaks the feature for
anyone without the jar. Every screen needs a command equivalent reaching the **same** server-side action
method — refactor that method to take domain identifiers (`shopId`, `slot`) instead of the menu object,
so the GUI and the command path share one implementation and cannot drift.

Prefer text/chat over a vanilla chest menu as the fallback: a chest menu cannot show prices or a
right-click-sell action without a client mod, and its slots let a player *withdraw* items, which is a
duplication risk. Commands are unambiguous and stay server-authoritative.

### A handshake gate must have a sender in every supported install shape

Gating a modded payload on a client handshake is correct; assuming *something* will send it is not. Before
relying on the gate, find every caller of the handshake send and confirm one still exists for each shape
you support. A client-only companion mod that consumes the server's packets cannot inherit the host mod's
handshake: if the host's client half is removed (or the player installs only the companion), nobody
sends it, the server keeps serving the text fallback, and the companion receives nothing to render. The
failure is silent — no crash, no log line, just an empty GUI.

Fixes, in order of preference: have the companion send the handshake itself after first checking the
server accepts that packet, so a server without the host mod is untouched; or keep a minimal handshake
sender in every shipped client shape. Never require the companion for the server to function, and never
let the companion register server-side.

### A no-argument entry command is the likeliest dead end

The bare command (`/shop` with no argument) usually picks a default entry and returns early. Audit it
separately from the subcommands: a bare command that prints only a failure line when no catalog is loaded,
and opens only the *first* of several catalogs when some are, is a dead end for a player who has no GUI to
browse with. For a vanilla client the text output *is* the feature, so it must list what exists, point at
the subcommand that shows alternatives, and explain what to check when the set is empty. Verify with the
catalog **present** — an empty catalog exercises only the error path and hides this defect entirely.

## User-visible output rules

- **Label rows with the registry id, not the display name.** Different mods ship items with identical
display names, so a name-based row renders two byte-identical lines and the user cannot tell which item
is for sale. The id is also the exact token the search command accepts. Surface a custom name separately
(the NBT diff already carries `custom_name=...`) rather than promoting it into the identity slot, and pin
it with a regression test asserting two equal hover names still produce different rows.
- **Calibrate any display/truncation cap against real items.** A guessed cap hides exactly the data most
worth seeing: a vanilla sword with six enchantments renders ~106 characters and a fully enchanted one
~224, so a small cap silently truncated ordinary gear and dropped enchantments. Measure worst-realistic
cases, drop redundant per-entry prefixes (a repeated `ench:` costs ~5 characters each) to buy headroom,
and assert both that a fully featured item shows every field untruncated and that a pathological blob is
still bounded.
- Money and similar values print in display units, never raw minor/scaled integers; convert at the
  formatting boundary and assert the raw value never appears in rendered output.

## Server-side tab/rank ordering

For this workflow, inspect the exact client comparator rather than inferring visible order from packet arrival, and preserve foreign scoreboard teams; follow `references/server-side-tab-ordering.md` for the implementation and runtime-test sequence.

## Bootstrap verification order

1. Build the distributable artifact (`:platform:build`), not just `compileJava`.
2. Boot the dedicated server and drive the new commands from the **server console** — the cheapest check
   for registration, wiring, missing-player, and silent-exception defects.
3. Boot the real client via `headless-forge-client-boot-gate` and confirm the mod reaches the main menu
   with zero `[ERROR]`/`[FATAL]`.
4. Only then report health, naming the side(s) actually exercised.

Populate the server with real listings/entries before claiming command output is correct — an empty world
exercises the usage and empty-state paths only, not the rendering path.

## Forge lifecycle gates for dynamic server-side player formatting

Server-authoritative cosmetics, chat prefixes, names, and tab entries still depend on Forge lifecycle state; source presence, a successful dedicated-server boot, and a login/join line do not prove these transitions.

- **Clone capabilities across entity removal, not just relog persistence.** In Forge 1.18.2, `PlayerEvent.Clone` can run after the original player has been removed and its capabilities invalidated. Revive the original capability view before copying, then invalidate it again, and make the provider recreate its `LazyOptional` after invalidation; otherwise death or End-return respawn can silently lose state while restart tests pass.
- **Refresh the cached display component before refreshing tab state.** After equip/unequip, call the display-name refresh before building or sending the tab-list name; otherwise `getDisplayName()` can return the login-time cached component and leave chat or tab output stale.
- **Use structural markers for duplicate prevention.** Do not detect an applied component with flattened `startsWith` text; a rank/team prefix can share the same text or be inserted outside the cached component path, producing either suppression or duplication.
- **Exercise production event paths, not only helpers.** Add lifecycle tests or a disposable runtime probe for capability attach/clone, cached display-name invalidation, equip/unequip refresh, tab-list update, and voucher event handling; helper unit tests cannot prove Forge event wiring or cache behavior.
- **Do not replace a failed Minecraft-object test with a decision-only assertion.** Keep a test of the actual `ItemStack` count mutation on a valid stack or a pinned packaged Forge runtime/GameTest; if the unit harness cannot bootstrap Minecraft registries, mark that check unavailable and retain the runtime gate. A `consumesItem()` decision proves classification, not that production reaches `shrink(1)` or that inventory state is synchronized.

## Pitfalls

- Reporting a jar as "boot-verified" after only a server run. Name the side: **server-verified only**.
- Assuming a green build or passing unit tests prove the client path; layout and price strings can be
  pinned by tests while the screen still fails to construct.
- Drawing an item in `renderBg` while the container also draws it via `addSlot(...)` — the item renders
  twice. Slots are the single source of truth for items.
- Testing only from the console and concluding the command works: console exercises no player identity,
  so per-player state paths stay unverified. Console also takes the no-player branch of the fallback, so
  it proves the text path exists but never proves a *player* reaches it.
- Treating "the mod exposes the data" as "the mod can generate the content." Exposed variant/registry data
  read through a reload listener proves the set is *knowable*, not that a server-side writer can land
  client-loaded resource files. Verify the load phase before accepting a feature's premise.
- Scoping a feature from a chat/transcript request without reading the live runtime tree first. Check the
  actual installed pack layout (`data/`, `assets/`, existing content dirs, the consuming mod's version)
  and confirm whether the requested artifact already exists in some form before designing anything.
- Claiming a mod is "server-side only, client not required" after checking only the manifest and
  client-class references. Each registered network channel enforces its own peer check, so the
  manifest and the channel are two independent gates and fixing one proves nothing about the other.
  Verify by naming every gate you actually checked: manifest key, dependency sides, client classes,
  and channel predicates.
- Shipping a multi-file config pack as separate chat attachments and considering it handed over. The
  chat platform caps attachments per message, so the recipient can end up with the top-level TOML and
  none of the catalog/category files — which presents as "the feature does nothing" rather than as a
  missing file. Prefer one archive, and state the exact expected file count and directory layout so the
  recipient can confirm receipt.
