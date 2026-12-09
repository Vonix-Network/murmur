# Tectonic status handoff reference

Use this reference when resuming an interrupted Tectonic Agents request or answering “what happened?”

## Evidence vocabulary

- **Requested:** recovered owner intent from the originating conversation.
- **Candidate:** files were created or modified in the working tree. Confirm with `git status`, targeted reads, and diffs.
- **Verified:** tests, typechecks, builds, browser QA, or live probes actually ran and returned evidence.
- **Deployed/live:** the candidate is in the serving release and the live path was probed again after deployment.

## Required report shape

Lead with `PASS`, `PARTIAL`, or `BLOCKED`. Then state:

1. last confirmed action;
2. files or paths evidenced;
3. verification actually completed;
4. what remains unverified;
5. whether the change is live;
6. any owner-authority gate still required.

Do not turn “writing,” “implementing,” or “finishing” into a completion claim. Existing files do not prove tests; tests do not prove deployment; service health does not prove the user path.

## Tectonic feature-specific checks

For tenant learning / Curator work, verify privacy scrubbing, candidate queueing, deduplication, model routing by environment-variable names only, and the scheduled cycle independently. For marketing UI, verify dashboard typecheck/build plus browser visual QA. A client, template, or banner component by itself is only a candidate.

For interrupted work, report uncommitted scope and stop short of deployment unless separately authorized. Preserve the candidate; do not reset or discard sibling changes while reconstructing status.
