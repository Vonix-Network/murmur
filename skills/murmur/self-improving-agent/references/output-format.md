<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## Output Format

### Evaluation Report:
```
### Evaluation: [agent name] on [task description]

| Criterion | Score | Justification |
|-----------|-------|---------------|
| Accuracy | 4 | [specific explanation] |
| Completeness | 2 | [specific explanation] |
| ... | ... | ... |

**Overall:** [average score] / 5
**Weakest area:** [criterion name]
**Root cause:** [prompt gap / ambiguity / conflict / capability limit / context gap]
```

### Iteration Report:
```
### Prompt Iteration [N]: [agent name]

**Problem:** [what was wrong — criterion, score, example]
**Diagnosis:** [root cause type and specific analysis]
**Change:**
  - Before: "[original prompt text]"
  - After: "[modified prompt text]"
**Rationale:** [why this change should help]

### Test Results
| Criterion | Before | After | Delta |
|-----------|--------|-------|-------|
| [name]    | [score]| [score]| [+/-] |
| ...       | ...    | ...   | ...   |

**Overall:** [before avg] → [after avg] ([+/- delta])
**Regressions:** [none / list any criteria that got worse]
```
