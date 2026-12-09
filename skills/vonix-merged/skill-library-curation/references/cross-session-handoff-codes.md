# Cross-session handoff codes

Use when the owner stops one agent mid-work and tells another agent to finish, especially with an explicit handoff code.

## Trigger shapes

- “stop, another agent will finish: code NNNNN”
- “continue work from other chat, look for code NNNNN”
- “as well as work from here” after naming a handoff

## Procedure

1. Search session history for the exact code string.
2. Open the matched session and read the stop point, last successful patches, and any REJECT/VERIFICATION_BLOCKED findings.
3. Inspect live files before trusting the transcript: the handoff session may have partially applied edits.
4. Build a successor plan that lists:
   - already done (do not redo);
   - remaining defects with exact paths;
   - backups;
   - gates;
   - out of scope.
5. IF the owner also asks to save tokens, THEN parent-plan + Luna-implement for bulk edits; parent keeps gates/report.
6. IF the owner only said stop to the other agent, THEN do not resume that workstream until this session’s owner message reopens it.

## Pitfalls

- Treating the handoff code as proof the candidate is frozen — always re-hash live files.
- Replaying stale verifier verdicts after later patches.
- Continuing the stopped agent’s todos after an explicit stop without a new owner reopen.
- Expanding into a full library rewrite when the handoff was a bounded remaining-defect list.

## Done when

- The source session and live file state are reconciled.
- The successor packet names exact remaining paths.
- No work proceeds under the stopped agent’s implied authority alone.
