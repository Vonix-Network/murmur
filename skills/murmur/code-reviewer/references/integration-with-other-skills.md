<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## Integration with Other Skills

**subagent-driven-development:** Run this after EACH task as the quality gate.
The two-stage review (spec compliance + code quality) uses this pipeline.

**test-driven-development:** This pipeline verifies TDD discipline was followed —
tests exist, tests pass, no regressions.

**plan:** Validates implementation matches the plan requirements.
