# Agent wiki + web stack (2026-07-09)

## Decision: what is “the agent wiki”?

**Yes — Hermes-native:** Karpathy LLM Wiki skill (`llm-wiki`). Interlinked markdown under `WIKI_PATH`. Not Wiki.js.

**Also live for Nyx:** Postgres `venary_beta.velt_wiki_articles` full-text search via `vonix_*` tools. That is the low-latency public answer path; do not rip it out when adding markdown wiki.

## Layout (Vonix)

```
/opt/veltsupport/wiki/          # Hermes llm-wiki root
  SCHEMA.md
  index.md
  log.md
  mods/                         # pack-scoped mod pages (bulk export)
  modpacks/
  entities/ concepts/ ...       # curated later
  _meta/import-manifest.json
  README.md

/opt/veltsupport/scripts/export_llm_wiki.py   # DB → markdown re-export
/etc/systemd/system/veltsupport.service.d/wiki-path.conf
```

## Wiring WIKI_PATH safely

Prefer systemd drop-in over editing secret env files in-agent:

```ini
# /etc/systemd/system/veltsupport.service.d/wiki-path.conf
[Service]
Environment=WIKI_PATH=/opt/veltsupport/wiki
ReadWritePaths=/opt/veltsupport/wiki
```

Then `systemctl daemon-reload && systemctl restart veltsupport.service` and confirm with `systemctl show veltsupport.service -p Environment` (or process environ) for `WIKI_PATH=` only.

Trust-gate will refuse terminal commands that reference secret-bearing `.env` paths for read/cat — even when your intent is only to append `WIKI_PATH`. Use drop-ins or presence-only `grep -cE`.

## Re-export after jar-seed

```bash
python3 /opt/veltsupport/scripts/export_llm_wiki.py
# Uses json_agg from approved velt_wiki_articles → mods/*.md + modpacks/*.md
chown -R veltsupport:veltsupport /opt/veltsupport/wiki
```

index.md is compact (pack coverage + sample); full catalog is the filesystem under `mods/`.

## Optional web UIs (not Hermes core)

| UI | Compose dir | Bind | Public host intent |
|----|-------------|------|--------------------|
| BookStack | `/opt/vonix-wiki` | 127.0.0.1:6875 | cut over `wiki.vonix.network` (nginx currently Wiki.js :3210) |
| AnythingLLM | `/opt/vonix-rag` | 127.0.0.1:3001 | new hostname (e.g. kb.*) — **not** `ai.vonix.network` (VonAI) |

BookStack first-run: linuxserver image migrations; create admin via artisan; API token for bulk page import (future). APP_KEY must be valid `base64:` + 32 raw bytes.

AnythingLLM: can point at host Ollama; UI setup still required for workspace + ingest of `/opt/veltsupport/wiki` or SQL dumps.

## Wiki.js status

Legacy Wiki.js 2.5 remains on :3210 until BookStack cutover. Bot never read Wiki.js as primary — only a partial public mirror. After BookStack import + nginx switch, stop `wikijs.service` only when content is verified.

## Operator preference

When asked “isn’t there a wiki for agents/Hermes?” answer **llm-wiki first**, then explain Postgres FTS for Nyx, then optional BookStack/AnythingLLM as human frontends — not the reverse.

## Reconciling the markdown tree against Postgres

The markdown tree is a *derived* layer and it drifts behind the table. Reconcile by **slug**, not by count or by date:

1. Export the approved rows (`status='approved'`) as JSONL and hash the file. That snapshot is the evidence; keep it under `raw/`.
2. Build a slug map of the markdown tree from each page's frontmatter `slug:` field. Any page whose row is approved but whose slug is absent from the tree is a missing article; any page whose slug has no approved row is an orphan. Both are failures, not cosmetics.
3. Classify the missing rows by **slug family**, because each family needs a different destination folder and a different link target:
   - `modguide-*` → cross-pack deep-research guides (no single pack)
   - `quest-<pack>-*` → pack-scoped progression chapters, one subdirectory per pack
   - `server-*` → server/pack identity research
   - `modpack-*` / `mod-*` → the existing corpus
