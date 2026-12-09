<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## How to Run

Use `read_file`, `search_files`, `terminal`, `execute_code`, `patch`, `write_file`, `web_search`, `web_extract`, `vision_analyze`, `browser_navigate`, `delegate_task`, `image_generate`, `text_to_speech`, `cronjob`, `memory`, and `skill_view` as needed. Use `execute_code` for mechanical reduction or structured validation. Use `delegate_task` only for bounded, non-sensitive Hermes-native children. Invoke external workers through the `terminal` tool; launch one bounded background job with completion notification for long work rather than polling.

Canonical route shapes:

```text
# Hermes face/one-shot
hermes -z "<bounded brief>" --usage-file <unique-run-path>

# Codex candidate or Sol verifier
codex exec -m openai/gpt-5.6-<terra|luna|sol> -c model_provider=routera -C /absolute/repo -s <read-only|workspace-write> "<brief>"

# Claude Code candidate/review
claude -p "<brief>" --model <approved-id> --max-turns <N> --allowedTools <allowlist> --output-format json

# Grok Build non-sensitive candidate (verified Grok CLI 1.0.5)
grok --prompt-file /absolute/path/task.md -m grok-4.6 \
  --reasoning-effort high --cwd /absolute/repo --always-approve \
  --max-turns 100 --permission-mode auto --output-format plain --no-alt-screen
# Use --reasoning-effort medium only for bounded mechanical/static lanes.
# Omit --disallowed-tools Agent only when native disjoint subagent fan-out is explicitly wanted; otherwise include it to keep one worker.
# The stale --model/--single recipe is not canonical for this installed CLI.
```

Use the exact live `grok --help` syntax and model ID from `grok models` before invocation. Claude Code Opus 5 is available through Claude Code, not Routera Hermes paths. Model identity comes from the selected route; prompt the work role only—never role-play a model.
