<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Evidence honesty rules

- A source file, systemd unit, route definition, fixture, mock adapter, dashboard card, model acknowledgement, or `ok:true` response is not live production evidence.
- If a checked-in helper is offline-only or a sibling file still has an unsafe legacy path, document the boundary instead of silently treating it as production wiring.
- Keep target design and observed evidence in separate columns/sections.
- Do not invent live capabilities, retention periods, licenses, defaults, commands, or grants. Use `UNKNOWN`, `BLOCKED`, or `GAP` with an owner and proof requirement.
- When a clean unit test passes, say exactly what it proves and what it cannot prove (network, DB, deployment, permissions, or external effect).
