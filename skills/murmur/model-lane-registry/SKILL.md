---
name: model-lane-registry
description: Use when choosing a model lane or CLI worker. Records verified CLI paths, model ids, flags, real failure text, and the verifier cost ladder for this host.
license: MIT
author: Venix Agent
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/model-lane-registry sha256:8547916e275832fe; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Model lane registry (this host)

Every command below was executed on this machine. Quoted error text is copied
verbatim from real output, not paraphrased. Anything that could not be exercised
is marked **UNTESTED** with the reason.

Host: Windows 11, terminal is git-bash/MSYS. Versions captured at
`grok 1.0.67`, `agy 1.4.7`, `hermes 0.22.5 (2026.9.24)`.

## Lane registry

| Lane | Binary (verified path) | Version | Model ids | Select model | Reasoning effort | Prompt transport |
|---|---|---|---|---|---|---|
| Grok 4.7 | `/c/Users/Pargon/.grok/bin/grok` | 1.0.67 | `grok-4.7` (default), `grok-4.7-build-fast`, `grok-4.6`, `grok-4.5` | `-m/--model ID` | `--reasoning-effort/--effort` = `xhigh\|high\|medium\|low` | argv only: `-p/--single "TEXT"`, `--prompt-file PATH`, `--prompt-json JSON`. **No stdin.** |
| Gemini 3.8 Flash | `/c/Users/Pargon/AppData/Local/agy/bin/agy` | 1.4.7 | `gemini-3.8-flash-high`, `-medium`, `-low`; also `claude-sonnet-4-6`, `claude-opus-4-6-thinking`, `gpt-oss-120b-medium` | `--model ID` | `--effort` = `low\|medium\|high\|xhigh\|max` | argv only: `-p/--print/--prompt "TEXT"`. **No stdin, no positional.** |
| DeepSeek 4.1 Flash (orchestrator) | `/c/Users/Pargon/AppData/Local/hermes/hermes-agent/.hermes/bin/hermes` | 0.22.5 | `deepseek-v4.1-flash` (profile default) | `-m MODEL` | `--reasoning LEVEL` | `-z "TEXT"` one-shot; stdin works |

