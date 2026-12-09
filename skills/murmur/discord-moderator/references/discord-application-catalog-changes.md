<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Discord application catalog changes

Treat `/apply` question changes as live catalog configuration when the generic
`discord_application_questions` → `discord_application_answers` path already
exists; do not add a parallel Minecraft-specific storage field unless the
requirement explicitly needs account linking or verification.

1. Discover the enabled target lanes from the live database and enumerate the
   exact slugs before drafting. Do not infer the target set from stale source,
   historical candidate files, or display-name substring matches.
2. Read ordered question IDs, prompts, required flags, counts, and the number of
   in-progress submissions using metadata-only probes. Never read applicant
   `answer_text` into logs, prompts, candidates, or verifier packets.
3. Pin the live baseline and intended delta. Preserve existing question IDs and
   relative order; if a semantically identical question already exists, update
   that row in place instead of creating a duplicate. Insert missing questions
   at the intended position and shift only the target lane's existing rows.
4. For a live database effect, use the R3 catalog workflow: restricted backup,
   fail-closed transaction preconditions, one independent read-only verifier,
   separate Hermes acceptance, explicit owner effect authority, and fresh
   post-effect read-back. Keep source acceptance, database activation, service
   restart, and Discord messaging as separate states.
5. Read back exact target coverage, prompt/order/required state, preserved
   relative ordering, non-target identity, application resolver success, and
   submission/answer counts captured from the pre-effect metadata snapshot.
   If a count differs, stop and reconcile concurrent activity or a bad
   expectation; never replace a measured baseline with a guessed total.
6. Do not backfill completed submissions. A newly inserted required question is
   for future applications unless an explicitly authorized migration defines a
   safe historical backfill; inspect in-progress sessions before changing a
   live catalog because the DM flow resolves the next unanswered question
   dynamically.

The detailed metadata-only catalog recipe, backup/transaction pattern, and
post-effect matrix are in `references/discord-applications.md`.
