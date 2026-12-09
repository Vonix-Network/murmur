# Deterministic web_search enforcement — beyond the SOUL.md prose ladder

Session-specific detail for the "Third evolution" bullet in SKILL.md §Prompt enforcement.
Context: operator (WeedMeister) reported Nyx "isn't using web search" and asked for a
best-practice setup. The prose hard gate + persistence clause were already shipped and had
NOT moved the needle. This documents the escalation that did.

## 1. Diagnose with the REAL log format (correct the earlier tally)

Tool calls in `agent.log` are logged as: `tool <name> completed (<time>, <chars>)` and errors as
`Tool <name> returned error`. A prior pass grepped for a JSON `"name":"..."` shape and got an
empty result, which is a FALSE zero. Use the real format:

```bash
cd /opt/veltsupport/hermes_home/logs
grep -oE "tool [a-z_]+ completed" agent.log | sed -E 's/tool (.*) completed/\1/' | sort | uniq -c | sort -rn
grep -cE "tool web_search completed" agent.log     # definitive web_search count
head -1 agent.log; tail -1 agent.log               # confirm the time span you are measuring
```

Real finding (5-day span): ~370 `vonix_*` completions, **0 web_search / 0 web_extract**, 243
gameplay-type user questions. BUT **17 `browser_navigate` + 3 `browser_snapshot`** — several
errored (`{"success": false}`), plus a 429 RateLimitError. So the accurate diagnosis is NOT
"GLM never touches the web": it reached for the **browser toolset instead of the lighter
web_search**, and otherwise stayed inside `vonix_*` and deflected. Do not overclaim "zero web";
say "zero web_search specifically." Note also `agent.disabled_toolsets` now includes `browser`,
so `web_search` is the only online path going forward.

## 2. The actual best-practice setup is already the gateway path

Per Hermes docs (`/docs/user-guide/features/tools` + landing page): the recommended web-search
setup is the `web` toolset (`web_search`+`web_extract`) through the **Nous Tool Gateway**
(`hermes setup --portal` / `hermes model`). Nyx already had `web.backend: firecrawl` +
`web.use_gateway: true`, `toolsets: ['web']`. So "best-practice web search setup" was NOT a
plumbing change — the plumbing was correct. The gap was making the weak model USE it.

## 3. The config-flag root cause (check this FIRST next time)

`agent.*_guidance` flags had been turned OFF on Nyx; their shipped defaults in
`hermes_cli/config.py` are `True`:

| flag | shipped default | Nyx had | effect |
|------|-----------------|---------|--------|
| `task_completion_guidance` | True | **False** | "finish the job, don't stub, don't fabricate when blocked" → maps to "escalate to web_search vs quit after wiki miss" (~80 tok) |
| `intent_ack_continuation` | auto | (default) | set **true** → catches "says let me check, emits no tool call" on non-codex models (GLM); injects execute-now nudge, loops (cap 2/turn) |
| `parallel_tool_call_guidance` | True | **False** | batches independent lookups (~70 tok) |

A past token-trimming pass almost certainly disabled these. Restoring them is the documented,
model-agnostic root-cause fix. Apply via the console script (NOT `python3 -m hermes_cli` — no
`__main__`), as the service user so ownership stays `veltsupport:veltsupport 0600`:

```bash
HERMES=/usr/local/lib/hermes-agent/venv/bin/hermes
sudo -u veltsupport env HERMES_HOME=/opt/veltsupport/hermes_home $HERMES config set agent.task_completion_guidance true
sudo -u veltsupport env HERMES_HOME=/opt/veltsupport/hermes_home $HERMES config set agent.intent_ack_continuation true
sudo -u veltsupport env HERMES_HOME=/opt/veltsupport/hermes_home $HERMES config set agent.parallel_tool_call_guidance true
```

## 4. The pre_llm_call injector (deterministic layer)

In `plugins/trust-gate-public/__init__.py`:
- A keyword classifier `_looks_like_gameplay_question(text)` over the last user message.
- A `pre_llm_call` hook returning `{"context": "<mandatory-search directive>"}` when the classifier fires.
- Register: `ctx.register_hook("pre_llm_call", _on_pre_llm_call)`.

**Classifier bug that WILL bite:** substring matching matches inside words. `ore` matched
"st**ore** link"; `what is the` fired on account questions. Fix: word-boundary regex for
single-word terms (`re.search(r"\b" + re.escape(term) + r"\b", low)`), keep multi-word phrases
as substring, and drop over-generic phrases (`what does`, `what is the`). Validate with a table
of ~14 cases (gameplay → True; account/store/ban/password/staff-lane → False) before shipping.

**Why not `transform_llm_output` as the backstop:** that hook receives no tool-call history for
the turn, so it cannot know whether web_search was actually called; rewriting "I couldn't find"
there risks clobbering legitimate answers. Leave the deflection markers defined but do not hook
them destructively.

## 5. Verify + restart discipline (same as every hermes_home edit)

- Run the ExecStartPre gate first: `HERMES_HOME=... /opt/veltsupport/bin/verify.sh` (exit 0).
- If you edited plugins/config AS ROOT, `chown veltsupport:veltsupport` + `chmod 600` the files;
  the CLI `config set` route keeps ownership correct automatically. Root-owned config.yaml or
  plugin `__init__.py` → service user gets Permission denied → ExecStartPre `2/INVALIDARGUMENT`
  → gateway falls back to defaults. Confirm with `sudo -u veltsupport head -1 <file>`.
- Restart, then confirm: `Connected as NyxChan#...` in logs, plugins registered, and NO
  "Failed to parse config.yaml: Permission denied" / "falling back to .env" lines.
- The ONLY real proof the fix worked is the live web_search count climbing off 0 on real
  gameplay traffic — everything else is inference. Offer a daily cron that tallies
  web_search vs vonix_* vs browser_* to measure objectively.

## 6. Model recommendation (if prose+config+injector still insufficient)

GLM-5.2 free-tier is a weaker tool-gating instruction-follower. Stronger FREE OpenRouter
alternatives for reliable tool calling: `deepseek/deepseek-chat-v3:free`,
`openai/gpt-oss-120b:free` (native function-calling + browse discipline), `meta-llama/llama-4-*:free`.
The deterministic layers above are model-agnostic and should be kept regardless of model.
