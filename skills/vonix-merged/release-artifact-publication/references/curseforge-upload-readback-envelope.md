# CurseForge upload and read-back envelope

Use this reference for owner-authorized CurseForge file publication after the local artifact packet has passed deterministic gates.

## Shortest safe route

1. Pin the numeric project ID, exact artifact matrix, source release/tag, public changelog, hashes, and explicit owner effect authority.
2. Run the local filename, archive, embedded metadata, size, and hash gates once. Validate filename acceptance against the actual matrix as explicit loader/version pairs; do not implement the matrix as independent loader and version alternations that accept invalid Cartesian-product combinations.
3. Use the approved bounded CurseForge MCP route with explicit version, loader, environment, release type, and manual-release fields. Never put a token in a command, prompt, log, or report.
4. Prefer one bounded upload batch followed by one exact-ID read-back. Do not add a dry run, reviewer pass, or duplicate preflight when deterministic gates already pass and the owner authorized the upload. If a canary is justified by partial-batch risk, never retry the successful canary.

## Interrupted batch = possibly partially applied

If a multi-file `upload_files` call is interrupted or errors mid-flight (timeout, out-of-band message, dropped connection, wrapper failure), the batch may have PARTIALLY executed — some files landed, some did not. The MCP tool may even report the call as an error while files were still created server-side. Never re-run the whole batch blindly, or you duplicate the files that already landed (CurseForge file creation is create-only; a retry makes duplicate release records).

Recovery: query the MCP audit log (config key `CURSEFORGE_AUDIT_PATH`, e.g. `/opt/curseforge-mcp/audit.jsonl`) filtered by target project ID and timestamp window, list exactly which filenames logged `"result": "uploaded"`, cross-check their `sha256` against your frozen SHA-256 manifest, then upload ONLY the missing remainder. A clean identical operation recorded as interrupted is treated as possibly-applied until the audit log proves otherwise.

## Legacy file response shape

The exact CurseForge file endpoint may return a legacy object directly rather than a `data` wrapper. Normalize both forms before checking fields:

```python
record = response.get("data", response) if isinstance(response, dict) else response
file_id = record.get("ID", record.get("id"))
file_name = record.get("FileName", record.get("fileName"))
project_id = record.get("ProjectID", record.get("projectId"))
release_type = record.get("ReleaseTypeText", record.get("releaseType"))
status = record.get("StatusText", record.get("status"))
project_status = record.get("ProjectStatusText", record.get("projectStatus"))
```

Observed authoritative fields include `ID`, `FileName`, `ProjectID`, `ReleaseTypeText`, `StatusText`, and `ProjectStatusText`. During platform processing, `DisplayName`, version lists, dates, lengths, and related metadata may be null even though the upload record exists.

## Interpretation rules

- Confirm every returned ID maps to the exact expected project and filename.
- Confirm `ReleaseTypeText` is `Release` when that was requested.
- `Processing` or `ProcessingFile` means CurseForge accepted the file record and is still scanning/processing it. It does **not** prove public availability or moderation acceptance.
- A null display name or version list during processing is incomplete read-back, not evidence of a failed upload and not a reason to re-upload.
- A permission error from a project file-list endpoint is unavailable evidence, not proof that the project has no files. Use the exact returned file IDs for read-back instead.
- Preserve the local SHA-256 manifest alongside the upload response. If the platform exposes only a non-SHA fingerprint, do not relabel it as SHA-256; compare the local hash to the upload packet and use platform identity/status for the remote check.
- Keep project metadata discrepancies, unresolved dependency identifiers, and HTTP 403/public-indexing limitations as explicit residuals; do not silently rewrite project fields or infer public availability from an accepted file record.

## Final report boundary

Report the upload effect and exact file IDs separately from CurseForge moderation, scanning, manual release, and public availability. State the candidate manifest path and digest, local gate results, remote identity/status results, unresolved platform blockers, and any owner action still required. Never claim a public release solely from HTTP success or a worker/tool self-report.
