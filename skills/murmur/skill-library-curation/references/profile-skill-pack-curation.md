# Profile skill-pack curation (token-lean, role-trained)

Use when the owner asks to train Hermes profiles, cut token cost, remove bundled skill bloat, or make product/ops/MC agents fast and task-ready.

## Product truth

| Shape | Meaning | Prefer? |
|---|---|---|
| Full Hermes bundled defaults | apple/smart-home/media/mlops/… noise in product profiles | **No** for product/ops faces |
| Empty `skills/` + `.no-bundled-skills` | MCP-only shell | **No** if “trained” is the goal |
| Curated pack + `.no-bundled-skills` + compact SOUL + index | Role/method skills + only needed host deep skills | **Yes** |

`.no-bundled-skills` is fine. **Empty skills are not training.**

## Operator profile map (Vonix)

| Profile | Training posture | Avoid |
|---|---|---|
| `tectonic` | Tenant role baselines + MC method pack + SaaS/agentic host skills | Host-ops ownership, lifestyle bundles |
| `webdev` | UI/API candidate skills only | Discord/tenant/deploy/credential authority |
| `vonix-ops` | Infra/proxy/bot/panel mechanics | Tectonic product decisions, MC product ownership |
| `venix` | Shared-learning bridge + MC ops/dev depth | Promoting into Tecton globals |

Canonical paths:

- Profiles: `/root/.hermes/profiles/<name>/`
- Tenant templates (Tecton curriculum source): `/root/DEV/tectonic-agents/tenant-runtime/templates/skills/`
- Shared-learning bridge: `/opt/vonix-shared-learning/`
- Host deep skills: `/root/.hermes/skills/`

## Required profile artifacts

After curation, each product/ops profile should have:

1. `.no-bundled-skills` — stops `hermes update` from reseeding bulk defaults
2. Compact `SOUL.md` with **mandatory load order** (not a skill dump)
3. `skills/PROFILE-SKILL-INDEX.md` (or inventory JSON for Venix) — discovery only
4. Role/method skills for the job class; host deep skills only when the profile owns that lane

Use `templates/profile-skill-index.md` for the index skeleton.

## Workflow

```text
INVENTORY live profile skills + SOUL + markers
→ BACKUP to /root/.hermes/profile-skill-backups/curation-<UTC>/
→ CLASSIFY role (product / webdev / ops / MC operator)
→ CLEAR non-dot skills tree
→ INSTALL curated set (tenant templates and/or host skill trees)
→ WRITE .no-bundled-skills + SOUL load order + PROFILE-SKILL-INDEX
→ VALIDATE section contracts / inventories / no junk categories
→ REPORT before/after skill counts + bytes (proxy) + blockers
```

### Backup rule

- Backup **outside** the active skills tree before destructive clear/replace.
- Verify file set exists before mutation; keep backup until validation passes.

### Install sources

- **Tecton tenant curriculum:** copy `tenant-runtime/templates/skills/*/SKILL.md` trees, optionally under role categories (`orchestration/`, `server-manager/`, `developer/`, …).
- **Host deep skills:** copy only named relative paths from `/root/.hermes/skills/` (do not symlink entire categories blindly unless intentional).
- **Venix / MC operator:** prefer bridge scripts:
  - `python3 /opt/vonix-shared-learning/scripts/sync_tecton_shared_learning.py`
  - `python3 /opt/vonix-shared-learning/scripts/install_into_venix.py`

### Sync preference (shared learning)

`sync_tecton_shared_learning.py` prefers **template trees** when the skill name matches `tenant-runtime/templates/skills/`, else DB body. After baseline/template edits, resync + reinstall before claiming Venix/bridge parity.

## Role-training section contract (Tecton)

Baseline / curriculum skills must contain exact headings (pytest-enforced):

- `## Stable facts`
- `## Volatile research triggers`
- `prohibit*` (body)
- `escalation` (body)
- `## Tool boundary` (**heading**, not a trailing prose line only)
- `## Offline invariants`
- `## Boundary examples`

Apply to all six role baselines **and** `role-task-training` / `code-review-baseline`.

Gate:

```bash
cd /root/DEV/tectonic-agents/tenant-runtime
python3 -m pytest -q \
  tests/test_researcher_pipeline.py::test_role_training_packets_separate_stable_volatile_and_boundaries
```

## SOUL preservation (critical pitfall)

Installers that rewrite profile `SOUL.md` every run **destroy trained doctrine**.

Rules:

1. Skill/pack install must **preserve** a rich/custom SOUL when present.
2. Only seed a short bootstrap SOUL when missing or obviously clobbered (size heuristic is OK as a backstop).
3. Prefer restoring the newest rich `SOUL.md.bak-*` over writing a thin default.
4. Venix trained load order includes `venix-minecraft-ops` first for MC work, then shared-learning + Server Manager baselines + panel ops after live capability checks.

If an installer still overwrites SOUL unconditionally, patch the installer before the next resync.

## Gateway recycle pitfall

From inside the **default Oro gateway** session, commands that restart/stop gateways are blocked (SIGTERM would kill the caller). Do **not** embed `systemctl restart hermes-gateway-…` in long scripts run by Oro.

Working pattern: external shell or oneshot unit that `try-restart`s the target gateway, then `is-active`/`is-enabled` read-back.

## Token / speed rules

- Catalog index is discovery metadata; **do not** paste full skill catalogs into MEMORY/USER/SOUL.
- SOUL carries load order + boundaries only.
- Load baseline → method skill → one host deep skill; never preload the pack.
- Byte/skill-count reduction is a **load-shape proxy**, not billed-token proof. Use `session-cache-discipline` / prompt-size when claiming cost.

## Validation checklist

```text
[ ] backup path outside skills tree
[ ] .no-bundled-skills present on curated profiles
[ ] no apple/smart-home/media/mlops junk in product/ops packs
[ ] PROFILE-SKILL-INDEX or inventory exists and matches installed SKILL.md set
[ ] SOUL still rich after install (not thinned by installer)
[ ] role-training pytest green after template edits
[ ] shared-learning sync+install when Venix/bridge consumers exist
[ ] gateway recycle reported as owner/external action when needed
[ ] before/after skill counts + bytes reported honestly
```

## Related

- `templates/profile-skill-index.md`
- `discord-minecraft-agent-provisioning` → `references/tecton-shared-learning-bridge.md`
- `tectonic-agents-dev` → `references/shared-kb-and-agent-skill-depth.md`
- `session-cache-discipline`, `skill-cache-cost-optimization`
