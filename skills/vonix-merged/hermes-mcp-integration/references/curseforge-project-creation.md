# CurseForge project-creation boundary

Use this reference for new CurseForge author projects, not ordinary file uploads.

## Route distinction

- Project creation and file upload are different capabilities.
- Use the verified CurseForge API/tool route for file operations only when its endpoint and schema are documented or already proven.
- Do not invent or probe a mutating `/api/projects`-style endpoint. An undocumented POST can create a malformed or duplicate project and is not a safe fallback.
- Use the authenticated CurseForge Author Dashboard when project creation is a dashboard operation.

## Safe workflow

1. Ground the packet from the canonical repository: name, slug candidate, benefit-led summary, full description, source URL, issue URL, license, project class, categories, logo, and supported loader/version matrix.
2. Validate public copy: player-facing benefits first; exact compatibility and server/client requirements; no internal paths, hashes, credentials, acceptance language, or unsupported performance claims.
3. Check for an existing project/slug through a read-only route when available.
4. Use a fresh authenticated dashboard session. Never type passwords, API keys, tokens, or other secrets. If a login wall appears, stop and ask the owner to complete login.
5. After submission, read back the exact project identity, slug, class/category, license, description, links, and moderation state. A successful form/API response is not moderation approval or public availability.
6. If the owner says they will create the project, says stop, or otherwise takes over the external effect, do not continue or retry. Record the effect as not performed and leave the prepared packet available.

## MCP authoring note

A project-creation tool may validate and record a bounded packet, but it must fail closed unless an explicitly verified, supported mutation route is configured. Keep it separate from file upload, restrict paths and fields, redact secrets, and audit only safe metadata.