# Taking a live pack from version N to N+1 in the KB

Use when the owner says the server has been updated ("we're on 1.1.3c now, make sure the KB
reflects it"). This is the **mutation** pipeline; use
`live-pack-version-reconciliation.md` when you only need to *assert* which version is live.

Order matters: the wrong sequence produces a corpus that reads new data through old
structure, or an index that silently truncates.

## 0. Pin the exact artifact before touching anything

The version string is not the artifact. Get the server-pack download URL from the owner or
the project's file list, then record: file id, byte size, pinned-file count, loader build,
and Minecraft version. Diff `manifest.json`'s `(projectID, fileID)` set against the version
you already ingested and print three lists — added projects, removed projects, and
same-project-different-file — before generating anything.

That delta is the answer to "what changed" and it feeds every later step. For the removal
and addition projects you have no local metadata for, resolve `projectID` through the
CurseForge project page (the slug redirects) and record mod id, display name and version.

## 1. Extract, then compare rows per corpus — not totals

Extract the new pack into the SAME shape as the previous ingest (reuse the extractor with
its root paths repointed, so the two runs are comparable). Then diff row counts per corpus
and report deltas with signs:

```
items      old=11057  new=11005  delta=-52
quests     old=2141   new=1822   delta=-319
config     old=13601  new=14103  delta=+502
```

**A big negative delta is a content finding, not a bug** — in a structural update the pack
author deletes chapters and replaces them with a different system. Name what disappeared and
what replaced it. A quest-book restructure (54 chapters → 24, 1,041 quests → 717, per-race
progression chapters replaced by a prestige system) is exactly the kind of change a player
will ask about first.

## 2. Load in dependency order, then PRUNE, then rebuild derived

```
items + recipes  →  reference corpora (quests/tooltips/loot/config/mods/…)  →
id-backfill passes  →  prune ids absent from the new manifest  →  rebuild the
materialized view  →  verify a NON-EMPTY facet count per pack
```

Two failures are guaranteed if you skip a step:

- **No prune leaves the previous version's rows answering lookups.** The loaders are
  first-writer-wins (`ON CONFLICT DO NOTHING`), so a removed mod's ids survive forever.
  Compare `live count` against `extracted count` and delete the difference.
- **A view rebuilt before its inputs reports zero, not an error.** A tooltip reload nulls
  `registry_id`, and the item card built from it drops its effects facet to 0 while every
  structural check still passes. Re-run the id-backfill passes after loading, then rebuild.

Id lists go into psql through a temp table + `\copy` from a file. Passing a real id list on
the command line fails with `Argument list too long`.

## 3. Regenerate pages by PREFIX, replace — never patch on top

Group the corpus into page prefixes (`entity-*`, `quest-*`, `unlock-*`, `config-*`,
`settings-*`) and replace each prefix wholesale:

```bash
find "$WIKI" -name 'entity-*.md' -delete
find "$WIKI" -name 'quest-*.md'  -delete
cp "$STAGE"/*.md "$WIKI"/
```

Prefix ownership makes replacement safe and rollback simple: the backup is one tarball, and
re-running the install is idempotent. Deleting only the prefixes you regenerate leaves
hand-written pages (`stextras-*`, per-mob pages, the pack page) untouched — count them
before and after to prove it.

**A shrinking prefix is a finding to verify, not a bug to hide.** Regenerating produced 74
`unlock-*` pages against 394 before, because the 326 race-gate chapters no longer exist. Check
what the removed pages contained before treating the loss as damage: those 394 pages each
carried a single quest id and no guidance, so replacing them lost nothing. Had they carried
real instruction, the correct move would have been to source that knowledge elsewhere first.

## 4. Update the tiers that do NOT come from page generation

Four surfaces drift independently of the tree and each needs its own edit:

| surface | edit |
|---|---|
| `mc_servers.version` | the registry string the bot quotes |
| `velt_mod_inventory` | re-load so versions and the jar list move |
| `velt_mc_packmeta` | file id, loader, MC version, mod count, chapter count |
| `velt_wiki_articles` | version strings in article bodies, plus any article asserting structure |

For the article lane, replace the version strings AND regenerate the articles that carry
structural counts (pack overview, quest chapters, mod list) — a body still claiming the old
chapter count is a second contradicting source. Then assert zero rows still match the old
version string or old file id.

## 5. Publish a player-facing update page

Every pack update gets a community-safe page in `updates/` (schema type `update`) plus its
row, linked from the pack page and `index.md`. Write what changed in player terms and what
to check if something looks stuck — that page is what answers "did it update" and "what
changed", which a changelog cache for this pack may not cover at all.

## 6. Restart both units, then prove it three ways

```bash
systemctl restart nyx-control; sleep 4; systemctl restart nyx; sleep 18
journalctl -u nyx -o cat --since '-2 min' | grep -E 'local corpus loaded|READY as bot'
```

A corpus change is a boot-time reload, so the page count on the FRESH line is the proof the
tree was read. Then:

1. **Readiness gate** under the unit's own env — `knowledge corpus N pages`, `READY`.
2. **Targeted probes** for the facts that changed: new version, new counts, the system that
   replaced the removed one, and the question from the ticket that started it.
3. **A scored eval** over a dozen canonical questions per pack, scoring only the gate's own
deflection line so honest negatives count as passes.

A green readiness gate plus a page count proves the tree loaded; it does not prove the new
facts are retrievable. Both, or you have shipped a hypothesis.

## Keep the report honest about what you could not verify

State plainly: which corpus rows were pruned, which prefixes shrank and why, which surfaces
were corrected, and what remains open (a jar that will not download, a corpus with no rows for
this pack, per-player state you cannot see). A re-ingest report that only lists counts invites
the reader to assume everything else is current.
