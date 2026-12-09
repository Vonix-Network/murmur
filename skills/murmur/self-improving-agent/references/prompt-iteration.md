<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## Prompt Iteration

When a weakness is diagnosed as a prompt issue:

1. **Propose a change.** Write the specific modification to the prompt:
   - For gaps: Add a new instruction or rule.
   - For ambiguity: Rewrite the unclear section with more specificity.
   - For conflicts: Remove or reconcile the contradicting instructions.
2. **Explain the rationale.** State what the change addresses and what improvement is expected.
3. **Show the diff.** Present the before/after of the prompt section being modified.
4. **Test the change.** Run the modified prompt against the same task(s) that exposed the weakness.
5. **Measure impact.** Re-score using the same criteria. Report the delta.

### Iteration Rules

- **Change one thing at a time.** If you modify multiple prompt sections simultaneously, you cannot attribute improvement to any specific change.
- **Test against the same tasks.** Comparing scores across different tasks is meaningless.
- **Keep a changelog.** Record every iteration with: what changed, why, score before, score after.
- **Stop when diminishing returns hit.** If two consecutive iterations show less than 0.5 average score improvement, the prompt is likely near its ceiling for the current model and task set.
- **Preserve what works.** When changing a prompt section, verify that previously passing tasks still pass. Regressions are worse than stagnation.
