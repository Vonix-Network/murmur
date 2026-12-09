# Deploying a wiki corpus change to the live engine

The wiki is served from a markdown tree that is **loaded once at boot**, by two separate
services. A corpus change therefore has a deployment phase with its own failure modes,
separate from authoring the pages correctly.

## Why both services

| service | surface |
|---|---|
| `nyx` | Discord |
| `nyx-control` | website/admin `/chat` on loopback |

Each loads its own `WikiRecall` index. Restarting only one leaves the other answering from
the previous corpus, which surfaces as "the page works for some users but not others" — a
symptom that looks like caching or permissions and is neither.

```bash
systemctl restart nyx && systemctl restart nyx-control
sleep 15
for u in nyx nyx-control; do
  journalctl -u "$u" --since '2 min ago' | grep 'local corpus loaded' | tail -1
done
```

Boot costs ~15–20 s on a small host. Confirm BOTH lines print the expected `pages=N`; a
missing or stale line means that surface is still on the old index.

## A corpus swap is a REPLACE, not an addition

Installing new pages next to the ones they supersede leaves both active: the old page is
still searchable, still contributes its tokens to the index, and still wins on length for
keyword-heavy queries. Never leave a superseded mega-doc in the tree "just in case".

Sequence:

1. **Count** pages before (`find "$WIKI" -name '*.md' | wc -l`) and check the cap. Past the
   cap the loader truncates silently and deterministically by sorted path.
2. **Back up** every page the batch replaces, preserving paths, into a timestamped dir.
   That dir IS the rollback.
3. **Delete** the replaced pages from the indexed tree.
4. **Copy** the replacements in.
5. **Recount** and assert no page exceeds the read cap.
6. **Restart both** services and confirm the load line.
7. **Probe** the questions that were failing, then one from an unrelated pack.

Keep the backup directory **outside** `NYX_WIKI_PATH` — anything under the wiki root is
indexed as corpus, so a backup kept there becomes duplicate, competing content.

```bash
WIKI=/opt/veltsupport/wiki
BACKUP=/root/<project>-backup-$(date +%Y%m%dT%H%M%S)
mkdir -p "$BACKUP"
# back up, preserving relative paths, then remove from the tree
while IFS= read -r f; do
  rel="${f#$WIKI/}"; mkdir -p "$BACKUP/$(dirname "$rel")"; cp -p "$f" "$BACKUP/$rel"
done < <(find "$WIKI" -name '<prefix>-*.md')
find "$WIKI" -name '<prefix>-*.md' -delete
cp /staging/*.md "$WIKI/<dir>/"
```

## Rollback

```bash
rm -rf "$WIKI/<new-dir>"
cp -r "$BACKUP"/* "$WIKI/"
systemctl restart nyx && systemctl restart nyx-control
```

State the rollback command in the deployment report. A runbook that cannot be reversed in
one paste is not a runbook.

## Verify against the answer, not the page count

The deployment is not done when `pages=N` looks right. It is done when the questions that
used to fail now answer correctly, with the cost profile expected:

- answers correct on the previously-failing question set
- `tool_count=0` and `rounds=1` if the change was meant to reach the **prefetch** path
- a high cached-token share (stable prompt prefix)
- one unrelated-pack question still correct

The last item catches displacement: adding pages can change DF and length normalisation
enough to move an existing answer, which a single-topic test cannot see.

## Postgres-side drift

If article rows were also written, reconcile them against the tree by **leaf slug** (files
carry a directory prefix, rows do not). Pages with no approved row and rows with no page
are both findings, but normalise first — index/meta files legitimately have no row, and a
raw count difference reads as drift that is not there.

**Do not conclude that `velt_wiki_articles` is unread.** It is unread by the *in-process
prefetch* lane, but it is the **only** store behind `vonix_wiki_search` / `vonix_wiki_get`
(the MCP tools in `/var/www/VenaryService/server/modules/velt-mcp/tools/wiki.js`).
`wiki.js` states it outright: "`velt_wiki_articles` is the source of truth for both the
public wiki and Velt." So a tree-only edit fixes prefetch and leaves every tool-backed
answer stale, and a row-only edit does the reverse. **A corpus change is two writes.**
Assert both after every refresh: tree slug set == approved row slug set, and one probe
question per lane.

Rows can be archived rather than deleted when a page is superseded (`status='archived'`
leaves history and drops the row out of retrieval), but the tree file must still be
removed — an archived row next to a live file is a half-applied refresh.

## Bulk page regeneration: generate from the live source, not the old pages

When a corpus has rotted (stale versions, placeholder bodies), regenerate rather than patch.

**Inventory cheaply.** Compress the trees server-side and diff one archive
(`POST /files/compress {"root":"/","files":["config","kubejs"]}`) instead of walking
directories through the API. A recursive `/files/list` walk trips rate limits on empty dirs
and returns a partial tree with `GAVEUP` lines that reads as complete.

**Normalise before declaring a config delta.** On one pack, 578 of 5,235 shared config files
had differing sizes, but after CRLF normalisation 379 were whitespace-only and 190 were
opaque payloads — **7 were real**. The raw number describes a 578-file change that does not
exist.

**Operator-added files are a separate corpus from the distributed pack.** Diff the live
manifest against the pack archive. Network-written mods present on the server but absent
from the pack have no page from any pack-derived generator — and they are exactly the ones
players ask about. Author those by hand; a generator will never produce them.

**Discard author placeholders.** A `mods.toml` description reading `HELLO`, `TODO`, or
`TEST` is not a fact. Filter it at extraction; publishing it makes the bot assert nonsense.

**Assert `generated ∩ removed == ∅` before building the SQL.** Two slug sets computed from
different sources (generated-from-pack, remove-from-database) silently overlap, so the page
is written and immediately archived. Arithmetic closing (`update + insert == generated`,
`update + remove == existing`) does **not** catch a self-cancelling pair — test the
intersection explicitly.

**Staged SQL carrying its own `BEGIN`/`COMMIT` cannot be dry-run.** `\i file.sql` inside
`BEGIN; … ROLLBACK;` **commits**, because the file's own `COMMIT` ends your transaction and
the gate silently applies. Strip `BEGIN`/`COMMIT` from the staged files and let the caller
own the boundary. The tells are `WARNING: there is no transaction in progress` and
post-rollback counts that did not return to pre-state.

**Probe with values that cannot pre-exist.** `max(status)` on a text column returns
`archived` because it sorts after `approved`, so a freshly approved row reads as archived.
Use `status = 'approved'` equality, a body length, or a substring — never an aggregate the
old state can satisfy.

**Stamp a bulk write with its own `updated_by`.** It makes the change set countable
(`where updated_by='<refresh-tag>'`), lets a later run find and reverse exactly its own
rows, and separates your refresh from pre-existing archives.

**A same-named artifact whose every byte differs is not a version bump.** A jar matching
live's filename and manifest version exactly, with every class CRC different, is an
unlabelled rebuild. Keep the live binary and report the ambiguity; only a version string,
changelog, or author confirmation distinguishes a rebuild from a regression.

**Check `df -h /tmp` before staging bulk files.** A full tmpfs truncates a tar extract to
zero bytes while the parent path still exists. Verify an extract by reading a known file,
not by trusting that the path appeared.
