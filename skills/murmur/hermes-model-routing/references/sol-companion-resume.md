# Sol companion session resume

Owner preference: reuse one Sol session as a teammate for mid-work questions (setup, routing nits) instead of a new `codex exec` for every question. Luna is not the lane for SOUL/MEMORY/skill-setup questions.

## First launch (unchanged)

```bash
codex exec -m openai/gpt-5.6-sol -s read-only --skip-git-repo-check \
  -C /tmp/sol-<ticket> -o /tmp/sol-<ticket>/verdict.txt \
  - < /tmp/sol-<ticket>/brief.md
```

Record the transcript `session id`. Marker `SOL_ROUTE_OK` is transport only.

## Resume (different flag set)

`codex exec resume` does **not** accept `-s` or `-C`. If a flag is rejected, run `codex exec resume --help`, not parent `codex exec --help`.

```bash
codex exec resume <SESSION_ID> --skip-git-repo-check \
  -o /tmp/sol-<ticket>/followup.txt \
  - < /tmp/sol-<ticket>/followup.md
```

Without `--skip-git-repo-check`, resume fails when cwd is not a trusted git repo.

A warning that the model shortened from `openai/gpt-5.6-sol` to `gpt-5.6-sol` is diagnostic, not a route change. Still require a complete durable verdict file.

## Authority

Resume preserves lineage. It is **not** a fresh independent verification of a changed candidate. Material pin changes need a new candidate-pinned Sol run. Advisory answers (`KEEP_LUNA_FACE`, etc.) are not face-switch or effect authority.
