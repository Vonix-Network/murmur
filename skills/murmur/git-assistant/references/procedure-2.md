<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Procedure

1. Inspect the live worktree, base revision, remote, and repository instructions. Keep the change in a dedicated branch/worktree and record the exact changed-file set.
2. Implement the smallest scoped candidate. Reuse the authoritative REST/domain validators and handlers where possible instead of creating a second contract.
3. Run deterministic gates against the candidate: formatting or scoped format checks, `git diff --check`, the affected crate's full test command, and any repository-specific prose or security gates.
4. Freeze the candidate as a binary patch and compute its SHA-256. The verifier brief must name the exact worktree, base, patch path, expected digest, required properties, commands, and `EFFECTS: NOT_PERFORMED`.
5. Dispatch one independent read-only verifier from a separate lineage. It must inspect the exact pinned patch and live base files, not trust the implementer's summary or a previous candidate.
6. If the verifier finds a defect, edit the worktree, rerun all required gates, create a successor patch and digest, and obtain a fresh review. Never carry a PASS from an earlier digest onto a changed candidate.
7. After a PASS, commit only named intended files, read the commit back, and follow the owner's authorized push/PR workflow. Read the remote branch and PR body/state back before reporting delivery.
