<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Public repository and release boundary

When content is committed to a public GitHub repository or rendered in a public release:

- Write for the intended reader: explain what the project is, what artifacts are included, how to install/configure/use them, supported versions, and how to verify downloads.
- Do not expose Hermes/operator control-plane language in README pages, public release bodies, or current public changelog entries. Phrases such as `outside this workflow`, `verification boundary`, `earlier R14 evidence`, `not performed for this source snapshot`, or long lists of internal non-effects belong in internal handoffs/evidence records, not public release prose.
- Replace internal non-effect statements with useful public information: artifact matrix, checksum instructions, compatibility requirements, installation steps, or a concise link to the relevant guide.
- Keep real user-facing operational steps when they are part of installation or usage. For example, “place the matching JAR in `mods/` and start or restart the server” is public installation guidance; “server restart/activation is an operator action outside this workflow” is internal workflow accounting and should not be published.
- Preserve contributor-only safety/process guidance such as `AGENTS.md` unless the owner explicitly asks for a public-facing rewrite of that guidance.

Before pushing a public documentation candidate, audit all public README/docs/changelog/workflow surfaces and the current release body for internal-boundary phrases, stale candidate/evidence references, and claims that describe Hermes' process instead of the user's product path. Read back the remote files and release body after publication.
