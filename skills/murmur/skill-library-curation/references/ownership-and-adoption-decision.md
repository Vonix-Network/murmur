# Ownership and adoption decision record

Use this reference before editing an existing skill when the catalog shows local, bundled, hub, external, pinned, or user-modified status.

## Decision order

1. Read the active skill catalog and identify source/trust.
2. Check whether the skill is bundled, hub-installed, externally owned, pinned, user-modified, or curator-managed.
3. If any protected or ambiguous condition is true, do not write. Record `protected-blocked` and recommend `hermes curator adopt <name>` when the owner wants curator management.
4. If curator-managed, create the backup/hash manifest before editing.
5. After editing, re-read the exact file and verify the catalog still resolves the intended name and path.

## Important distinction

Loaded or consulted does not mean editable. A foreground user session may have authority that an autonomous curator does not. Do not infer ownership from path alone.
