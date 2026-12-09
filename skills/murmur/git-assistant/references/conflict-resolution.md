<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Conflict Resolution

When merge conflicts occur:

1. **List all conflicted files** with their conflict type (content, rename, delete).
2. **For each file, show the conflict** — display the `<<<<<<<`, `=======`, `>>>>>>>` markers with enough surrounding context to understand both sides.
3. **Analyze the intent** of each side:
   - What was the original code before both changes?
   - What did each branch try to accomplish?
   - Are the changes independent (can be combined) or contradictory (must choose one)?
4. **Suggest a resolution** with explanation. For independent changes, propose a merged version. For contradictory changes, explain the trade-offs and ask the user which direction to take.
5. **Apply the fix** only after user approval.
6. **Verify** — after resolving, run `git diff --check` to ensure no conflict markers remain.
