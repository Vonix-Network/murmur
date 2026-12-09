# Changelog since published tags

Use when the owner asks for a complete changelog “since release” or “all proper logs” after a private unverified JAR pin.

## Coverage rule

Do not treat the current `CHANGELOG.md` as complete. Cover every published GitHub tag/release, not only the current candidate file.

1. `gh release list` plus each release body: tag, date, artifact name, bytes, SHA-256, pin id.
2. Write the same `CHANGELOG.md` into both the candidate tree and the isolated staging repo. Link it from both READMEs.
3. A docs-only changelog commit after the JAR pin does **not** invalidate the frozen JAR hash. Do not rebuild or re-upload the JAR for prose.
4. A thin candidate changelog while the private repo has none is incomplete. Compare remote releases, not only local git version-bump commits. Prerelease versions such as `0.1.0-alpha.3` count.
5. Record what each release proved and what it did not (pack boot, live `/tp`, timing claims).

Leftover predecessor config on a live server after a successor JAR upload is an ops fact, not a publication defect. Record the migrate table in the changelog; do not treat the leftover file as “we shipped the workaround again.”

## Stop

- STOP if a changelog is claimed complete from the current file alone while a remote tag/release has no dedicated entry.
- STOP if a docs-only changelog is used as a reason to rebuild or re-hash the frozen JAR.
