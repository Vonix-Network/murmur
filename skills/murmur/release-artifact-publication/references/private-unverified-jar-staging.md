# Private unverified JAR staging

Use when the owner asks for a GitHub JAR/release link and says to make one if none exists.

## Authority

That request authorizes **one** private unverified staging repository and **one** unverified prerelease of the exact accepted artifact.

It does **not** authorize:

- public visibility;
- a production or pack-tested claim;
- CurseForge or other downstream upload;
- pushing a dirty candidate/port working tree;
- inventing an official/upstream project URL.

Sol ACCEPT is still code-candidate only. Keep `UNVERIFIED` in the repo description, release title, tag, and notes.

## Defaults when names are omitted

| Item | Default |
|---|---|
| Owner/org | `Vonix-Network` |
| Repo | kebab-case artifact or mod-id slug (`threaded-horizons`) |
| Visibility | **private** |
| Tag | `<embedded-version>-unverified` |
| Release title | `<embedded-version> UNVERIFIED` |
| Release flags | `--prerelease`, never `--latest` as a stable release |

IF `gh repo view Vonix-Network/<slug>` already exists, reuse it. Do not create a second repo for the same artifact.

## Isolated staging tree

IF the local project is a dirty port/fork (path remotes, deleted upstream packages, uncommitted rewrites, no GitHub origin), THEN do **not** publish from that checkout.

1. Copy an explicit allowlist into a disposable directory: `LICENSE`, `NOTICE.md`, a short `UNVERIFIED.md`, and a staging README that states private/unverified and the exact JAR hash.
2. Do **not** copy `build/`, `.gradle`, evidence packets, or the dirty `.git`.
3. Run `publish-private-repo-with-secret-audit` `scripts/pre-push-audit.sh` on the staging directory. Require filenames/counts only and a clean result.
4. `git init -b main` in the staging directory. Commit with a **local** `git -c user.name=... -c user.email=...` identity. Do not set global git identity.
5. `gh repo create Vonix-Network/<slug> --private --source . --remote origin --push`.
6. Create the annotated tag with the same local identity, then `git push origin <tag>`.
7. `gh release create <tag> <exact-local-jar> --prerelease --verify-tag` with notes that repeat bytes, SHA-256, pin id, and UNVERIFIED.

## Read-back

1. Confirm `visibility=PRIVATE` and `isPrerelease=true`.
2. Download the remote asset with `gh release download` into a fresh directory.
3. Compare size, SHA-256, and bytes to the frozen local artifact.
4. Report the release URL and the direct asset URL. State that the repo is private and unverified.

HTTP/CLI success alone is not remote identity evidence.

## Stop

- STOP if the artifact is not the exact accepted pin (hash mismatch or pin-rejected predecessor).
- STOP if the owner asked for a public or production release.
- STOP if the secret audit reports staged secret-shaped files.
- STOP if `gh` is unauthenticated; request owner auth outside Hermes.
