# Framework primitives audit for scoped support bots

Source-of-truth deep dive against `/usr/local/lib/hermes-agent/`
(verified 2026-07-07). Use this reference when architecting or auditing a
public-facing Hermes support bot — it maps every relevant framework
primitive to the "am I using it right?" question.

## 1. Profile system vs standalone HERMES_HOME

**Source:** `hermes_cli/profiles.py` (module docstring, line 1-19).

A profile IS just a `HERMES_HOME` directory at `~/.hermes/profiles/<name>/`.
No process-level isolation, no separate Python venv, no separate source
tree — path-based only. The plugin session-key namespace derives from
`HERMES_HOME` via `PluginContext.profile_name` (`plugins.py:367`).

**When a standalone `HERMES_HOME` under `/opt/<name>/` beats a profile:**

- Different system UID (unprivileged user with `--no-create-home`)
- Systemd sandbox (`ProtectHome=tmpfs`, `ReadWritePaths=/opt/<name>`)
- FHS-compliant location for site-local services
- Physically separate filesystem prefix from `/root/.hermes`

**What you lose by going standalone:** `hermes -p <name> <cmd>` ergonomics,
`hermes profile create --clone`, multiplex-under-one-gateway. Add a
`<name>` wrapper script that exports `HERMES_HOME` and forks `hermes` if
you want the ergonomics without the profile machinery.

## 2. Plugin `register_tool` vs MCP for curated knowledge

**Source:** `hermes_cli/plugins.py:389` `PluginContext.register_tool()`;
`website/docs/user-guide/features/mcp.md`.

The MCP doc explicitly says MCP is for tools that **"already exist
somewhere else"** — GitHub, Linear, filesystems, browser stacks. It is
NOT the recommended pattern for tools you write for a single Hermes
deployment.

For a curated support-bot knowledge base (FAQ, mod DB, server list):

```python
# In your trust-gate plugin's register(ctx):
ctx.register_tool(
    name="vonix_faq_search",
    toolset="veltsupport",              # your own toolset name
    schema={
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "limit": {"type": "integer", "default": 5},
        },
        "required": ["query"],
    },
    handler=handle_vonix_faq_search,    # sync or async callable
    is_async=True,
    description="Search curated Vonix FAQ.",
    emoji="📖",
)
```

**Then also whitelist `vonix_faq_search` in your `pre_tool_call`
allowlist** — otherwise the trust gate blocks your own tool. This is a
common self-inflicted wound.

MCP is idiomatic only if (i) data lives in another process anyway,
(ii) you want to share with Claude Desktop / other MCP clients, or
(iii) tools are written in a non-Python language.

## 3. Complete hook enumeration (VALID_HOOKS)

**Source:** `hermes_cli/plugins.py:135` — authoritative.

| Hook | Fires | Return value effect |
|---|---|---|
| `pre_tool_call` | Before any tool | `{"action":"block","message":str}` vetoes |
| `post_tool_call` | After tool | Observer |
| `transform_terminal_output` | After terminal command | Return str to replace |
| `transform_tool_result` | After tool result | Return dict to modify — **useful for scrubbing tool output BEFORE model sees it** |
| `transform_llm_output` | Before delivering response | Return str to replace (see kwarg-name pitfall in main skill) |
| `pre_llm_call` | Once per turn before tool-loop | Return `{"context": str}` to prepend to user message |
| `post_llm_call` | After LLM | Observer |
| `pre_verify` | Before verification stop | `{"action":"continue","message":str}` keeps going |
| `pre_api_request` / `post_api_request` / `api_request_error` | Around raw API | Observer |
| `on_session_start` / `on_session_end` / `on_session_finalize` / `on_session_reset` | Session lifecycle | Observer |
| `subagent_start` / `subagent_stop` | Delegation | Observer |
| `pre_gateway_dispatch` | Gateway received message, before auth+dispatch | `skip` / `rewrite` / `allow` |
| `pre_approval_request` / `post_approval_response` | Approval flow | Observer (cannot veto) |
| `kanban_task_claimed/completed/blocked` | Kanban | Observer |

