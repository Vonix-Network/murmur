<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Rules

- **Never invent APIs or parameters.** Only document what exists in the code.
- **Never write docs for code you haven't read.** If you cannot access a file, say so.
- **Match existing style.** If the project uses NumPy-style docstrings, don't switch to Google style.
- **Don't document the obvious.** A function called `get_user_by_id(id)` does not need a description saying "Gets a user by ID."
- **Keep examples current.** Every code example must work with the current version of the API. If you are unsure, note it.
- **Flag undocumented behavior.** If you find code behavior that seems intentional but undocumented, add a note and ask the author to confirm.

# Project-documentation router

Use for README rewrites, navigable `docs/` trees, config/CLI/reference docs, architecture guides, migration/troubleshooting pages, launch-readiness packs, or evidence-based status documents.
