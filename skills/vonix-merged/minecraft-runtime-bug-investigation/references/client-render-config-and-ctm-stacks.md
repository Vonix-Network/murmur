# Client render config and connected-texture stacks

Use when a player reports invisible, translucent, see-through, or mis-sorted modded blocks. This is a client-side defect class: the server owns the block, the client owns the pixels.

## Why the server cannot answer it

Chipped, Athena, and ConnectedTexturesMod are declared client-side render libraries. Their absence from a server's `/mods` is *expected* and proves nothing about any player. A server-side `/mods` search returning zero for these is not evidence of a client configuration, and a server reaching `Done` says nothing about a client's render path. Treat any "the server does not have X" line as non-evidence about the player.

## Step 1: identify the pack, loader, and Minecraft version

Get this from the owner or the owner's own client, not from which server happens to ship the mod. The same building mod is commonly installed on several servers in different loader/version lanes, and a render symptom that looks identical has different causes and different fixes per lane. Falling through to the nearest server that has the mod installed is the failure mode: it produces a confident, well-sourced, and completely wrong root cause.

## Step 2: read the client renderer options file

Sodium-family renderers gate translucency correctness behind a non-default setting. Read the pack's shipped options file and check the value before looking at upstream issue trackers.

| Renderer | Options file | Load-bearing key |
|---|---|---|
| Embeddium | `config/embeddium-options.json` | `use_translucent_face_sorting` |
| Rubidium | `config/rubidium-options.json` | `use_translucent_face_sorting` |
| Sodium (Fabric) | `config/sodium-options.json` | translucency/transparency sorting option |

Both Embeddium and Rubidium descend from Sodium. On 1.16-1.19 lanes the translucency sorting patch is **off by default** and is opt-in, because it carries a performance penalty; the option was moved out of Performance into the video-settings advanced/quality area specifically so players do not assume enabling it improves performance. With sorting disabled, translucent geometry is not depth-ordered, so translucent and alpha-masked faces render behind each other, through each other, or drop out entirely — the classic "translucent block is invisible" report.

Related known invisibility source on the same renderer family: sodium-derived renderers changed how model `cullface` is honoured, specifically to fix sides of blocks being invisible. If a face is missing on a custom or CTM model while the block still collides and still casts a shadow, suspect the cullface/model path as well as the translucency path.

Important boundary: a `modified` config entry may be a leftover. A pack can retain `rubidium-options.json` and `embeddium-options.json` at once because config files persist after a renderer mod is removed. Rubidium is the earlier Forge 1.16-1.18.2 Sodium port; Embeddium is its successor for later lanes. Config-file presence does **not** prove which renderer is loaded — that needs the client mod list.

## Step 3: map the connected-texture library for that exact loader

The CTM library is loader-specific and the two families are not interchangeable. Do not transfer a conclusion across lanes.

**Fabric 1.21.x — Athena (Fabric Rendering API)**

Chipped's connected textures are baked by Athena. Athena's own distribution page carries the warning that it breaks with Sodium when Indium is absent. The chain: Chipped CTM → Athena → Fabric Rendering API. Fabric API ships Indigo as the reference FRAPI implementation, and **Indigo self-disables when Sodium is installed**. With Sodium present and no replacement FRAPI implementation, CTM geometry is never emitted and the face draws nothing.

Version split that decides the fix:

- Sodium **< 0.6.0** → add Indium (must match the Sodium version).
- Sodium **>= 0.6.0** → FRAPI support is built into Sodium; Indium is incompatible and must not be added. Adding it on this lane breaks the renderer instead of repairing it.

Indium also supplies FRAPI for other Fabric Rendering API consumers (Continuity, and many decoration mods). A Chipped CTM failure on Fabric is therefore one instance of a general "Fabric Rendering API implementation missing under Sodium" class, not a Chipped-specific defect.

**Forge 1.18.2 — ConnectedTexturesMod (CTM)**

Chipped's Forge releases made CTM a *required* dependency. Athena is not part of the 1.18.2 Forge lane at all (Athena for Forge appears in later 1.20-era lanes). Chipped CTM on 1.18.2 Forge therefore routes through Chisel-Team's ConnectedTexturesMod.

That lane has a documented history of connected-texture resolution and display-glitch trouble on Chipped blocks, and the CTM tracker has long-standing 1.18.2 Forge crash reports around its model-connection path and the 1.18.2 Forge update. Treat Chipped↔CTM as an actively fragile boundary on 1.18.2.

Symptoms that discriminate the branches:

| Observation | Likely branch |
|---|---|
| Solid blocks fine; translucent/alpha-masked variants invisible | renderer translucency sorting disabled |
| Block collides and casts shadow but no model face | CTM/FRAPI geometry never emitted, or cullface path |
| Invisible only when adjacent to certain copycat/framed blocks, orientation-dependent | CTM library behaviour on non-standard neighbours |
| Works in singleplayer, fails on the server | client pack parity, not the block |

## Step 4: report and hand back the decisive test

State plainly which lane applies, which artifact you read, and which client artifact you could not read. Lead with the direct cause, then give the owner the smallest check that confirms it themselves — for a video-settings toggle, name the exact setting and the one-minute verification. Keep any pack-level config default as a separate candidate that needs its own approval before it ships to players; a client toggle and a pack-default change are different effects.