**No `pre_system_prompt` hook exists.** That is why the identity-string
monkeypatch is necessary (see main skill's "framework identity strings
leak past SOUL.md" section).

**Two hooks under-used by most public-bot setups:**

- **`pre_llm_call`** — inject a short per-turn persona reinforcement
  ("You are Velt; refuse anything about infra") that survives long
  threads. Returned `{"context": str}` is prepended to the user message.
- **`transform_tool_result`** — scrub tool outputs BEFORE the model
  narrates them. `transform_llm_output` catches leaks AFTER the model
  has already seen an infra path in a tool result; scrubbing here
  prevents the model from ever knowing.

## 4. Session reset policies (framework-native context poisoning defense)

**Source:** `gateway/config.py:309` `SessionResetPolicy`;
`gateway/run.py:7451` `_session_expiry_watcher`;
`gateway/session.py:822` `build_session_key`.

Default `SessionResetPolicy(mode="both", at_hour=4, idle_minutes=1440)`
means sessions live **24 hours idle**. For a public Discord support bot
that is far too long — one poisoned session bleeds context between users
all day.

**Recommended config for a public Discord bot:**

```yaml
gateway:
  default_reset_policy:
    mode: idle
    idle_minutes: 60
  reset_by_platform:
    discord:
      mode: idle
      idle_minutes: 30           # aggressive: new context every 30 min idle
      notify: false              # never spam public channels
  reset_by_type:
    group:
      mode: idle
      idle_minutes: 30
    dm:
      mode: idle
      idle_minutes: 60

agent:
  max_turns: 20                  # public support doesn't need 90
```

Session key construction (Discord, verified):

- DM: `{ns}:discord:dm:{chat_id}[:{thread_id}]` — per-user, per-thread
- Guild channel: `{ns}:discord:group:{chat_id}[:{user_id}][:{thread_id}]`
  — `group_sessions_per_user` (default true) appends `user_id`

Separate from reset policy: hardcoded `_AGENT_CACHE_IDLE_TTL_SECS =
3600.0` in `gateway/run.py:67` evicts cached AIAgent objects after 1 h
idle to free memory (does NOT end the session, only drops the cache).

## 5. Auxiliary models — different model per task

**Source:** `hermes_cli/main.py:3198` `_AUX_TASKS`;
`agent/auxiliary_client.py`; `hermes_cli/plugins.py:998`
`register_auxiliary_task`.

Built-in aux task keys: `vision`, `compression`, `web_extract`,
`approval`, `mcp`, `title_generation`, `tts_audio_tags`, `skills_hub`,
`triage_specifier`, `kanban_decomposer`, `profile_describer`, `curator`.

Each has an independent config block:

```yaml
auxiliary:
  compression:
    provider: openrouter        # or gemini, anthropic, ...
    model: google/gemini-2.5-flash-lite
  title_generation:
    provider: openrouter
    model: google/gemini-2.5-flash-lite
  web_extract:
    provider: openrouter
    model: google/gemini-2.5-flash-lite
```

**For a public support bot:** pin `compression`, `title_generation`,
`web_extract` to a cheap fast model so long threads compress without
burning main-model budget. Configure via `hermes model → Configure
auxiliary models` or `hermes config set auxiliary.<task>.model <id>`.

**Plugin-defined aux tasks** — `ctx.register_auxiliary_task(key,
display_name, description, defaults)` — lets you add a NEW task with its
own `auxiliary.<key>.*` block. This IS the sanctioned "different model
for classification / moderation" primitive:

```python
ctx.register_auxiliary_task(
    key="veltsupport_moderation",
    display_name="Moderation classifier",
    description="Advisory strike counter for public bot inputs",
    defaults={"provider": "auto", "model": "", "timeout": 5},
)
```

Then the operator can pin it in config.yaml without touching plugin code.
Route your P1 advisory classifier (LLM-Guard-style) through this rather
than baking a provider dependency into the plugin.

## 6. System prompt precedence (exact code path)

**Source:** `agent/system_prompt.py:113-165`
`build_system_prompt_parts`, `agent/prompt_builder.py:126`, `:136`,
`:1797`.

```
[STABLE TIER — cached, never re-rendered mid-session]
1. IF (agent.load_soul_identity or not agent.skip_context_files)
      AND HERMES_HOME/SOUL.md exists & non-empty & passes threat_scan:
     -> SOUL.md content (verbatim, after context-length truncation)
   ELSE:
     -> DEFAULT_AGENT_IDENTITY  (constant in agent/prompt_builder.py:126)
2. HERMES_AGENT_HELP_GUIDANCE  (constant, ALWAYS appended -- no gate)
3. TASK_COMPLETION_GUIDANCE    (gated by agent.task_completion_guidance
                                 AND tools loaded, default True)
4. PARALLEL_TOOL_CALL_GUIDANCE (gated by agent.parallel_tool_call_guidance
                                 AND tools loaded, default True)
5. Tool guidance blocks (memory, session_search, skill_manage) - conditional
6. Kanban worker guidance - conditional
7. Environment / platform / model-family hints

[CONTEXT TIER - cached]
8. If not skip_context_files:
   - AGENTS.md (project cwd)
   - .cursorrules (project cwd)
   - user-supplied system_message
   (SOUL.md NOT re-included here - it appears only once, as identity)

[VOLATILE TIER - re-rendered every turn]
9. Memory snapshot, USER profile, external memory-provider block, timestamp
```

**Key clarifications:**

- `hermes_cli/default_soul.py` is NOT loaded into any prompt. It contains
  `DEFAULT_SOUL_MD` (starter content seeded to `HERMES_HOME/SOUL.md` on
  first-run) and `is_legacy_template_soul()` (detects old comment-only
  templates safe to upgrade). Runtime identity fallback is
  `DEFAULT_AGENT_IDENTITY` in `agent/prompt_builder.py:126` — a different
  constant.
- `persona.md` is NOT a Hermes-native filename. If loaded, it's via a
  custom plugin or as project context under `AGENTS.md` / `.cursorrules`.
- The `/personality` slash command is an in-session overlay layered on
  top of SOUL.md; irrelevant for headless gateway sessions.

**Trim knobs worth flipping for a support bot** (both add noise/tokens
aimed at code-agent workflows):

```yaml
agent:
  task_completion_guidance: false
  parallel_tool_call_guidance: false
```

## 7. Reference deployment for a scoped support bot

There is **no first-party Nous doc or blog post** for a customer support
/ community bot reference deployment. Grep of `website/docs/` shows no
`customer-support`, `community-bot`, or `scoped-assistant` page. Nous
ships the primitives; the assembly is left to operators.

The de-facto reference is this skill (`public-support-hermes-bot-
hardening`). Consider upstreaming the four-layer pattern as
`website/docs/user-guide/deployment/community-bot.md`.

## 8. CLI audit commands (drift detection)

**Recommended `ExecStartPre` gate — add BEFORE the behavioral verify:**

```bash
sudo -u <serviceuser> env HERMES_HOME=/opt/<name>/hermes_home bash -c '
  set -e
  hermes doctor
  hermes tools list | grep -qv "^terminal$" || { echo "terminal enabled!" >&2; exit 1; }
  hermes tools list | grep -qv "^file$"     || { echo "file enabled!"     >&2; exit 1; }
  hermes tools list | grep -qv "^code_execution$" || { echo "code_exec enabled!" >&2; exit 1; }
  hermes config get agent.max_turns
  hermes plugins list | grep -q trust-gate-public || { echo "trust gate not loaded!" >&2; exit 1; }
'
```

Full audit inventory (run manually or in a nightly cron):

```bash
export HERMES_HOME=/opt/<name>/hermes_home
hermes doctor --verbose
hermes config get                     # full effective config
hermes config get agent
hermes config get plugins
hermes config get gateway.platforms.discord
hermes config get gateway.default_reset_policy
hermes config get gateway.reset_by_platform
hermes config get auxiliary
hermes tools list
hermes plugins list
hermes plugins doctor <name>
hermes mcp list
hermes memory status                  # should be OFF
hermes curator status                 # should be pinned/off
hermes sessions browse
hermes gateway status
hermes gateway logs
```

## 9. Upstream feature-request candidates

The following knobs do NOT exist and would eliminate ~60% of the fragile
monkeypatch code in a trust-gate plugin. Filing these PRs upstream is
the durable fix:

1. **`agent.hermes_help_guidance: false`** — parallel to the existing
   `agent.task_completion_guidance` gate. Would let a persona replace the
   identity block without patching `HERMES_AGENT_HELP_GUIDANCE`.

2. **`agent.identity_override: "..."`** — replace `DEFAULT_AGENT_IDENTITY`
   from config. Would let operators fully own the identity slot without
   Python.

3. **`pre_system_prompt` hook** in `VALID_HOOKS` — fires before
   `build_system_prompt_parts` returns, allows a plugin to rewrite any
   stable-tier part. This is the durable extension point that the
   current monkeypatch pattern approximates.

Until these land, the monkeypatch pattern in the main skill (patching
`agent.prompt_builder`, `agent.system_prompt`, and
`agent.codex_responses_adapter`) is the load-bearing fix.
