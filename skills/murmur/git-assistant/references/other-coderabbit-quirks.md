<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Other CodeRabbit quirks

- The `.coderabbit.yaml` schema reference: https://docs.coderabbit.ai/reference/configuration
- `review_status: true` posts a status check; `false` skips the check (useful if the check is causing branch protection issues but you still want reviews)
- `chat.auto_reply: true` enables `@coderabbitai <question>` style interaction in PR comments (asking the bot to explain a finding, suggest an alternative, etc.)
- The bot username is `coderabbitai` (no hyphen). `coderabbit-ai` will not page it.
- For an explicit list of files for the bot to focus on: `@coderabbitai review focus on src/foo/bar.py`
- Skipping a path globally: `path_filters` in YAML, supports gitignore syntax.
