# MEMORY / USER / SOUL consolidation

Use when the owner asks to review, consolidate, optimize, or relocate always-on memory so weaker models can follow it, or when MEMORY/USER contain runbooks that belong in skills.

## Ownership matrix

| Store | Owns | MUST NOT contain |
|---|---|---|
| `SOUL.md` | Identity, safety, trust, evidence, effect law, short always-on operating rules | Path catalogs, session task logs, credential values, long procedure trees |
| `USER.md` | Stable owner prefs: tone, reporting, review-cost, product routing preferences | Ops maps, skill runbooks, one-off task state |
| `MEMORY.md` | Compact durable facts and **skill pointers** | Runbooks, routing essays, skill-curation procedures, cryptic undated codes without labels |
| Skills + `references/` | Procedures, host maps, version traps, tool gotchas, domain detail | Always-on prompt bulk that every session needs only as a one-line pointer |

## Weaker-model rewrite rules

1. Prefer short labeled lines over dense abbreviations.
2. Every fact that is really a procedure MUST become a skill pointer: `load skill X` / `skill_view(name='X')`.
3. Keep only facts that still matter next week and are expensive to rediscover.
4. IF content already lives in a skill, THEN delete the MEMORY duplicate and leave a one-line pointer (or nothing if the skill trigger is obvious).
5. IF a MEMORY line mixes prefs + ops, THEN split: prefs → USER, ops → skill, leftover fact → MEMORY.
6. Target shape: plain language a weaker model can act on without decoding operator slang.

## Classification procedure

1. Inventory every MEMORY and USER block.
2. Label each block: `keep-memory`, `keep-user`, `move-skill`, `move-soul`, `delete-duplicate`, `stale`.
3. For each `move-skill`, name the owning skill and whether content is new or already present.
4. Back up MEMORY/USER/SOUL and any skill files before mutation.
5. Move missing content into the skill first; then rewrite MEMORY/USER; only then add a tiny SOUL ownership note if needed.
6. Measure with `hermes prompt-size --json` before/after. Static char drop is assembly evidence only, not provider $ savings.

## Host-scope filter (do this BEFORE merging memory from another profile)

Memory from another profile is a set of claims about a host, not portable truth.
Merging it verbatim makes the agent confidently wrong about paths, services, and
capability on the machine it is actually running on.

1. Establish the CURRENT host identity first: `hostnamectl`, `uname -sr`, the
   primary non-loopback IPv4, and whether `/mnt/c` exists (its absence means
   native Linux, so no `C:\` path from another profile can be valid here).
2. Classify each source block `durable` or `HOST-SCOPED`. Treat any block naming
   absolute drive paths, a different OS, PowerShell/terminal conventions, or a
   machine-specific install location as `HOST-SCOPED` until verified on THIS host.
3. Verify host/service claims against live state before adopting them —
   `systemctl is-active`, a listener check (`ss -ltn`), a path existence test, a
   bounded SSH probe. A memory claim is a hypothesis; the live host is the answer.
4. Merge `durable` blocks. For `HOST-SCOPED` blocks, put the verified facts in the
   owning skill and keep only a one-line pointer in MEMORY, or drop them.
5. When a source claim contradicts live state, record the verified truth and fix
   the owning skill. Do not carry the stale claim forward as a hedge.

A single source profile can be internally mixed: host map, secrets policy, and
routing doctrine are durable, while its GUI paths, backup drive letters, and
shell conventions are not. Split the profile, not the file.

### Contradiction and staleness checks

- Diff the two stores for the same topic. Where they disagree, resolve by live
  evidence, never by mtime or by which file is larger.
- A service named as "live" in memory may be `failed` for days. `systemctl
  is-active` plus a listener check is the only acceptable proof of liveness; a
  doc, a prior report, or another profile's memory is not.
- Memory that routes work to a host which is decommissioned is an operational
  trap, not just stale text. Grep memory and the owning skills for every host and
  credential route, and confirm each target is still reachable.
- Missing capability is not a memory defect. If a tool is absent from every
  reachable host, record the verified state and the working alternative in the
  owning skill; do not encode "tool X is broken" as a durable rule.

## Budget reality

MEMORY and USER have hard character caps, and a merge that adds blocks usually
overflows. Sequence the work so overflow is visible early:

1. Measure both files before writing.
2. Prefer consolidating near-duplicate blocks and replacing multi-clause prose
   with one tighter clause, rather than deleting whole distinct facts.
3. Keep the count of `§` separators consistent with the block count — a patch
   that joins two blocks leaves a separator inside a sentence, which silently
   corrupts the store.
4. Re-measure after each write and confirm the final size is inside the cap.

Do not leave a store over budget and rely on a later session to trim it; the
runtime rejects further additions while it is over.

## Common misplacements (from live ops)

| Bad MEMORY content | Correct home |
|---|---|
| Full model routing essay | `SOUL.md` topology + skill `hermes-model-routing` |
| Skill curation closure gates | skill `skill-library-curation` |
| Hermes path layout / `/hermes-env` / terminal false-blocks | skill `hermes-agent` |
| Project/path catalogs | skill `project-locations` / `vonix-network` |
| Fleet dry-run + skip server IDs | skill `pterodactyl-game-server-ops` |
| VG/BMC6 loader generation mismatch | skill `vonix-mod-generation-fleet-stage` |
| Discord bot identity (admin vs DaPanel) | skill `discord-panel-dev` / `venary-discord-bot` |
| Nyx runtime map | skill `nyx-management` |
| Review-cost preference (Luna routine; Sol/Opus high-risk only) | `USER.md` |
| Development Completed channel / mistake handling | `USER.md` |

## Token-efficient execution

When the active parent model is expensive (Sol/Opus) and the work is large multi-file rewrite:

1. Parent writes a compact plan packet with ownership matrix, already-done list, exact paths, gates, and stop rules.
2. Parent dispatches Luna/Codex as candidate builder with `notify_on_complete` and no polling.
3. Parent runs deterministic gates on return; does not claim acceptance.
4. Do not re-implement bulk edits in the expensive parent session unless Luna is unavailable or the change set is tiny (≤2 small files).

## Done when

- Every moved rule has an affirmative home.
- MEMORY/USER contain no runbooks that skills already own.
- Every merged block is either verified against the current host or explicitly
  scoped to the host it describes.
- No source claim contradicts live state without the verified truth being recorded
  in the owning skill.
- Both stores are inside their character caps with separators intact.
- Backups and prompt-size before/after are recorded.
- No credential values were copied into memory or skills.
