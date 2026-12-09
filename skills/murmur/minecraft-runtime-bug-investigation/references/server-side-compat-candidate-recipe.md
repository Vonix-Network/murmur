# Server-side-first compatibility candidate recipe

Use this recipe when a modpack issue is unverified but the owner wants a quick local compatibility candidate while waiting for an upstream pack/mod update.

## Decision boundary

Do not jump from a player report to a gameplay override. Classify the candidate as one of:

- **diagnostic-only**: observes the relevant server events and records bounded evidence;
- **targeted patch**: changes behavior only after a reproduced interaction and stable integration boundary;
- **upstream report**: one mod violates its own contract and should own the fix.

For an unverified issue, the first artifact should normally be diagnostic-only. A broad “compat layer” is an architecture, not evidence.

## Project shape

Create an isolated Vonix-owned project outside the supplied pack, pinned to the exact pack toolchain. For a WOB 1.21.1 server this meant:

- Minecraft 1.21.1;
- NeoForge 21.1.248;
- Java 21;
- ModDevGradle;
- dedicated-server run target;
- no dependency on the original ARR mod at compile or packaging time.

Do not install the candidate into the staging pack while it is being built. Keep generated `build/`, Gradle caches, and dev `run/` state ignored.

## Server-side contract

For diagnostics or a true server-only patch:

- declare `side = "SERVER"` in `META-INF/neoforge.mods.toml`;
- avoid client-only imports, packages, renderers, screens, keybinds, and client dependencies;
- register handlers on `NeoForge.EVENT_BUS` from the `@Mod` entry point;
- keep the default path observational unless the patch gate is accepted;
- use an operator-gated, bounded probe that expires automatically;
- never blanket-cancel damage or travel to compensate for an unverified report.

Useful NeoForge 1.21.1 server hooks include `LivingDamageEvent.Pre`, `LivingDamageEvent.Post`, `EntityTravelToDimensionEvent`, `EntityMountEvent`, and `PlayerEvent.PlayerChangedDimensionEvent`. Confirm signatures against the exact NeoForge artifact before coding; nearby 21.1.x tutorials are not sufficient evidence.

## Diagnostic probe design

Combat probes should record, at minimum, victim type, source type, original/new damage, server-side victim health, and source UUID. Compare the server health/event result to the player's client observation so a display desynchronization is not misdiagnosed as immunity.

Portal probes should record entity UUID/type, source and target dimensions, vehicle, passenger count, mount changes, and the final `PlayerChangedDimensionEvent`. Do not cancel or replace the upstream handler during diagnosis; observe the real sequence first.

Arm probes with a permission-gated command and a short TTL, for example 60 seconds. Provide explicit disarm controls. Logging must be bounded and must not print credentials or unrelated player data.

## Build and acceptance gates

Use a test-first slice for pure probe state (arm, TTL expiry, disarm), then compile the real NeoForge handlers. Run:

```text
./gradlew test
./gradlew build
./gradlew runServer
```

For the server smoke test, require all of:

- exact target Minecraft/NeoForge versions appear in launch output;
- the mod appears in the loaded mod list;
- the dedicated server reaches `Done`;
- initialization logs show diagnostics ready and patches disabled;
- no exception or error attributable to the candidate;
- the built jar contains metadata and intended classes only;
- the jar contains no client package and no original upstream/ARR jar.

A local build and dev-server boot prove loadability and packaging, not that the reported gameplay bug is fixed. Run the exact pack A/B reproduction separately before enabling a behavioral patch.

## Routing

If the candidate remains diagnostic-only, route the next action to pack-level reproduction. Route upstream only when a specific mod's own code/config path and runtime evidence are implicated. Route to a compat patch only when each implicated mod works alone, the failure is pair/set-specific, and the interaction is exposed through a stable API boundary.

## Related evidence

- `references/ownership-and-compatibility-triage.md` — ownership decision matrix.
- `references/portal-rider-bytecode-trace.md` — static portal/passenger tracing.
