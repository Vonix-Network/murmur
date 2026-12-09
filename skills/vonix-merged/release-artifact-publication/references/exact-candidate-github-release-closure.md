# Exact-candidate GitHub release closure

Use when an owner explicitly asks to publish a verified candidate as a GitHub release.

## Scope and authority

- Treat “send me the GitHub release” as GitHub publication authority for the identified repository/candidate only; do not infer Pterodactyl upload, deployment, restart, or other production effects.
- Bind the release to the exact accepted candidate commit, pin digest, artifact path, artifact size, and artifact SHA-256.
- If the candidate covers only one Minecraft/loader cell, publish only the verified artifact and say so clearly in the release notes. Do not imply that unbuilt loader artifacts are included.

## Preflight

1. Verify repository identity, authenticated `gh` route, default branch, current release list, existing tags, candidate `HEAD`, and clean worktree.
2. Verify Keep-a-Changelog/SemVer continuity and that release notes distinguish build/test evidence, independent review, unavailable runtime evidence, and effects not performed.
3. Confirm the target tag and release do not already exist. Never overwrite an immutable release.
4. Give every successor candidate its own pin/evidence filenames or directory. Never regenerate shared `artifact-inventory`, checksum, build-ledger, or verifier paths in place; if a path collision occurs, invalidate the affected acceptance before effects, preserve the prior evidence, and issue a reconciliation plus successor pin.
5. Verify the exact artifact ZIP, embedded version/loader metadata, size, and SHA-256. Create a checksum asset from that exact file.

## Tag and release

If the local checkout lacks Git author identity, do not invent one or change global configuration. Read the authenticated GitHub account metadata and existing repository tag convention, then create the annotated tag with a scoped `git -c user.name=... -c user.email=... tag -a` invocation. Push only the exact tag at the accepted commit unless the owner separately requests a branch push.

Create the release with `gh release create <tag> <exact-artifact> <checksum-file> --title ... --notes-file ... --verify-tag`. Keep release notes truthful about narrow artifact scope and unavailable live runtime validation.

## Independent remote read-back

After publication, verify all of the following:

- release exists, is public, non-draft, and has the intended prerelease state;
- annotated tag resolves to the exact accepted commit;
- expected asset names and count are present;
- GitHub-reported asset digests and sizes match local values;
- independently downloaded JAR is byte-identical to the local artifact;
- downloaded checksum file passes `sha256sum -c`;
- release body matches the intended notes.

Treat a tag workflow or CI release job as a separate artifact producer. Compare every remote asset digest, size, and downloaded byte stream against the accepted local manifest; if any differ, record `PUBLISHED_IDENTITY_MISMATCH`, do not call the release complete, and do not silently substitute CI bytes. Replacing or deleting public assets requires a separate explicit owner effect authority.

Record the result in a separate `GITHUB-RELEASE-READBACK-<version>.json` file. Update the project handoff and acceptance index to `published-pre-deployment`; preserve `deployment: not-performed` and any unavailable runtime checks.

## Known-good observation

On 2026-08-26, VonixGuardian `v1.4.3` was published from commit `45396e46d34f7433ed3ffd32d6cd172159a66642` with exactly one verified Forge 1.18.2 JAR and one checksum asset. The remote JAR digest and downloaded bytes matched `7c53a253edb5a849af3b600be7422a0bf716095981d55c20bdb334e9e214c8ac`.
