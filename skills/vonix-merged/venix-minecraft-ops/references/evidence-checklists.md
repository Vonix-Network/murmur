# Evidence Checklists

`applies_to`: Venix Minecraft server, mod, modpack, and incident workflows.
`source_fetched_utc`: 2026-08-07T02:28:44Z
`primary_sources`: `source-index.md` and target loader/panel documentation.

Use with the compact router. This file contains checklists only; load it when a gate needs detail.

## Intake / identity

- [ ] Minecraft version and patch pinned
- [ ] Loader and loader version pinned
- [ ] Java runtime/toolchain pinned
- [ ] Side pinned: dedicated server, client, or both
- [ ] Environment pinned: staging or production
- [ ] Repository/project or panel lane pinned
- [ ] Requested effect and owner authority boundary recorded

## Server change

- [ ] Fresh server identity read: panel lane, human name, UUID
- [ ] Fresh player count/status read
- [ ] Current state, utilization, disk/inode evidence captured
- [ ] Current loader/pack evidence captured from authoritative source
- [ ] Backup artifact exists, completed, and has read-back evidence before mutation
- [ ] Candidate diff/hash recorded
- [ ] Post-change ready marker and fresh error delta checked
- [ ] Join/status and representative gameplay check performed when claimed
- [ ] Rollback anchor and owner action recorded

## Mod or modpack candidate

- [ ] Source provenance and license checked
- [ ] MC × loader × Java × side matrix pinned
- [ ] Dependency versions and file IDs/hashes pinned
- [ ] Client-only/server-only split checked
- [ ] Build output hash captured
- [ ] Dedicated-server boot checked for every advertised server cell
- [ ] Client/server parity checked when client code or networking is involved
- [ ] Release metadata/changelog/rollback pin prepared

## Fail-closed cases

- No fresh server identity or candidate mismatch
- No player-impact evidence before a disruptive action
- No backup proof before world/config/mod-set mutation
- “Running” used as the only health proof
- Compile-only proof used as boot or gameplay proof
- Version-sensitive claim outside the source-stamped guide band
- Secret, private path, player identity, or tenant detail in a shared-learning candidate
