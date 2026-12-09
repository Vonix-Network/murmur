# Operator Hermes profile training packs (token-lean)

Companion to `references/shared-kb-and-agent-skill-depth.md`. Class procedure lives in
`skill-library-curation` → `references/profile-skill-pack-curation.md`.

## When to use

Owner asks to train Tectonic Agents profiles, cut token cost, remove bundled skill bloat,
or make MC/dev/agentic faces fast and task-ready.

## Target posture

| Profile | Pack |
|---|---|
| `tectonic` | Tenant role baselines + MC method pack + SaaS/agentic host skills |
| `webdev` | UI/API candidate skills only |
| `vonix-ops` | Host/proxy/bot/panel mechanics |
| `venix` | Shared-learning bridge install |

Artifacts per curated profile:

- `.no-bundled-skills`
- compact SOUL load order
- `skills/PROFILE-SKILL-INDEX.md` (or Venix inventory JSON)

## Role-training section contract

Baselines + `role-task-training` + `code-review-baseline` need exact headings:

`## Stable facts`, `## Volatile research triggers`, prohibit*, escalation,
`## Tool boundary`, `## Offline invariants`, `## Boundary examples`.

Gate: `pytest` `test_role_training_packets_separate_stable_volatile_and_boundaries`.

## After template edits

```bash
python3 /opt/vonix-shared-learning/scripts/sync_tecton_shared_learning.py
python3 /opt/vonix-shared-learning/scripts/install_into_venix.py
# gateway recycle external to default Oro gateway
```

Sync prefers tenant templates over DB bodies when names match.

## Honesty

- No live tenant under `/opt/tecton/tenants` means curriculum is template/profile-side until first provision.
- Byte/skill-count cuts are load-shape proxies, not billed-token proof.
