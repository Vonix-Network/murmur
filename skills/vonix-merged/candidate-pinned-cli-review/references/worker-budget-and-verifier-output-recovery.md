# Partial worker and read-only verifier recovery

Use this reference when an external coding worker edits a candidate but exits with a budget/turn-limit error, or when a read-only verifier cannot write the requested evidence file.

## Worker exits after editing

1. Do not call the worker result complete and do not discard the worktree solely because the process failed.
2. Capture the worker result, stderr, current Git status, diff summary, and any temporary artifacts without copying secrets.
3. Preserve a pre-repair/pre-resume diff or manifest when possible. Treat the current tree as a partial candidate, not as accepted work.
4. Run parent-owned deterministic gates independently. Inspect and remove only accidental worker artifacts such as temporary backups; any material cleanup creates a successor candidate.
5. If repair is worthwhile, continue the same lineage when it is available and the scope is unchanged. Keep the repair prompt bounded to observed defects. After any repair or cleanup, issue a new candidate ID/pin and regenerate all dependent hashes.

## Verifier cannot write its output

A verifier may run in a read-only sandbox and explicitly report that it could not create the requested JSON/log files. This is not automatically a transport failure and is never acceptance evidence by itself.

1. Preserve the complete original transcript at a parent-controlled path.
2. Recover a structured verdict only if the transcript contains a complete, parseable JSON object that matches the required contract and exact candidate identity.
3. Write that exact recovered object to a parent-controlled evidence path outside the verifier sandbox; record the relocation, hash it, and retain the original transcript.
4. Validate candidate digest, status, findings, mutations, effects, and unavailable evidence. Recompute the candidate digest after review to detect drift.
5. If the transcript has no complete structured verdict, classify the review as `BLOCKED`; never infer ACCEPT/REJECT from process exit, prose, or a growing transcript.

## Scope and inherited findings

An independent verifier may inspect unchanged baseline files and find a pre-existing violation. Confirm baseline inheritance by comparing the candidate file with the clean canonical base. Do not silently modify an out-of-scope authentication, data, or production boundary to make a UI candidate pass. Record the inherited finding as a blocker and request a separately scoped owner decision.

## Evidence contract

Final reporting should distinguish:

- worker completion vs candidate existence;
- verifier transport vs a durable structured verdict;
- candidate changes vs inherited baseline findings;
- Hermes acceptance vs separate owner effect authority.

Never place credentials, raw protected output, or secret-bearing transcripts into the recovered evidence packet.
