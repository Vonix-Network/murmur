# Candidate activation and exact pack-identity gates

Use this reference for a public Velt/Nyx knowledge candidate that changes MCP handlers, wiki retrieval, mod research, or pack-indexed data.

## Candidate/runtime activation gate

A source candidate is not live merely because it exists under the service working directory.

Record, without secrets:

- repository root and exact service unit;
- source HEAD plus scoped candidate file hashes;
- tracked/untracked dirty-tree scope;
- service `WorkingDirectory`, `MainPID`, process start/active-enter time;
- candidate file mtimes/hashes;
- live health and authenticated tool-registry output.

If candidate files were written after the running process started, classify runtime activation as **stale/unverified** until a separately authorized restart or isolated release cutover occurs. A health `200`, active systemd state, or database connectivity does not activate changed JavaScript modules.

If the service runs directly from a dirty editable tree, do not describe a scoped candidate as immutable or safely deployable. Stage only the exact reviewed files into an isolated release, or obtain explicit authority for the full tree. Preserve unrelated user changes.

## Exact pack identity matrix

For every current `mc_servers` row, join by exact stable identity where possible:

- `mc_servers.id`, display name, version, loader, and modpack name;
- public mod inventory by `mc_server_id`;
- wiki articles by `related_mc_server_id` and approved status;
- item, recipe, and worldgen rows by exact `pack_slug`/`pack_name`;
- source artifact identifier and evidence hash.

Do not infer that `Better Minecraft 5` covers `Better Minecraft 6`, that a historical `Wings` artifact covers a current Wings server, or that a similarly named pack is equivalent. A current server with zero exact rows is a fail-closed coverage blocker.

Structured-data freshness must be reported separately from source coverage. A large row count with an old `updated_at` date is stale evidence, not current-pack proof.

## Deep research acceptance rubric

A modpack page or priority mod page is deep only when its pinned version/loader context and sources support the user-facing sections below:

- overview and gameplay loop;
- installation/server context and exact pack binding;
- progression or first-use sequence;
- key items, blocks, entities, and acquisition;
- recipes or recipe-lookup guidance;
- common how-to questions;
- dependencies and compatibility;
- troubleshooting and known failure modes;
- pack-specific restrictions, integrations, or differences;
- inline source URLs, source kind, freshness, and evidence hash.

A jar filename list, generated inventory page, item/recipe row count, or embedding count is useful extraction evidence but does not satisfy this rubric. External/reference-only mods must be labeled as such and must never be presented as installed on a Vonix server.

## Runtime probe minimum

After activation, run fresh bounded signed probes for:

1. wiki search and article get;
2. exact current-server modpack inventory;
3. mod search/info;
4. item search;
5. recipe search;
6. where-to-find/worldgen lookup.

Each result must be complete, structured, tenant-safe, and bound to the expected server or pack. Keep invalid-signature and unknown-tool negative checks. Do not claim acceptance from source tests, registry source inspection, or worker prose alone.

## Research-source fallback

If the approved web search/extraction route is unavailable, do not fabricate missing pack pages from neighboring packs or generic popular-mod knowledge. Continue only with exact local/live artifacts and mark external-source-dependent sections `needs-research`; otherwise report the source route as a blocker.
