# Quick Context MVP Review Reference

Use this for a local repository-map/index candidate. It captures the reusable review pattern from the Hermes Quick Context MVP consultation.

## Acceptance matrix

| Surface | Required evidence |
|---|---|
| Inventory | Metadata only: relative path, size, mtime, extension, bounded summaries; no workspace-content reads during indexing |
| Scope | Git roots use `git ls-files -co --exclude-standard -z`; unborn repositories remain gitignore-aware; non-git fallback has file and directory bounds |
| Exposure | Credential-like components are filtered; out-of-root symlinks are rejected; path labels are control-character/threat sanitized |
| Cache | Cache is outside the repository, root-keyed, schema-versioned, atomically replaced, and created with restrictive permissions; cached entries are revalidated before use |
| Prompt | Feature defaults off; rendered map is in the context/workspace tier; stable-tier and compatibility flat APIs cannot accidentally absorb it |
| Tool | Registry auto-loads the module; handler ABI is verified; query is read-only, bounded, and returns `candidate_only: true` and `stale: true` |
| Inputs | Defaults are applied before caps; invalid, negative, oversize, and non-finite limits normalize safely |
| Candidate | Unrelated dirty paths are preserved; tracked diffs and every untracked candidate file are frozen and hashed before review |
| Gates | Focused scanner/security tests, prompt-tier tests, tool-registry tests, compile/diff checks, runtime smoke, and an independent read-only review |

## Independent-review brief

Give the reviewer only the exact candidate paths plus this contract. Explicitly exclude unrelated dirty files and protected payloads. Require a final `PASS`, `REJECT`, or `ESCALATE`, P0-P2 findings with `file:line` and concrete fixes, and a contract-item table. A timeout or missing verdict is not acceptance.

## Common findings to check

- `int(float("inf"))` raises `OverflowError`; catch it alongside `TypeError` and `ValueError`.
- A prompt helper that returns a flat list can accidentally move the index into the stable cache tier; pass an explicit `include_workspace_index=False` compatibility path or test stable bytes for opt-in versus off.
- Adding a name to a toolset is not proof of runtime availability; verify AST/module discovery, registry registration, schema construction, and handler invocation.
- Caching can cost more than rebuilding on a non-git tree if key generation walks/stats the tree and cache validation stats it again; measure or reuse the first scan's metadata.
- Cache tests must redirect Hermes-home/cache outside the temporary workspace; otherwise tests mutate operator state.
- Candidate identity must include untracked files. `git diff` alone is incomplete.

## Safe smoke checks

1. Build an index over a disposable workspace containing a normal source file, an ignored directory, a credential-like filename, and an out-of-root symlink.
2. Assert the result contains only metadata and excludes the sensitive/ignored/out-of-root entries.
3. Render with the feature off and on; assert the map appears only in workspace/context parts and never in the legacy flat/stable path.
4. Resolve the coding tool definitions and invoke the query handler with normal, malformed, negative, oversize, and non-finite limits.
5. Run the focused tests and compile/diff checks, then independently review the exact candidate.
