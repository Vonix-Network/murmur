# Recovery pattern: subagent burned its budget on discovery

## Symptom

A subagent returns with `exit_reason: "max_iterations"` and a summary that reads like a **discovery report** instead of a deliverable. The summary lists files read, patterns confirmed, gotchas identified — but the file list shows zero `write_file` or `patch` calls. Tool trace is dominated by `read_file` + `search_files`.

This is wasted budget. The subagent learned the codebase but ran out of calls before producing anything.

## Why it happens

Two common causes:

1. **Goal was under-specified.** The subagent had to figure out conventions, file layouts, API surfaces from scratch. By the time it understood the territory, the budget was gone.
2. **The codebase is dense.** Even with a clear goal, the subagent needed to read many files to know where to write. Budget got eaten by legitimate-but-expensive reconnaissance.

Either way, the discovery is real and usable. The subagent's *summary* is the gold — don't waste it.

## The recovery dispatch

Re-dispatch IMMEDIATELY (don't wait for the user to ask). The new dispatch's `context` field is the failed subagent's summary, condensed into "confirmed facts."

### Template

```
## Confirmed facts from previous discovery pass (trust these, skip rediscovery)

**Existing files:**
- `<path>` (<line count>, <one-line shape>)
- `<path>` (<line count>, <one-line shape>)
...

**Wire format / API shape (confirmed):**
- <key fact 1>
- <key fact 2>
...

**Conventions to match:**
- <pattern X>
- <pattern Y>
...

**DO NOT re-read these — context already has them:**
- <file 1>
- <file 2>
```

Then in the `goal`: "Re-attempt — skip discovery, write the N deliverables. Priority order: X → Y → Z."

### What this buys you

The new subagent spends ~10% of its budget on minimal sanity reads (maybe a fresh grep to confirm a single fact) and the other 90% on `write_file` / `patch`. Productivity goes from 0% to ~95%.

## Worked example

Phase 3 of an overnight build needed to:
- Update 4 existing Python plugin files
- Create 3 new SKILL.md files
- Update YAML config
- Extend 2 verify scripts
- Create 1 doc

The first dispatch burned 50 API calls reading the codebase. Zero files written.

Recovery dispatch context started with:

```
## Confirmed facts (don't re-verify)

Existing files:
- ~/DEV/VeltSupport/hermes_home/persona.md (85 lines, current refusal is "open a support ticket")
- ~/DEV/VeltSupport/hermes_home/plugins/trust-gate-public/__init__.py (258 lines, substring-based forbidden_*_terms)
- ~/DEV/VeltSupport/hermes_home/plugins/vonix-minecraft/__init__.py (86-line STUB, register() is empty)

Backend wire format (confirmed):
- URL: http://127.0.0.1:3199/mcp/velt/tool/<name> (POST, JSON body)
- Canonical: METHOD + '\n' + PATH + '\n' + sha256_hex(body) + '\n' + str(timestamp_ms)
- PATH includes /mcp/velt prefix
- Headers: X-Velt-Signature (hex), X-Velt-Timestamp (ms int)
- ±60s replay window

Hermes plugin API:
- ctx.register_tool(name, toolset, schema, handler)
- Handler: handler(args: dict, **kwargs) -> str
- kwargs has session_id; no direct discord_user_id (sniff from session_id)
```

The recovery dispatch completed all 10 deliverables in one budget. Files written, syntax verified, smoke test passed.

## Research subagents recover the same way

The pattern is identical for **research** dispatches (not just code-writing ones). A subagent told to "browse 7 sites and write 7 dossiers" can exhaust its iterations on `browser_navigate` + `browser_console` clicks before ever calling `write_file`. Same recovery: paste the exploration findings the summary already contains into a tight follow-up's `context`, and tell the new agent to only verify one missing fact per file before writing.

Worked example from a real session: a uiprompt.art / designprompts.dev research dispatch hit max_iterations after 50 calls — fully explored both sites, captured every category, filter axis, and a verbatim prompt each, but never wrote either file. The summary was 700 words of usable findings. Recovery dispatch pasted those findings verbatim into `context` with the instruction "fetch ONE page per site to grab one verbatim prompt (max 2 browser calls TOTAL), then write both files." It finished both files in 9 tool calls.

## Explicit per-file tool-call caps in `context`

When the original budget burn was caused by over-exploration (not under-specification), the recovery dispatch should impose hard caps inside `context`, phrased as a budget table the agent enforces on itself:

```
BUDGET: max 6 tool calls per file (1-2 browser, 1 write_file, 1 wc -l). Total ~12 calls.
Do NOT explore beyond what's needed.
```

This is more aggressive than the implicit 50-call ceiling and it works because the agent sees the cap before each tool call, not just when the cap is hit. Pair with `toolsets` pruning — drop `web` if browser is enough, drop `terminal` if file+browser is enough — to reduce tool-selection drift.

## When NOT to recover

If the user is awake and watching, ask them first whether the discovery surfaced anything they want to redirect on. The failed subagent might have found something that changes scope.

If the discovery summary itself is incoherent (subagent never actually understood the task), don't recover — re-plan from scratch on the main thread.

## Prevention

Bake discovery into the *first* dispatch when possible. If you've already worked in this codebase this session, your main-thread context already has half the facts the subagent would need. Copy them into the dispatch context up front. Avoid the wasted first attempt entirely.
