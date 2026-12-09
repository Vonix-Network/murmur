# Profile Skill Index

> Keep one compact memory entry pointing to this file. Do not copy this catalog into MEMORY/USER.md or always-loaded persona text.

## Profile

- Profile: `<name>`
- Purpose: `<one sentence>`
- Authority boundary: `<what this profile may and may not do>`
- Last verified: `<UTC timestamp>`

## Available Skills

| Skill | Trigger / use | Authority | Main references |
|---|---|---|---|
| `<skill-name>` | `<short trigger>` | `read-only / local-write / operator-gated` | `references/<file>.md` |

## Bundles

| Bundle | Skills loaded | Use |
|---|---|---|
| `<bundle>` | `<skill-a>, <skill-b>` | `<short trigger>` |

## Maintenance Rules

- Generate this index from the profile's actual installed skill list; never invent entries.
- Keep descriptions to one line and link to on-demand references for detail.
- Update the index whenever skills are installed, removed, renamed, absorbed, or have authority changes.
- Verify from a fresh profile session that only skill metadata is initially visible and bulky references load only when requested.
- Keep owner/admin and public-agent indexes separate when authority differs.