4. Add only the missing pages and rebuild only the declared navigation/metadata files; leave every downloaded article page **byte-identical**. Verify that with a per-file hash comparison, not a spot check.
5. Regenerate `index.md`, `log.md`, and `_meta/import-manifest.json`, and record in the manifest which paths are non-article files.

### Navigation pages are invisible unless `index.md` links them

The documented query path is *read `index.md` first, then drill in*. A generated navigation page that only a page footer links to is effectively unreachable through that path, so the caller never learns the new content exists. Every generated navigation page must appear as a list entry in `index.md`, and `index.md` must enumerate the added groups explicitly.

### Two freshness traps when reading the export

- **The export script's own freshness fields lie.** If the generator sets `created:` to the source row's date and `updated:` to the export date, then `updated:` describes when the export ran, not when the content last changed and not what is newest. To find the newest content, read the max `updated_at` **from the database**, not from the frontmatter.
- **The documented re-export command may not match the installed script.** Before quoting a re-export command from a reference or README, confirm the named script actually exists on the host and that its read path still works against the current database. A generator whose stated purpose is “export approved rows into markdown” but whose read path is broken will silently produce nothing, and an unchanged `index.md` will look like “nothing to update” rather than a failure.

### Do not infer the runtime read path from the article count

A populated table makes the bot look trained even when nothing reads the markdown tree. Confirm the agent's enabled **toolsets** include a file-reading tool before claiming the wiki affects answers — a `file` toolset absent from `toolsets:` means `WIKI_PATH` is set and read by nothing, and the only live answer path remains the database-backed retrieval tool. Report page count, runtime read path, and per-server coverage as three separate claims.

## Deploying a reconciled tree (additive)

Reconciling locally is not deploying. When the owner authorizes the effect, prefer the additive path — it adds the missing articles without rewriting the existing corpus:

1. Verify the candidate artifact's SHA-256 **on the target host** after transfer; never trust that the transfer carried the right bytes.
2. Back up the live tree first, then assert the backup's file count equals the live count before touching anything.
3. Stage the artifact to a temp directory and assert its file count against the manifest.
4. Copy only the newly-added directories, then overwrite only the declared navigation/metadata files. `chown` the result to the service user.
5. Read back with a predicate that separates the two classes: **declared rewrites** (the navigation/metadata set you were authorized to replace) versus **unexpected changes**. Assert the declared count is exactly the expected number and that unexpected changes are zero. A blanket "nothing changed" comparison reports the authorized rewrites as failures — that is a broken check, not a broken deploy.
6. A content-only change needs no service restart when nothing reads the tree at runtime; record the restart decision rather than performing one for ceremony.

### Resolve generated filenames from the manifest, never hardcode them

Generated artifacts embed the generation date in their filename. A spot-check that hardcodes a date becomes a false blocker the moment generation crosses midnight — and a date rollover is not a deploy defect. Read the path out of `_meta/import-manifest.json` and assert against that value.

### A failed post-check does not prove a failed mutation

A deploy wrapper that copies successfully and then exits non-zero on a bad assertion has **already performed the effect**. Do not re-run the mutating wrapper — a second run re-copies and can compound. Reconcile the resulting state with a separate read-only verification script instead, and repair only the assertion.

### Non-article markdown must be declared, and gated

An undeclared slug-less `.md` inside the wiki candidate is indistinguishable from a page silently created outside the slug map, and a read-only reviewer will correctly block on it. Emit the complete non-article path list (schema, index, log, README, generated reports) into the manifest, and add a gate that fails closed on any `.md` outside `_meta/` lacking a frontmatter `slug:`. Prove that gate is non-inert by injecting a slug-less page into a throwaway copy and confirming it goes red.

### Backfill research should key on the exact live identity

When commissioning new research for a pack, hand the worker the **live** server name, version string, loader, and pack slug as authoritative, and tell it explicitly that a published web version may differ — otherwise it will write a page asserting the upstream release while the server runs something else. Version notes that contradict the live server are a support-answer defect that the "never invent facts" rule cannot catch, because the stale value is asserted with full confidence. Rectify the live values from `mc_servers` (`name`, `version`, `modpack_name`) before briefing, and note that `modpack_name` can be NULL for a registered server, which breaks the pack-identity join.