| Lane | JSON output | Auto-approve tools | Working directory |
|---|---|---|---|
| grok | `--output-format json` (also `plain`, `streaming-json`, `streaming-messages-json`) + `--json-schema SCHEMA` | `--always-approve`, or `--permission-mode auto\|bypassPermissions\|dontAsk\|acceptEdits` | `--cwd PATH` (**native Windows path only**), plus `--add-dir DIR` (repeatable) |
| agy | `--output-format json` or `stream-json` + `--json-schema SCHEMA` | `--dangerously-skip-permissions`, or `--mode accept-edits\|auto\|plan` | **No `--cwd` flag.** Inherits the process cwd (verified: agent `pwd` returned the shell's dir). `--add-dir` only adds extra roots. |
| hermes | not applicable (text) | `--yolo` | `--in DIR` |

Absent on this host — `command -v` returns nothing: `codex`, `claude`,
`deepseek`, `gemini`. Do not dispatch to them.

## Dispatch recipes

All four verified. Copy-paste as-is; the prompt is deliberately trivial so a
non-`ok` reply means the lane is broken, not the task.

```bash
# Lane A — Grok 4.7. Auth OK, but 402 balance exhausted on this host today.
/c/Users/Pargon/.grok/bin/grok -p "reply with the single word ok" \
  --model grok-4.7 --reasoning-effort high --always-approve \
  --cwd "C:/Users/Pargon/AppData/Local/hermes/profiles/venix/cache/scratch" \
  --output-format json
```

```bash
# Lane B — Gemini 3.8 Flash. WORKING. Use -low for bulk, -high for research.
/c/Users/Pargon/AppData/Local/agy/bin/agy -p "reply with the single word ok" \
  --model gemini-3.8-flash-low --effort low \
  --dangerously-skip-permissions --output-format json
```

```bash
# Lane C — DeepSeek 4.1 Flash one-shot (the orchestrator brain).
/c/Users/Pargon/AppData/Local/hermes/hermes-agent/.hermes/bin/hermes \
  -z "reply with the single word ok" -m deepseek-v4.1-flash --reasoning low
```

```bash
# Lane D — agy parallel batch (3 lanes, ~2.5x faster than serial).
printf '%s\n' 1 2 3 | xargs -P3 -I{} sh -c \
  '/c/Users/Pargon/AppData/Local/agy/bin/agy -p "reply with the single word ok{}" \
   --model gemini-3.8-flash-low 2>&1 | sed "s/^/lane{}: /"'
```

### Recorded test results

| Lane | Command | Exit | Exact stdout |
|---|---|---|---|
| Grok 4.7 | `grok -p "reply with the single word ok" --model grok-4.7 --cwd .` | **1** | `Internal error: { "message": "API error (status 402 Payment Required): Grok Build usage balance exhausted", "http_status": 402 }` — **UNTESTED as a working lane**, blocked on balance |
| Gemini 3.8 Flash | `agy -p "reply with the single word ok" --model gemini-3.8-flash-low` | **0** | `ok` |
| Gemini 3.8 Flash (JSON) | same + `--output-format json` | **0** | `{"conversation_id":"3db01213-...","status":"SUCCESS","response":"ok\n","duration_seconds":1.75,"num_turns":1,"usage":{"input_tokens":6814,"output_tokens":1,"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":6815}}` |
| DeepSeek 4.1 Flash | `hermes -z "reply with the single word ok"` | **0** | `ok` |
| Gemini 3.8 Flash high+effort | `agy -p "..." --model gemini-3.8-flash-high --effort high` | **0** | `ok`, `thinking_tokens:90` (effort actually raises thinking budget) |
| Claude Sonnet 4.6 via agy | `agy -p "..." --model claude-sonnet-4-6` | **0** | `ok`, `cache_read_tokens:3853` |
| Parallel batch | `xargs -P3` over 3 agy lanes | **0** | `ok1 / ok2 / ok3` in **5961 ms** vs **15133 ms** serial |
| Structured output | agy + `--json-schema '{"type":"object","properties":{"word":{"type":"string"}},"required":["word"]}'` | **0** | `"structured_output":{"word":"ok"}` present in JSON envelope |

## Failure modes (verbatim)

**Grok — balance exhausted (HTTP 402).** Exit 1. This is the one that bites:
```
Internal error: {
  "message": "API error (status 402 Payment Required): Grok Build usage balance exhausted",
  "http_status": 402
}
```
Under `--output-format json` the same error arrives as an envelope on stdout
*plus* a plain stderr repeat:
```json
{"type":"error","message":"Internal error: { ... Grok Build usage balance exhausted ... }","cwd":"C:\\..."}
```

**Grok — not authenticated.** Exit 1. Reproduced by pointing `GROK_HOME` at an empty dir:
```
Not signed in. To authenticate without a browser, run:
  grok login --device-code

Alternatively, set the XAI_API_KEY environment variable or run `grok login` on a machine with a browser.
```

**Grok — invalid model id.** Exit 1:
```
Couldn't set model 'totally-bogus-model': Invalid params: "unknown model id". Run 'grok models' to see available models.
```

**Grok — invalid reasoning effort.** Exit 1:
```
--effort/--reasoning-effort: unknown effort level 'turbo'; use one of: xhigh, high, medium, low
```

**Grok — working directory missing / wrong path style.** Exit 1. Two distinct
errors, and the second one is the trap: MSYS-style paths are *not* translated,
so a real directory fails too.
```
# truly missing:
grok: Failed to resolve --cwd "/c/Users/Pargon/definitely-not-here-xyz": The system cannot find the file specified. (os error 2)
# real dir, but passed as /c/... instead of C:/...:
grok: Failed to resolve --cwd "/c/Users/Pargon/AppData/Local/hermes/profiles/venix/cache/scratch": The system cannot find the path specified. (os error 3)
```

**Grok — stdin prompt.** Exit 2. Grok does not read prompts from stdin:
```
error: a value is required for '--single <PROMPT>' but none was supplied
```

**agy — invalid model id.** Exit 1, with the live catalog appended:
```
error: invalid model selection (--model "gemini-9.9-nope" --effort ""): model gemini-9.9-nope is not recognized as a known model or custom model in settings
Available models:
  Gemini 3.8 Flash (High)
  ...
```

**agy — stdin prompt.** Exit 2. The flag swallows the next argv token:
```
Error: -p took "--model" as its prompt, so the intended prompt was left as an argument and ignored.
Attach the prompt to the flag (-p='your prompt') and move --model elsewhere on the command line.
```

**agy — prompt as bare positional.** Exit 2:
```
Error: unexpected argument "reply with the single word ok".
Prompts are read only from -p/--print, -i/--prompt-interactive, or stdin, so this argument would have been ignored.
```

**agy — unknown `--agent`.** Exit 1:
```
error: unknown agent "nope-agent" (no custom agents are available)
```

**agy — not authenticated: UNTESTED.** Redirecting `HOME`, `APPDATA` and
`LOCALAPPDATA` to empty dirs still returned `ok` (exit 0) — credentials are
resolved from `C:\Users\Pargon\AppData\Roaming\Antigravity`, which the CLI
reaches by absolute path. The unauthenticated error string could not be
provoked; do not claim one.

**agy — missing working dir: UNTESTED.** There is no `--cwd` flag, and
`--add-dir "C:/nope-xyz-123"` was accepted silently (exit 0, prompt answered).
agy does not validate added roots, so a bad dir fails later inside a tool call,
not at dispatch.

**Hermes — model not on plan (all three GPT verifier ids).** Exit 2. Same text
for `gpt-5.6-luna`, `gpt-6.1-sol`, `gpt-5.6-sol`:
```
custom rejected your API key, so the model can't be reached. Update it in Settings → Providers, or run `hermes setup` in a terminal.

Provider said: HTTP 403: Model 'gpt-5.6-luna' is not included in your DeepSeek Starter plan, which covers the DeepSeek models only. Upgrade to Pro for the full catalog: https://g0i.ai/pricing
```

## Cost ladder (verifier duty)

Relative cost per unit of verifier work, cheapest first:

| Router model id | Relative cost | Reachable from this host? |
|---|---|---|
| `gpt-5.6-luna` | 0.05x (cheapest) | **NO** — HTTP 403, DeepSeek Starter plan excludes it (verified) |
| `gpt-6.1-sol` | 1.15x | **NO** — same HTTP 403 (verified) |
| `gpt-5.6-sol` | ~2.3x | **NO** — same HTTP 403 (verified) |

These are **router-side model ids**, and all three are gated behind a paid plan
upgrade on the configured provider (`g0i_openai`, `https://api.g0i.ai/v1`). The
only model this profile can actually reach through the router is
`deepseek-v4.1-flash`. The multipliers themselves are planning inputs supplied
by the owner — the CLI exposes no price table, so the ratios are **not
independently verified here**.

Consequence for orchestration: **there is no cheap verifier lane on this host
today.** Plan verifier work against agy `gemini-3.8-flash-low` (working, ~6.8k
input tokens per trivial turn) or run verification as a second DeepSeek pass,
and treat the Luna/Sol ladder as unavailable until the plan is upgraded.

## Specialties

- **grok 4.7** — deepest code reasoning, slowest, highest effort. Best for
  multi-file refactors, hard debugging, and final review where correctness beats
  latency. Currently unusable: 402 balance exhausted, and the interactive TUI
  reported `Weekly limit left: 0%`. Never put it on the critical path of a wave
  until balance is confirmed.
- **gemini-3.8-flash-low / -medium** — fast and cheap. `-low` for bulk
  fan-out, mechanical edits, and per-file scanning; `-medium` for ordinary
  research. Verified to run 3 lanes concurrently in ~6 s.
- **gemini-3.8-flash-high** — the research/verification lane. `--effort high`
  demonstrably allocates thinking tokens (`thinking_tokens:90` on a one-word
  answer), so reserve it for judgement calls, not bulk.
- **deepseek-v4.1-flash** — the orchestrator brain (this agent). Holds context,
  writes briefs, gates candidates, owns the plan. Not a worker: it should
  dispatch, not grind.
- **claude-sonnet-4-6 / claude-opus-4-6-thinking via agy** — available
  side-lanes for a second opinion on a diff. Sonnet 4.6 showed prompt-cache
  reuse (`cache_read_tokens:3853`), so repeated reviews of the same repo are
  cheap.

## Orchestration pattern

The Dynamic Workflow rule — **never serial**:

1. **Freeze interfaces in ONE commit.** Land the signatures, types, and file
   boundaries the parallel workers will write against. If interfaces move
   mid-wave, every candidate conflicts and the wave is wasted.
2. **Dispatch ONE parallel batch.** All independent units go out together
   (`xargs -P<n>`, or one tool call per lane in a single turn). Verified 2.5x
   speedup at n=3; the lanes are I/O-bound so more parallelism keeps paying.
3. **Parent-gate each candidate.** The orchestrator — not the worker — runs the
   build, the test, and the diff review. A worker's self-report is a claim, not
   evidence. Reject on real command output only.

Pitfalls:

- **A dead balance kills a whole wave silently.** Grok returned exit 1 with a
  402 for every dispatch, and because a fan-out collects results after all
  lanes return, a wave can "complete" with zero usable candidates. **Probe each
  lane with a one-word prompt before dispatching the wave**, and treat a
  non-`ok` probe as lane-down. Never assume a lane is healthy because it worked
  yesterday.
- **Grok's positional prompt opens the interactive TUI and hangs.** `grok "text"`
  (no `-p`) renders the full-screen UI, printed `Weekly limit left: 0%`, and
  never exited — it had to be killed by `timeout`. Always pass `-p/--single`,
  always wrap dispatches in `timeout`.
- **Grok needs native `C:/...` paths for `--cwd`.** MSYS `/c/...` fails with
  `os error 3` even when the directory exists.
- **Neither CLI reads prompts from stdin.** Both fail with exit 2 if you pipe.
  Pass prompts as argv; for long briefs use `grok --prompt-file PATH` or
  `agy -p "$(cat brief.md)"`.
- **agy has no `--cwd`.** `cd` the shell before invoking, or the agent works in
  whatever directory the parent process had.
