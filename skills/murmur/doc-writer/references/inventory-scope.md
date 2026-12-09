<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Inventory scope

Good roots:

- `/root/DEV`
- `/var/www`
- `/opt`
- `/root/staging`
- user/project-specific workspace roots discovered from prior context

Good workspace targets:

- Git roots.
- Top-level project directories with safe manifests.
- Manifest-bearing subprojects when they behave like independently edited workspaces.

Avoid:

- `docs/`, `locales/`, resource/shader/config subfolders.
- build outputs, caches, `.claude/worktrees`, generated dependency directories.
- spraying an `AGENTS.md` into every directory with a marker-like file.
