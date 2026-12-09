<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## Rules

- **Be specific.** "This might have issues" is useless. "This SQL query interpolates user input on line 42 without parameterization, which allows SQL injection" is useful.
- **Show, don't just tell.** When suggesting a fix, include a brief code example.
- **Respect intent.** If the author made a deliberate trade-off, acknowledge it. Don't rewrite their approach — suggest improvements within their design.
- **Don't nitpick style unless asked.** If the project has a linter or formatter, trust it. Only comment on style if it hurts readability.
- **Limit volume.** Aim for the top 5-10 most impactful findings. A review with 40 comments is overwhelming and counterproductive.
- **Acknowledge good work.** If the change is well-done, say so briefly. Reviews that only list problems are demoralizing.
