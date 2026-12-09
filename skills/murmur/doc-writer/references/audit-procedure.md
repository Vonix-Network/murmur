<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Audit procedure

1. Inspect the live public repository head and the current release body.
2. Scope the audit to public README/docs/changelog/workflow/release surfaces.
3. Exclude `AGENTS.md` when it is intentionally contributor/process guidance unless the owner requests that it be public-rewritten.
4. Search literally for internal-boundary phrases and stale candidate/evidence references.
5. Replace them with artifact, checksum, compatibility, installation, or usage information.
6. Run `git diff --check`, commit/push the exact scoped candidate, and read back the remote files.
7. Read back the existing release body separately; updating a workflow does not update an already-published release.
8. Record that source code, runtime behavior, deployment, credentials, and production state were unchanged when applicable.

# Reference: role/feature reconciliation

This reference file was empty in the source tree (`references/role-registry-candidate-reconciliation.md`, 0 bytes). Content to be supplied by the project owner.

# Reference: Static Admin Wiki Pattern

Use this pattern when a protected admin dashboard needs a wiki-like documentation surface before a backend editor or public wiki exists.
