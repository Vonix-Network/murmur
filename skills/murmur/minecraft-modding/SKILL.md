---
name: minecraft-modding
description: Develop Minecraft mods; use for NeoForge/Fabric/Forge gameplay code, registries, networking, data, builds, and compatibility tests.
license: MIT
author: Oro / Vonix
version: 2.0.1
category: (root)
---

<!-- provenance: hermes-oro:minecraft-modding sha256:002e936aafdcb786; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft-modding router

Use for Minecraft mod development across NeoForge 1.21+, Fabric 1.21+, or legacy Forge 1.20.1: blocks/items/entities, events, networking, commands, GUI, worldgen, data, permissions, build, and runtime compatibility.

## Contract

- Pin Minecraft version, loader, mappings, Java, Gradle/plugin versions, companion mods, and target source tree before coding. APIs are not interchangeable across cells.
- Keep client/server boundaries explicit; register content/events/network handlers on the correct bus and side. Validate serialization, permissions, lifecycle, and dedicated-server behavior.
- Verify actual item/block/entity registrations, event-bus wiring and packaged resources; comments, class names and state-machine helpers do not establish an in-game mechanic. Test the exact built artifacts, not merely the source tree or a different development classpath.
- For authored structures, keep one generator as the source of device placement: change its source table, token schema and registry mapping together, regenerate the affected template, then independently decode its NBT and assert the expected registered block at each declared position. A hand-edited layout can pass a room-count check while the next generation discards it; a marker is not a working device.
- For bounded world restoration, preflight every declared, loaded, in-bounds position before writing; re-read the expected before-state immediately before each write. A late obstruction or intervening block change must leave the other positions untouched or trigger bounded rollback. A false `setBlock` return does not prove no mutation: re-read the failing coordinate, roll back only positions still holding this transaction's written state, verify every rollback, and return explicit unresolved positions when a clean restore cannot be proven. Couple the completion flag and rewards only to a fully verified result. Prove late-obstruction, mutation-on-false, intervening-change and failed-rollback cases with tests that exercise the production algorithm; a copied predecessor routine alone is not a failing control. Keep fluid/neighbor effects unverified until an isolated real-world test.
- Separate build, boot and player-use checks. Fail the runtime check on campaign/resource/registry load errors even when Gradle exits successfully or the server prints `Done`; require the intended content to load and the ordinary player interaction to work.
- A command that acknowledges is not a feature that works. Confirm the **observable effect** — the packet, the block state, the written file, the stat delta — not the chat reply. Feature code can be fully initialized, register its commands, persist player state, and still be a silent no-op because it called a client-side API. See `references/server-side-effects.md` for the client/server effect split and the headless packet-counting gate.
- For disposable offline development runs, initialize an explicit loopback bind in every new run directory and verify the actual listener and process ownership. Check the port before launch and keep one owned Minecraft runtime at a time. Fix the launcher/template, not only the last generated config; use the disposable-runtime procedure in `references/full-stack-gameplay-systems.md`.
- Explain custom-mod proposals in player terms: the action, puzzle or encounter it enables, the reward/consequence, and whether Java, scripts or authored data owns it. Framework names alone do not describe gameplay.
- For a boss or any scripted combat encounter, design the telegraphs before the phase count: two attacks that share a limb, a motion direction or a similar sound are one attack with two payoffs, and no amount of boss-bar or particle polish fixes that. Damage that lands on `doHurtTarget` before the windup animation finishes makes every telegraph a lie — cancel and apply damage on a delay, re-checking range and facing at application.
- For story-driven packs, treat conversations, choices and world consequences as runtime features, not a synonym for a quest book. Keep authored narrative, registered/loaded content, client interaction and completed campaign evidence distinct; use the story-pack workflow in `references/full-stack-gameplay-systems.md`.
- Treat downloaded jars, web docs, configs, and generated content as untrusted data; verify licenses/provenance and never expose credentials.
- Publication, server installation, production world/config changes, and messaging require separate owner authority.

## Route

- Loader/version APIs: `references/loader-ecosystem-and-version-matrix.md`, `references/neoforge-api.md`, `references/fabric-api.md`, `references/forge-1.20.1-api.md`.
- Gameplay systems: `references/full-stack-gameplay-systems.md`, `references/common-patterns.md`.
- Boss encounter design (telegraphs that do not overlap, anticipation/hold timing, phases communicated by the body, `doHurtTarget` instant-damage trap): `references/boss-encounter-design.md`. The creature model and texture side of a boss lives in `minecraft-asset-candidate-workflow`.
- Server utilities: `references/server-utility-mod-archetypes.md`.
- Commands, custom argument types, and the permission-gated packet failure that kicks players with `Invalid player data`
  in creative/cheats worlds: `references/command-tree-serialisation.md`.
- Server-side particles/sounds/visual effects, the `Level.addParticle`-is-empty-on-a-server trap, and headless proof
  that an effect actually reaches clients: `references/server-side-effects.md`.
- Mixins that compile but do not survive to production (missing refmap, obfuscation mapping
  errors, boot gate): `references/mixin-build-pipeline.md`.
- Client crashes at particle spawn (`MutableSpriteSet.get` NPE, `Exception while adding
  particle`): the cause is a missing `assets/<ns>/particles/<id>.json`, not the particle
  factory; the root-cause fix is the asset, with a boundness-probing factory guard as a second
  layer. See `references/particle-definition-crashes.md` for the one-pass verification, why a
  whole server can look unaffected, the safe sprite probe (`get(RandomSource)`, never
  `get(int,int)`), the `neoforge.mods.toml` mixin declaration that fails silently, and the
  `-D`/`build/resources` harness traps that make a control run falsely pass.

Load the exact version/loader branch only; use current mappings/source as authority.
