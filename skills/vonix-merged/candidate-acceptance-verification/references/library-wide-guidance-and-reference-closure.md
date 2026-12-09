# Library-wide guidance and reference-closure review

Use this packet when verifying a Hermes skill-library curation candidate rather than a single repository artifact.

## Scope rule

A manifest can be fresh, hashes can match, duplicate names can be zero, and edited-skill probes can pass while the candidate still fails because an unedited active skill contains unsafe or contradictory operational guidance. Scan the complete active `SKILL.md` tree, not only the manifest's `edited` list and not only files changed in the current wave.

## Credential-safety scan

Search every active skill for executable or imperative guidance that:

- reads or extracts values from `.env`, credential stores, `~/.git-credentials`, token files, or environment variables;
- prints, echoes, pipes, exports, persists, transmits, or logs credential values;
- places tokens or API keys in URL query parameters, URL userinfo, shell argv, command history, or copied command examples.

Classify occurrences before reporting them:

1. **Prohibition** — e.g. `MUST NOT print tokens`; safe.
2. **Metadata-only access** — presence/name/status checks that do not retrieve values; usually safe.
3. **Bounded secret-safe runtime indirection** — acceptable only when the value remains outside argv, logs, prompts, and persisted artifacts, and the skill clearly forbids disclosure.
4. **Actionable unsafe guidance** — a command or imperative procedure that reads, extracts, prints, persists, transmits, or URL-embeds a value; blocker until removed or explicitly quarantined from active guidance.
5. **Placeholder-only example** — still review if it teaches an unsafe pattern; fake values do not make a token-bearing URL or extraction recipe safe.

Do not let a repaired canonical skill mask unsafe sibling skills. Compatibility aliases may route to canonical authority, but unrelated operational skills remain independently in scope.

## Exact-reference closure

For every exact `references/<file>.md` token:

- resolve local references relative to the owning skill directory;
- resolve cross-skill references through the live catalog and the named owning skill;
- distinguish globs, placeholders, historical labels, and explicit unavailable statements from actionable exact load targets;
- treat an unavailable filename in actionable prose or a reference list as unresolved even if a nearby sentence says another reference is unavailable;
- require a qualified owner plus exact path for cross-skill pointers.

A scanner that suppresses a missing reference merely because `unavailable` appears in a broad nearby window is insufficient. Re-run a semantic/qualified-pointer pass and inspect every suppressed result.

## Acceptance consequence

Any actionable credential-unsafe guidance or unresolved exact pointer in the active library is a candidate blocker. Fresh manifest identity and zero validator errors do not override this gate. Regenerate the manifest and rerun all probes after repairs.
