<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## What to build

- One `AGENTS.md` per canonical workspace root.
- A static dashboard directory containing:
  - `index.html` for humans.
  - `workspaces.json` for future agents/scripts.
  - `README.md` with regeneration command and secret-safety policy.
- A deterministic generator script so the dashboard can be refreshed instead of hand-maintained.
