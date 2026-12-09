<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Codex-specific gates

- Inspect `codex exec --help` before relying on flags; CLI versions can change the accepted syntax.
- Use a unique output file and transcript per attempt.
- Do not ask Codex to write the same artifact path captured by `-o`; `-o` writes the final message.
- Treat exit status, a marker, and final prose as self-report until the parent reads and validates the exact output file.
- Parent reruns deterministic gates. Independent verifiers use read-only execution, exact candidate identity, `mutations_made:false`, and separate Hermes acceptance/effect authority.
