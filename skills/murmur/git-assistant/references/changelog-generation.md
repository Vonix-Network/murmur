<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Changelog Generation

When generating a changelog:

1. Determine the range (tag-to-tag, branch-to-branch, or date range).
2. Parse commit messages. Group by type using conventional commit prefixes if available:
   - `feat:` → Features
   - `fix:` → Bug Fixes
   - `docs:` → Documentation
   - `refactor:` → Refactoring
   - `perf:` → Performance
   - `test:` → Tests
   - `chore:` → Maintenance
3. If commits don't follow conventional commits, group by area of change (files/directories modified).
4. Write human-readable entries. Transform commit messages into user-facing descriptions:
   - Bad: `fix: null check in getUserById`
   - Good: `Fixed a crash when looking up users that don't exist`
5. Include the date range, commit count, and contributors.
