# Gate when RESULT exists, not when the PTY exits

A Grok 1.0.x PTY session can sit on “Responding” for minutes after it has already written:

- `.workflow/<task>-RESULT.json` with `candidate_complete|blocked|needs_escalation|failed`;
- screenshots / defect inventory / lead summary;
- the owned source edits.

That wrap is not more candidate work. Do not wait for process exit before parent gates.

## Rule

1. Read the durable RESULT and artifact mtimes.
2. Check owned source mtimes (exclude `node_modules`, `.next`, `tsconfig.tsbuildinfo`).
3. IF owned sources stopped changing and RESULT is schema-valid, THEN pin the tree and run parent gates.
4. IF owned sources are still changing, THEN wait — a RESULT written mid-edit is stale.
5. Worker exit 0, TUI “Responding”, and `candidate_complete` remain non-acceptance.

Multi-turn argv and `--prompt-file` single-turn trap: `references/grok-cli-multi-turn-dispatch.md`.
