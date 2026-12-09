# Custom-runtime strategy reconciliation

Use this reference when an owner asks whether Tectonic is staying on Hermes, moving to Letta, or building its own agent runtime.

## Four-way status model

Report these independently:

- **Long-term target:** Tecton-owned, purpose-built runtime when that is the current owner-approved direction.
- **Current live path:** the deployed/canonical tenant implementation, which may remain Hermes during development and migration.
- **Candidate state:** the exact isolated worktree, pin, tests, and verifier result for the custom runtime slice.
- **Cutover/effects:** merge, deployment, service replacement, migration, publication, and production activation; each needs its own evidence and authority.

## Reusable interpretation pattern

An earlier architecture discussion may recommend keeping Hermes as the execution runtime while adding a Tecton Context Fabric. A later owner-directed implementation brief may explicitly change the target to a custom runtime from scratch, with Hermes and Letta only as references or compatibility targets. Reconcile this as an evolution of strategy, not as a contradiction:

```text
exploratory interim option
→ owner-selected custom-runtime target
→ isolated vertical slice
→ independent review
→ successor repair
→ accepted migration/cutover candidate
```

The current Hermes source or service proves only the transitional/live state. It does not prove that the final strategy is still Hermes. Conversely, a custom-runtime document or worktree does not prove that replacement or cutover occurred.

## Owner-facing recap template

```text
LONG_TERM_TARGET=<custom runtime | Hermes extension | other>
CURRENT_LIVE_PATH=<exact source/deployed/runtime evidence>
CANDIDATE=<exact path, pin, digest, or NONE>
IMPLEMENTED_SLICE=<bounded list>
REVIEW_DISPOSITION=<accepted | rejected | blocked | not-reviewed>
CUTOVER=<not-started | candidate-only | applied, with evidence>
NEXT_STEP=<successor, fresh gates, or separately authorized effect>
```

## Pitfall

Do not answer a historical strategy question from the current README alone. Read the owner decision, pinned brief, disposition record, and current source separately, then state which one answers strategy versus live implementation.