# Shared KB seed + tenant agent skill depth

Use when owner asks whether agents are “pretrained” for Minecraft modding, demands Development Team / Server Manager depth, or runs a public knowledge-training wave after migration.

## Product truth (do not inflate)

| Layer | What it is | What it is not |
|-------|------------|----------------|
| Model weights | General LLM knowledge | Version-pinned Forge/Fabric/NeoForge literacy |
| Host Hermes skills (`minecraft-modding`, Multiloader, `forge-mod-maintenance-fork`) | Operator/Oro depth | Auto-installed into every tenant `HERMES_HOME` |
| Tenant baselines + method skills | Product agents’ standing procedures | Proof of live panel file/SFTP/build unlock |
| `kb_entries` / `shared_skills` | Tenant-agnostic platform learning layer | Full Modrinth/CF catalog dump |

**Do not pre-embed the whole catalog.** Design is hybrid: shared public method/metadata + per-tenant pack overlay. Online deep-research is valid for public facts (Modrinth, loader docs).

## Agent cards vs effectors (honest)

Designed roster: Orchestrator · Server Manager · Support · Moderation · Developer · Code Reviewer.

**Product-wired panel-mcp (current):** `list_servers`, `get_server_info`, `get_server_utilization`, `list_backups` (read), `send_power_action`, `send_console_command` (act).

**Not wired — fail-honest `blocked:effector`:** file tree R/W, backup create/restore, `sftp_*`, automated CF/MR pack mutators. **Developer terminal** stays locked until `scratch_manager_build_runner` + `trust_gated_sftp_effector` + `artifact_delivery_pipeline` (manifest). Do not invent success.

## Shared-KB Batch-1 recipe (proved on VonixWebserver)

1. **Model pick (Sol read-only):** hybrid — Grok 4.5 oversample draft; **Luna** curator; **reject** Terra alone / Grok alone / Sol-as-author for ceiling batches.
2. Grok discovery → `GROK-DISCOVERY-DRAFT.json` (~2× oversample). Parent offline validator.
3. Luna curation → fixed histogram candidates only (Batch-1: 16 mod_meta / 12 crash_signature / 12 howto / 8 fact). No `skill` rows in that batch.
4. Parent `validate_kb_seed_batch.py` PASS.
5. Sol sample review → may demand `apply_with_drops` for weak provenance.
6. APPLY only through **`promote_candidate`** (`scrubbed is True` literal) + `INSERT … ON CONFLICT (content_hash) DO NOTHING`. Requires `psycopg2`. Never print `DATABASE_URL`.
7. Scripts/paths (repo-relative): `.workflow/kb-seed-batch1/` — `validate_kb_seed_batch.py`, `apply_kb_batch1.py`, `upsert_shared_skills.py`.

Candidate acceptance ≠ live rows until APPLY. Owner may pin APPLY; Sol recommendation is not self-effect.

## Tenant method skill pack (provision-seeded)

Templates live under `tenant-runtime/templates/skills/`. `provision.py` seeds **all** `*/SKILL.md`. Usefully rights-sized pack includes:

- Baselines: orchestrator / server-manager / support / moderation / developer / code-review / industry-grade
- Method: `multi-crash-log-triangulation`, `chunk-deadlock-mixin-fix`, `architectury-multiloader-gate`, `mixin-reliability-and-debug`, `modpack-binary-search-and-rollback`, `jar-supply-chain-audit`, `server-manager-evidence-pack`, `developer-mdk-scaffold-checklist`
- Curriculum: `role-task-training`, `tenant-lesson-submit`, `minecraft-mod-core-development`, `minecraft-plugin-platform-boundary`

`runtime_health.py`: role baselines **required**; method skills reported as non-fatal `METHOD_SKILL_MISSING` blockers during rollout. Upsert templates into global `shared_skills` with `upsert_shared_skills.py` (YAML frontmatter descriptions with `:` must be quoted).

## Operator Hermes profiles (token-lean training packs)

Do **not** leave product profiles on full Hermes bundled defaults (apple/smart-home/media/mlops). Curated packs live under `/root/.hermes/profiles/{tectonic,webdev,vonix-ops}/skills` with `.no-bundled-skills` and `PROFILE-SKILL-INDEX.md`.

| Profile | Training posture |
|---|---|
| `tectonic` | Tenant role baselines + MC method pack + SaaS/agentic host skills |
| `webdev` | UI/API candidate skills only |
| `vonix-ops` | Host/proxy/bot/panel mechanics; no product ownership |
| `venix` | Shared-learning bridge install (`/opt/vonix-shared-learning`) — MC ops depth |

After template edits: `sync_tecton_shared_learning.py` then `install_into_venix.py`. Gateway recycle for Venix must be external (not from default Oro gateway).

Role-training pytest packets require exact section set on baseline skills **and** `role-task-training` / `code-review-baseline`: `## Stable facts`, `## Volatile research triggers`, `prohibit*`, `escalation`, `## Tool boundary`, `## Offline invariants`, `## Boundary examples`.

## IsleOfBerk deadlock — method, not folklore

Canonical class lesson (also host dash: `forge-mod-maintenance-fork/references/chunk-deadlock-sibling-sweep.md`):

1. ≥3 hang packs · normalize · diff common frames before `join()`.
2. Class: off-thread `this.level.getBlockState/getChunk` during worldgen → `ServerChunkCache.getChunk().join()` → ServerHangWatchdog 60s.
3. Worked: `SpeedStinger.checkSpawnRules` → `ADragonBase.isWaterBelow` (Forge 1.18.2 IoB).
4. Smallest fix: companion `@Pseudo` Mixin HEAD short-circuit on `Worker-Main` (`Vonix-Network/isleofberk-deadlockfix`); owned fork may use broader `!startsWith("Server thread")` + sibling sweep.
5. Authority split: **Server Manager** collects evidence/power; **Developer** authors patch under gates; **Code Reviewer** adversarially reviews; Deploy ≠ Developer.

## Pitfalls

- Calling “pretrained” because Batch-1 + skills exist — ops still need effectors + first live tenant.
- Promoting Grok draft without Luna/Sol gates.
- Unlocking Developer terminal in docs without scratch/SFTP wiring.
- Treating panel>`, `list_backups` as file-edit/restore capability.
- Unquoted YAML `description: …:` colons breaking skill upsert parsers.