# CurseForge version-group recovery

## Purpose

This reference records a reusable failure boundary for CurseForge uploads when the live game-version catalog contains duplicate names or IDs from different dependency groups. It is a diagnostic note, not a successful upload recipe.

## Safe publication sequence

1. Reuse the already accepted exact artifact; do not rebuild or rename it merely to satisfy the upload route.
2. Stage it under a configured `CURSEFORGE_ALLOWED_UPLOAD_ROOTS` directory. Read back the staged byte count and SHA-256 and require equality with the frozen candidate before invoking the write-capable MCP tool.
3. Resolve project identity and the target project's accepted version/environment convention through a read-only project/file metadata route or an explicit platform contract.
4. Submit one bounded upload request through the approved CurseForge MCP route. Do not use raw API calls or print credentials.
5. Read back the exact remote file identity, filename, project ID, release/manual-release state, selected versions, changelog, and digest where exposed. A transport/HTTP success is not publication acceptance.

## Current verified ID sets

Verify before each upload; IDs drift between API refreshes. Lookup procedure below when these fail.

### Minecraft version IDs (shared across projects)

| MC Version | ID | Type |
|---|---|---|
| 1.18.2 | 9008 | 73250 |
| 1.19.2 | 9366 | 73407 |
| 1.20.1 | 9990 | 75125 |
| 1.21.1 | 11779 | 77784 |
| 26.1.2 | 16082 | 83806 |

### Loader and environment IDs (stable)

Forge=7498, Fabric=7499, NeoForge=10150, Client=9638, Server=9639.

Per-lane format: `[mc_version_id, loader_id, server_id]` for server-side mods.

## Catalog ambiguity

A CurseForge version catalog may contain multiple entries with the same display name. These entries can belong to different dependency groups, so a numeric ID is valid only in the context accepted by the target project and upload field. Generic loader IDs, loader-build IDs, Minecraft-version IDs, and environment-group IDs are not interchangeable.

Do not copy catalog examples into a future upload without re-resolving them against the current project and API contract. When the route accepts human-readable names, use the exact live names only after confirming whether the field requires `gameVersionNames` and which dependency groups must be represented.

## Fail-closed error handling

The upload route may return these preflight responses before any file is created:

- `1021`: the submitted versions did not include an accepted environment-group version.
- `1009`: a submitted version value belonged to an invalid dependency or was placed in an incompatible field/group.

These errors mean the metadata mapping is unresolved; they do not justify trying nearby IDs repeatedly. Preserve the exact response, stop further writes, issue a metadata successor, and obtain a read-only project/file metadata capability or an authoritative mapping. If the available MCP server exposes only version listing and upload, it may be insufficient to infer the project's accepted version schema without a confirmed platform contract.

## Scope boundary

This reference does not claim that `gameVersionNames` is a working fallback for every project. Human-readable names such as `Server`, `1.20.1`, or `Forge` must be used only when the target project's contract confirms them. If no such confirmation is available, remain blocked rather than converting an unresolved upload into a best-practice recipe.
