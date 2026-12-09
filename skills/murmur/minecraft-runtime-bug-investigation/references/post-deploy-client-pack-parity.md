# Post-deploy client-pack parity and visual-regression triage

Use when players report rotated, split, missing, or malformed visuals after a Minecraft modpack update.

First separate client-pack/render mismatch, server runtime failure, and persisted world/block-state mutation. Read the fresh server log and correlate complaint times with Forge handshake signatures: `mismatched mod list`, `rejected their client side version number`, `mismatched mod channel list`, `Client has mods that are missing on server`, and `Server has additional mods`. Exact channel IDs and player names are direct parity evidence.

Compare active and retained predecessor mod filename sets and exact hashes for relevant JARs. Distinguish intentionally client-only mods from server-required companions. A changed custom companion with client mixins or network channels deserves an exact-client A/B test before any rollback or world repair.

Have one player use a fresh complete client instance for the exact deployed pack. Do not selectively copy JARs or delete configs blindly. If the symptom disappears, classify it as client parity/render mismatch. If it persists, obtain exact coordinates and a screenshot, then inspect server-side block/entity data read-only. Keep unrelated malformed-config, missing-class, database, and Java-lane errors separate from the visual finding.

For invisible, translucent, see-through, or mis-sorted modded blocks specifically, read the client renderer options and map the connected-texture library for that loader before proposing a cause: see `client-render-config-and-ctm-stacks.md`. A renderer's non-default translucency-sorting setting and a loader-specific CTM library (Athena on Fabric, ConnectedTexturesMod on Forge 1.18.2) are the two families that explain this symptom class.
