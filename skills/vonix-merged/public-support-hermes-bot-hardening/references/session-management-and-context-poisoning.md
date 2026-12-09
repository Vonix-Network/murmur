# Session management and context poisoning defense

Public support bots suffer a specific self-reinforcing drift problem: the model produces one bad response (e.g. "I'm Hermes Agent"), that reply goes into conversation history, next turn the model sees its own prior output and re-anchors on it. The longer the thread, the harder the persona is to recover.

Verified on VeltSupport 2026-07-07: a Discord thread session accumulated **91 messages over 4 hours** of framework-identity leaks. After every prompt/plugin fix I made, the model KEPT saying "I'm Hermes" — because it was reading its own poisoned history. Only archiving the session made the fixes visible.

## How Hermes keys sessions (verified in `gateway/session.py:822`)

Session key namespace prefix: `agent:main:` (default profile) or `agent:profile:<name>:` (multiplex).

Discord specifically:
- **DM:** `{ns}:discord:dm:{chat_id}[:{thread_id}]` — per-user, per-thread.
- **Guild channel:** `{ns}:discord:group:{chat_id}[:{user_id}][:{thread_id}]`.
- `group_sessions_per_user: true` (default) appends `user_id` for guild channels.
- `thread_sessions_per_user: false` (default) makes threads shared.

**Same key → session reused with all prior history.** Different key → fresh session.

That means: a busy Discord support channel can accumulate one long session per user per thread that lives until manually reset. The default idle timeout is **1440 minutes (24 hours)** — way too long for a public bot.

## Framework-native fix: `SessionResetPolicy` (`gateway/config.py:309`)

Add to `config.yaml`:
```yaml
gateway:
  default_reset_policy:
    mode: idle           # "daily" | "idle" | "both" | "none"
    idle_minutes: 60
    notify: false
    bg_process_max_age_hours: 24
  reset_by_platform:
    discord:
      mode: idle
      idle_minutes: 30   # aggressive — 30-min idle → fresh session
      notify: false      # don't spam public channels with reset notices
  reset_by_type:
    group:
      mode: idle
      idle_minutes: 30
```

The background `_session_expiry_watcher` runs every 5 min, marks expired sessions, fires `on_session_finalize` hooks, and evicts the cached agent object.

**Additional pruning** (separate from reset) — `sessions.auto_prune` deletes ended-and-old rows from `state.db`:
```yaml
sessions:
  expiry_minutes: 30
  auto_prune: true
  retention_days: 7
  vacuum_after_prune: true
  min_interval_hours: 24
```

## Manual reset for a live poisoned session

Sometimes you can't wait for auto-expiry (e.g. mid-debug, need the model to stop parroting a leaked identity right now):

```python
import sqlite3, time
c = sqlite3.connect('/opt/{app}/hermes_home/state.db')
now = time.time()
# Archive every open Discord session
c.execute("""
    UPDATE sessions
       SET archived=1,
           ended_at=?,
           end_reason='persona-migration-reset'
     WHERE source='discord' AND archived=0
""", (now,))
c.commit()
```

Next Discord message → fresh session with clean state.

## Production-pattern recommendations (from subagent research 2026-07-07)

The research surfaced 5 approaches used by production support bots:

1. **Short fixed windows** — keep only last N=3-5 turns. Anything older dropped or summarized.
2. **Selective history pruning** — filter out assistant turns that failed a persona classifier before re-feeding. If last assistant turn contains `["I'm an AI", "large language model", "Hermes", "Nous", "OpenAI"]`, drop it and replace with `[previous turn omitted]`.
3. **Fresh session per user turn** — extreme: no history at all. Works for FAQ/lookup bots (90% of typical support traffic). Breaks multi-turn troubleshooting.
4. **Summarize-and-reinforce** — every N turns, replace history with `[Summary: user asked X, you answered Y]` in a system-role message. Also re-inject the identity block.
5. **Stateful intent monitor** (arxiv.org/html/2602.16935v1 "DeepContext") — RNN-based drift detector. Overkill for a support bot.

Hybrid used on VeltSupport:
- Default: 30-min idle reset (framework-native).
- Opt-in threading: 3-turn max window when replies chain.
- Hard reset trigger: if the classifier detects persona drift in the last assistant message, discard all history and inject a strong identity prefix on the next call.
- 7-day auto-prune of ended sessions.

## Sources

- getmaxim.ai/articles/how-context-drift-impacts-conversational-coherence-in-ai-systems
- github.com/orgs/community/discussions/163655 (multi-turn context loss)
- emergentmind.com/topics/persona-drift
