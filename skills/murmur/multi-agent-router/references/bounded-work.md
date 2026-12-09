<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Bounded work

```bash
opencode run "$(< /absolute/repo/.workflow/task.md)" --format json
```

Use `-f` only for explicitly scoped files. For interactive iteration, use a PTY/background session; exit with Ctrl+C or process termination, never `/exit`. Keep one repository/worktree per session and do not share a write tree with another worker.
