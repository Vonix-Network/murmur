<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Mid-run scope redirects: preserve the worker lineage

When the owner broadens or redirects an active implementation, treat the redirect as a successor instruction to the SAME worker, not as a reason to restart or silently broaden the candidate.

1. Record the new scope, protected invariants, allowed paths, gates, and forbidden effects in a delta brief.
2. Queue or resume the exact active session/thread so the implementation lineage, inspected context, and in-progress edits survive.
3. Capture the exact session UUID and queued-message identifier. A queue acknowledgement proves admission only, not consumption.
4. Verify consumption from the live transcript or a unique redirect marker before reporting the redirect as delivered. If the active turn has already ended, resume the exact thread with the delta brief; do not create a fresh worker unless the owner asks for one.
5. Re-read the worktree after queuing. Preserve the worker's existing dirty edits; do not reset, stash, or overwrite them. Distinguish those inherited edits from the redirect's new work in the candidate evidence.
6. Material scope expansion invalidates the original candidate pin and completion gates. Require a fresh full gate set and independent review against the final exact candidate.

Do not report "redirect applied" from the queue response alone; that is transport evidence, not execution evidence.
