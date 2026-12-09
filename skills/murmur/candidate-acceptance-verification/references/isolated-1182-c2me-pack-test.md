# Isolated 1.18.2 C2ME + Claws of Berk pack-test gates

Use when verifying a 1.18.2 Forge Threaded Horizons / C2ME port against official Claws of Berk Server 3.2.1.

## Do not use live HTTYD

Live Pterodactyl HTTYD (`Wings of Berk` `9d78d4e1`, `Isle of Berk` `a0b7f085`) is Minecraft **1.21.1 NeoForge**. It cannot load the 1.18.2 Forge artifact. Stand up an isolated local dedicated server instead. Client Pterodactyl API cannot provision a new instance here.

Official pack: CurseForge `new-berks-dawn` file **8609924** (`ClawsOfBerk+Server-[3.2.1].zip`, Forge 40.3.12). Inject the exact pinned Threaded Horizons JAR. The pack has no C2ME.

## Canary / Lithium family

Canary 0.3.3 redirects CompoundTag HashMap allocation and injects blocking `ServerChunkCache.getChunkOffThread`. Successor C2ME must skip NBT mixins and apply the Lithium-family ASM workaround via early `FMLLoader.getLoadingModList()`. A manual `mixin.alloc.nbt=false` is not candidate proof.

## Fresh world ≠ existing world

A quiet fresh-world join is **not** retained-world proof. Independent Sol on pin 020 returned `BLOCKED` / `INSUFFICIENT_EVIDENCE` for existing-world use of JAR `09bfb0f8…` because the live pack run used older JAR `5b3bf438…` plus a manual Canary disable.

Before any existing world: keep the original untouched; verified disposable copy only; boot the **exact successor JAR** with default Canary; require logs that C2ME NBT mixins are skipped, no Canary redirect crash, no uncaught Threaded Horizons exception, then save + two clean restarts.

Owner IGN **OGPargon**. Pack-owned JSON/loot/recipe errors are not C2ME defects.
