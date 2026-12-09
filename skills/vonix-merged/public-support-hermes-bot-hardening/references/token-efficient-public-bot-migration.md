# Token-efficient migration of a public Hermes support bot

Use this when moving a public support persona such as Nyx/Velt to a fresh host while preserving behavior without copying the full operator skill library.

## Isolation decision

Hermes profiles isolate Hermes state (`config.yaml`, `.env`, SOUL, skills, sessions, memory, logs), but they do **not** sandbox filesystem access. For a genuinely public bot, use all of:

- a dedicated unprivileged OS service account;
- a separate process/systemd unit and dedicated `HERMES_HOME`;
- a blank named profile created with `--no-skills` when profiles are used for organization;
- `terminal.home_mode: profile` for profile-scoped external CLI state;
- strict toolsets, trust-gating plugin, filesystem permissions, and systemd sandboxing.

Do not use profile separation or SOUL text as the enforcement boundary.

## Skill-pack migration

Do not clone or copy the complete owner skill tree. Build two disjoint packs:

### Public-support pack

Keep only class-level support skills:

- persona/support operation router;
- approved read-only knowledge retrieval;
- Discord behavior and escalation;
- recovery and session reset;
- owner-triggered knowledge maintenance, inaccessible to untrusted users.

### Owner/system-admin pack

Keep deployment, host operations, backup/restore, admin API, and Hermes host administration separate. Never expose these skills to the public bot profile.

## Progressive-disclosure shape

For every migrated skill:

- keep `SKILL.md` to trigger, authority, procedure, pitfalls, and verification;
- move service maps, endpoint catalogs, schemas, examples, incident history, and long checklists into `references/`;
- put deterministic probes under `scripts/` and reusable starter config under `templates/`;
- use a target main-body budget of roughly 2–3 KB unless safety-critical context must remain visible;
- preserve exact reference links and validate them before activation.

Do not copy a 20–70 KB source skill wholesale and call it optimized.

## Model versus setup diagnosis

When a migrated bot has persona/tool problems, test in this order before changing models:

1. Effective model/provider and successful authenticated route probe.
2. SOUL/context actually loaded and a fresh, unpoisoned session.
3. Required toolsets present in the effective request schema.
4. Trust gate allows the exact registered/prefixed tool name.
5. Tool backend works through a real read-only probe.
6. Model actually chooses and completes the tool call.
7. Persona adherence under representative multi-turn/tool-use tests.

Tool availability plus model refusal is a model/behavior issue; absent schema, blocked trust gate, bad provider route, or stale session is setup. Do not swap a working model before the layer is proven.

## Migration verification

Before activating the gateway:

- `.no-bundled-skills` remains present for the blank public profile;
- public and owner skill lists are authority-disjoint;
- no owner-only admin/deployment skill is discoverable by the public profile;
- no credential value or private key exists in migrated skills/references;
- every main file is within budget and every reference resolves;
- a fresh session loads the intended persona and only requested references;
- dangerous tools and owner-only MCP/admin routes are absent or blocked;
- real read-only support tools succeed;
- gateway activation/restart remains a separately authorized effect.
