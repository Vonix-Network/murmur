<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Quick Reference

```text
Flow: inspect → pin → plan → candidate → deterministic gates → read-back → independent verify → accept/effect gate

Hermes: -z, --usage-file, --skills, --toolsets, --max-turns, --resume, --worktree, --safe-mode
Codex: codex exec, -m, -c model_provider=routera, -C, -s, --ephemeral, exec resume
Claude Code: -p, --model, --max-turns, --allowedTools, --output-format, --resume, --bare
Grok Build: `--prompt-file`, `-m grok-4.6`, `--reasoning-effort high|medium`, `--cwd`, `--max-turns`, `--permission-mode`, `--output-format`, `--no-alt-screen`; omit `--disallowed-tools Agent` only for explicitly approved native disjoint subagent fan-out

Roles: planner | implementer | researcher | classifier | read-only verifier
Worker statuses: candidate_complete | blocked | needs_escalation | failed
Review verdicts: accept | reject | escalate | operator_action_required
```
