# CurseForge upload metadata and canary verification

Use this reference when a local Hermes MCP server uploads Minecraft files to CurseForge.

## Verified lessons

- `list_game_versions` returns identifiers for multiple version groups. A returned numeric ID is not automatically valid in every upload field or for every project type; the upload API may reject it as an invalid dependency.
- CurseForge file creation requires at least one value from the environment group. For a client/server mod, include both the exact `Client` and `Server` environment identifiers returned by the live version endpoint.
- Loader names and Minecraft version names may be accepted as upload metadata, but the environment requirement must still be satisfied. Prefer the live API's exact labels; do not infer labels from a filename.
- Use one-file live canary verification before a full batch. If the canary succeeds, upload the remaining files with the same metadata shape and keep the first file out of the retry batch to avoid duplicates.
- A successful upload response proves file creation and returns a file ID; it does not prove moderation, public release, or page accessibility.
- If CurseForge web pages return `403`, do not retry uploads or infer failure. Preserve the API file IDs and report page read-back as externally blocked.

## Safe sequence

1. Call the MCP version-list tool and identify exact Minecraft, loader, `Client`, and `Server` labels/IDs.
2. Run a dry-run for the complete batch and confirm filenames, hashes, changelog, display names, release type, and manual-release behavior.
3. Upload one canary file with the final metadata shape.
4. Upload only the remaining files after the canary returns a file ID.
5. Record every returned file ID with the local filename, size, and SHA-256.
6. Attempt read-back through an independent route. If the web surface is blocked, distinguish API acceptance from public-page verification and stop without duplicate retries.

## Failure signatures

- `Invalid game version ID ... belongs to an invalid dependency`: the selected numeric ID belongs to the wrong upload group/field; re-query and use the exact accepted version metadata shape.
- `You must select at least one version from the environment group of versions`: add the live `Client`/`Server` environment values for a client/server mod.
