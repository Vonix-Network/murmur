# Live pack-version reconciliation

Use when a modpack's version must be asserted to players or written into the wiki, and the DB string, the upstream release, and the installed files may disagree.

## Three layers, reconciled separately

| Layer | Where | Authority |
|---|---|---|
| Registry string | `mc_servers.version` | What the bot reads and repeats; hand-maintained, therefore drift-prone |
| Upstream release | CurseForge/Modrinth project + file list | What actually exists to install |
| Installed files | Panel `/mods`, install marker, boot log | What the server is *actually running* |

Never promote one layer's value into another's claim. "The DB says X" is a statement about the DB. "Upstream publishes X" is a statement about upstream. Only filesystem/boot evidence supports "the server runs X".

## Hand-maintained version strings get transposed

A registry string is typed by a human. Before treating a live-vs-upstream mismatch as a real version gap, test for **token transposition**: `V6.6.54b` and `V6.6.5b4` differ only by character order and are the same build. Check the upstream file list for the *upstream* spelling before reporting a version the pack never shipped, and say plainly when the live string is a transposition of a real release.

## Compare like-for-like: a server pack is not a client release

A distribution can publish **two** artifacts per release — a client release and a server
pack — and they do **not** carry the same mod set. Measured: 264 files in the client
release against 220 in the server pack of the *same* build, because a server pack strips
client-only mods and adds server-side ones (chunk pregeneration, memory sweeps, movement
smoothing). Diffing client-against-server manufactures dozens of phantom "mods only in one
side" and will wrongly report that a corpus needs a re-ingest.

Before diffing, state which two artifacts you hold. If you only have one of the pair, say so
and stop — the diff is meaningless.

## One server artifact per cycle: a higher suffix is not a newer cycle

A server pack is frequently uploaded **days after** its client release and may carry a
higher suffix for the same cycle (`…-1.1.3b` client, `SERVER PACK-1.1.3b2` server, published
six days later). The suffix difference is a repackaging, not a new release. Two consequences:

- **Do not report "the KB is behind upstream" from a suffix mismatch alone.** Check whether
a server artifact exists for the exact release; when it does not, the newer-suffixed server
pack *is* the server-side build for that release.
- **A stale registry string is still a real defect** — correct it, but correct it *on owner
  confirmation*, and record the pack-vs-server distinction in `packmeta` rather than leaving
  two contradicting version strings that each look authoritative.

## Closing a version gap by proving the modset equivalent

When the owner names a version and the only artifact you can fetch is a differently-suffixed
one, the gap can be closed **without re-ingesting** by quantifying the manifest delta:

1. Load `manifest.json` from both artifacts.
2. Compare `(projectID, fileID)` pairs — not filenames, which can be renamed.
3. Report: how many pairs are identical, and what the diffs are.
4. For each differing project, say **which side is newer** — CurseForge fileIDs increase
   monotonically, so a larger fileID is a later upload.
5. Judge by consequence: if the newer side is client-only (minimap, world map, client port
   libraries), no player-facing server fact is stale and no re-ingest is needed.

Measured: 205 of 211 shared projects identical, five diffs all client-side, one where the
ingested side was *newer* — so the corpus was already correct. A diff of this shape is a
publishable answer; "the versions differ, so it might be wrong" is not.

## Read the store's own phrasing out of the DB, do not retype it

Pack and server display names in the DB can contain double spaces or other artifacts (`Claws of  Berk`). When a name is going to be matched by tooling or quoted to players, extract it from the live row and vote on its exact bytes. A retyped name that "looks the same" silently breaks joins and lookups.

## Version-bearing mod artifacts are install evidence

When the install marker file is unreadable, the strongest available signal is the jar set:

- filenames that embed the game/loader line (`*-neoforge-26.1.2-*.jar`);
- `minecraft_version_range` inside `META-INF/neoforge.mods.toml` / `fabric.mod.json`;
- presence or absence of a mod that a *specific* release added or removed.

These prove the **loader/game line**, and only sometimes the pack release. A pack upgrade frequently leaves every same-line mod jar byte-identical, so no per-mod marker distinguishes release N from N+1 — do not manufacture a release claim from generic same-line jars.

When the discriminating artifact cannot be read, report the **gap**, not a guess: state which layer disagrees, which artifact would settle it, and what is blocking that read. "The DB says v2, the owner says v6, and I could not read the install marker" is a complete and useful answer; picking one is not.

## The wiki version-note is a drift trap

Modpack wiki articles embed a line of the form `> **Live Vonix version note:** Live Vonix version as of <date>: <loader> <version>`. This is the single most player-visible stale fact on the page, because the bot cites it with confidence and it *looks* authoritative.

When version differs, correct **the note and any body text asserting the same version** in the same edit. A page whose note says one version while its body still discusses an older one is worse than either alone — it reads as two sources corroborating a wrong number. Sweep the body for the old version string, the old loader build, and any dependency versions that move together with the pack release.

## Correct version drift where the bot actually reads it

Fixing the markdown page does not fix a stale `mc_servers.version`, and vice versa. Runtime answers come from the database/Postgres path; the markdown tree is the agent layer. A version correction is not done until every surface the bot can read agrees, or the disagreement is explicitly reported.

## Owner correction versus registry value

A direct owner statement about what they run outranks a stored string, but it does not overwrite the record silently. The correct action is to verify, then reconcile the surfaces — and where verification is inconclusive, say so and name the exact artifact that would close it. Never quietly rewrite a version field to match an owner claim you could not verify, and never defend a stale string against an owner who administers the hardware.
