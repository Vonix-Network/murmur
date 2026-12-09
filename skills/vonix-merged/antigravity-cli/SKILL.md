---
name: antigravity-cli
description: Operate the Antigravity CLI (agy): plugins, auth, sandbox.
license: MIT
author: Tony Simons (asimons81), Hermes Agent
version: 0.2.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/antigravity-cli sha256:dc0c26849c104c0c; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Antigravity CLI (`agy`)

Operator guide for the Antigravity CLI, invoked as `agy`. Run all `agy`
commands through the Hermes `terminal` tool; inspect its config and logs with
`read_file`. This skill is reference + procedure — it does not wrap a network
API, so there is nothing to authenticate from Hermes itself.

## When to Use

- Installing, updating, or smoke-testing the `agy` binary
- Driving non-interactive `agy --print` / `agy -p` one-shots
- Debugging Antigravity auth, sandbox, permissions, or plugin state
- Reading Antigravity settings, keybindings, conversations, or logs
- **Generating images or other assets** — `agy` wraps an image-generation
  subagent; see the Image generation section. Reach for this before telling a
  user that asset generation is impossible.

## Mental model

Antigravity has two layers — keep them distinct or the guidance will be wrong:

1. **Shell wrapper commands** — `agy help`, `agy install`, `agy plugin`,
   `agy update`, `agy changelog`. Run these through the `terminal` tool.
2. **Interactive in-session slash commands** — `/config`, `/permissions`,
   `/skills`, `/agents`, etc. These only exist inside a running `agy` TUI
   session, not on the shell wrapper.

`agy help` shows the shell wrapper surface, NOT the in-session slash commands.

## Prerequisites

- The `agy` binary on PATH. Verify through the `terminal` tool:
  `command -v agy && agy --version`.
- No env vars or API keys required by this skill — Antigravity manages its own
  auth via the OS keyring / browser sign-in (see Authentication below).

## How to Run

Invoke every `agy` command through the `terminal` tool. Examples:

```
terminal(command="agy --version")
terminal(command="agy help")
terminal(command="agy plugin list")
terminal(command="agy --print 'Summarize the repo in 3 bullets'", workdir="/path/to/project")
```

For an interactive multi-turn TUI session, launch `agy` with `pty=true` (and
tmux for capture/monitoring), the same pattern the `codex` / `claude-code`
skills use. For one-shot smoke tests and scripted prompts, prefer
`agy --print` (non-interactive).

To inspect Antigravity's own files, use `read_file` on the paths under Core
paths below — do not `cat` them through the terminal.

## Delegation patterns

`agy` is a coding-agent backend in the same family as `codex` / `claude-code`,
so the same delegation shapes apply. Use these when handing real work (features,
fixes, reviews, second opinions) to Antigravity rather than just smoke-testing.

### One-shot (preferred for scripted prompts and second opinions)

```
terminal(command="agy -p 'Review this diff for bugs and security issues' --model 'Gemini 3.1 Pro (High)'", workdir="/path/to/repo", timeout=300)
```

`-p` is non-interactive: it runs the prompt and exits. Pick the engine with
`--model` using the **slug from `agy models`**, not the display string:
`--model gemini-3.1-pro-high`, `--model claude-opus-4-6-thinking`. Run
`agy models` immediately before long-lived or scheduled work: model slugs can
be removed or renamed, so do not hardcode a stale Gemini version in a recurring
job. Resolve the requested preference against the live catalog and fail or fall
back visibly when it is unavailable. Quoting the human-readable name from that
second column is not guaranteed to resolve.
Add extra context roots with repeatable `--add-dir`.

### Long / bounded runs (tests, builds, multi-file changes)

Background it and get notified on completion, the same as the `codex` skill:

```
terminal(command="agy -p 'Implement the change described in TASK.md and run the tests' --dangerously-skip-permissions", workdir="/path/to/repo", background=true, notify_on_complete=true)
# then: process(action="poll"/"log"/"wait", session_id=<id>)
```

### Interactive multi-turn (PTY + tmux)

For a conversational session, launch `agy -i` (or bare `agy`) under `pty=true`
with tmux for `capture-pane` / `send-keys`, exactly the pattern documented in
the `codex` / `claude-code` skills. Resume later with `--continue` / `-c` or a
specific `--conversation <id>`.

### Parallel instances (batch sub-issue / worktree fan-out)

Create one git worktree per task and launch an independent `agy -p` in each
(background), then collect results — same worktree fan-out the `codex` skill
uses for batch issue fixing. Bound concurrency to what the machine and your
review capacity can absorb.

### Output + bounding caveat (differs from Claude Code)

- `agy -p` defaults to **plain text**, but `--output-format json|stream-json`
  and `--json-schema <string|path>` DO exist. If you need machine-readable
  output, use them rather than scraping prose. With `stream-json`, stdin takes
  one NDJSON message per line and `--input-format stream-json` is required;
  `--json-schema` then applies to the final result only.
- Prefer **plain text** for a single prompt you will read yourself — the JSON
  envelope adds nothing. Reach for `--output-format json` when a script must
  branch on the result.
- There is **no `--max-turns`**. A print run is bounded by **`--print-timeout`**
  (default `5m`; `0` waits until the turn completes). For this owner’s delegated
  builds/reviews, never set a worker/delegation timeout below **2 hours**; prefer
  `--print-timeout 0` for an open-ended repair loop. Pair with the `terminal`
  `timeout=` only as an observation/polling window, not as a worker deadline.
- Other flags worth knowing: `--effort low|medium|high|xhigh|max` (reasoning
  effort, **only where that model supports the tier** — see the slug/effort rule
  below), `--mode accept-edits|plan`, `--agent <name>`, `--new-project`,
  `--project`, `--disable-slash-commands` (stops slash-command and skill
  expansion in print mode — useful when a prompt legitimately starts with `/`).

### Orchestration boundary

Antigravity is a **worker execution backend or third-opinion reviewer** — an
execution detail owned by the agent/profile running a task, NOT a first-class
orchestration primitive. Do not put `agy` on a kanban board as its own card or
treat it as a coordination layer; route work through the normal task graph and
let the assigned worker choose `agy` (vs. codex/claude-code/direct tools) as its
method. Reach for it explicitly only when the user asks, when a worker is
configured to wrap it, or when you want a Gemini-family cross-check against
another agent's plan or diff.

## Core paths

- Binary / entrypoint: `agy`
- App data dir: `~/.gemini/antigravity-cli/`
- Settings file: `~/.gemini/antigravity-cli/settings.json`
- Keybindings file: `~/.gemini/antigravity-cli/keybindings.json`
- Logs: `~/.gemini/antigravity-cli/log/cli-*.log`
- Conversations: `~/.gemini/antigravity-cli/conversations/`
- Brain artifacts: `~/.gemini/antigravity-cli/brain/`
- History: `~/.gemini/antigravity-cli/history.jsonl`
- Plugin staging: `~/.gemini/antigravity-cli/plugins/<plugin_name>/`

## Quick Reference

### Wrapper commands
- `agy changelog`
- `agy help`
- `agy install`
- `agy plugin` / `agy plugins`
- `agy update`

### Useful flags
- `--add-dir`
- `--agent` / `agy agents`
- `--continue` / `-c`
- `--conversation`
- `--dangerously-skip-permissions`
- `--disable-slash-commands`
- `--effort low|medium|high|xhigh|max`
- `--input-format text|stream-json`
- `--json-schema <string|path>`
- `--mode accept-edits|plan`
- `--model` (slug from `agy models`)
- `--new-project` / `--project`
- `--output-format text|json|stream-json`
- `--print` / `-p`
- `--print-timeout`
- `--prompt`
- `--prompt-interactive` / `-i`
- `--remote-control`
- `--sandbox`
- `--log-file`
- `--version`

### Subcommands
- `agy models` — list engines as `slug<TAB>Display Name`
- `agy agents` / `agy agent` — list available agents
- `agy mcp` — add/remove/list/enable/disable MCP servers
- `agy mic-serve` — serve this host's microphone to a CLI on another host
- `agy remote-control` — manage the remote-control background daemon

### Plugin subcommands (`agy plugin --help`)
- `list`, `import [source]`, `install <target>`, `uninstall <name>`,
  `enable <name>`, `disable <name>`, `validate [path]`, `link <mp> <target>`,
  `help`

### Install flags (`agy install --help`)
- `--dir`, `--skip-aliases`, `--skip-path`

### In-session slash commands
- **Conversation control:** `/resume` (`/switch`), `/rewind` (`/undo`),
  `/rename <name>`, `/clear`, `/fork`, `/reset`, `/new`
- **Settings & tools:** `/config`, `/settings`, `/permissions`, `/model`,
  `/keybindings`, `/statusline`, `/tasks`, `/skills`, `/mcp`, `/open <path>`,
  `/usage`, `/logout`, `/agents`
- **Prompt helpers:** `@` path autocomplete, `esc esc` clears the prompt (when
  not streaming), `!` runs a terminal command directly, `?` opens help

## Settings and permissions

### Common settings keys (`settings.json`)
- `allowNonWorkspaceAccess`
- `colorScheme`
- `permissions.allow`
- `trustedWorkspaces`

### Permission modes
`request-review`, `always-proceed`, `strict`, `proceed-in-sandbox`.

### Sandbox behavior
- `enableTerminalSandbox` is a boolean in `settings.json`; default `false`.
- Launch-time overrides (`--sandbox`, `--dangerously-skip-permissions`) can
  supersede persistent settings for the current session.

## Authentication behavior

- The CLI tries the OS secure keyring first.
- With no saved session, it falls back to browser-based Google sign-in.
- Locally it opens the default browser; over SSH it prints an authorization URL
  and expects the auth code pasted back.
- `/logout` removes saved credentials.

## Plugins

- Plugins stage under `~/.gemini/antigravity-cli/plugins/<plugin_name>/`.
- They can bundle skills, agents, rules, MCP servers, and hooks.
- `agy plugin list` returning no imported plugins is a valid empty state.

## Image generation via `agy`

`agy` can generate images through an internal image-generation subagent — it is
not just a coding backend. Confirmed working pattern:

```
terminal(command="agy -p 'Use your image generation capability to create ONE image and save it to this exact absolute path: /abs/path/out.png\n\nGenerate the image with this positive prompt:\n<prompt>\n\nAvoid all of the following:\n<negatives>\n\nTarget aspect ratio: 2:3. Save to exactly /abs/path/out.png. Do not ask for confirmation.' --model gemini-3.1-pro-high --dangerously-skip-permissions --print-timeout 300s")
```

Rules learned from real use:

- **Always give an absolute output path** in the prompt and tell it not to ask
  for confirmation. Without an explicit path it may describe the image instead
  of writing a file.
- **Always verify the file yourself.** `agy` reports success in prose whether or
  not a file landed. Check existence, size, magic bytes, and dimensions.
- **Do not equate the `--model` slug with the image backend.** `agy` may route an
  image request through a separate image-generation model and name that backend
  in its response. If model identity or quota matters, capture the complete
  stdout/stderr, record the actual backend/error code, and treat the request as
  unproven until the target file passes the artifact gate; the model catalog alone
  does not establish image-generation entitlement.
- **The extension is not reliable.** A prompt asking for `.png` frequently
  produces JPEG data at that path. Detect the real format from magic bytes
  (`\x89PNG` vs `\xff\xd8\xff`) rather than trusting the filename. If mixing
  formats in one asset set matters, re-encode after generation.
- **A file that fails a dimension check is a different image, not a truncated one.**
  Every asset in one generated set should share the same dimensions; a member at
  a different size did not come from the same pipeline. Inspect it before
  shipping: it may be a foreign or third-party image that entered the directory,
  carrying its own watermark or attribution. Scan the set for generator
  watermarks (crop the corners and look for bright text) before publishing, and
  treat any hit as a defect to re-render, not a variant to keep.
- **The validator's threshold must equal the pipeline's contract, not a loose
  floor.** A probe that only rejects obviously-broken output (e.g. "smaller than
  128px") will accept off-contract renders as valid and pass them into the asset
  set — the assets look checked because a check ran, but nothing enforced the
  expected size. If the pipeline renders at a fixed size, assert that exact size
  and report `wrong size WxH (want WxH)` so the item re-renders. Prove the gate
  by running it against the known-bad files: they must return invalid, and a good
  file must still return valid.
- **A heuristic detector over-reports; confirm every hit before quoting a
  count.** A crude scan (e.g. bright pixels in the corner as a watermark proxy)
  is useful for finding candidates, not for stating facts — it flags bright
  brushwork as readily as a watermark. Inspect each flagged file individually and
  report the CONFIRMED number, correcting the raw detector count explicitly. A
  scan that surfaces four candidates and one real defect is a one-defect finding;
  reporting "four watermarked files" is a false claim the owner will check.
- **`--print-timeout 300s` is a reasonable floor** for one image; generation
  typically takes 60–120 s. Pair with the `terminal` `timeout=` so the outer
  call does not cut the run short.
- **Image generation has its own quota**, separate from text/model quota. A
  batch can start fine and then fail every subsequent request with
  `429 RESOURCE_EXHAUSTED`; the message usually states the reset window
  (commonly hours). Design batch jobs to be resumable: skip assets that already
  exist and validate, and persist a per-item status report after each result.
- **Do not run a batch of 100+ sequentially.** `agy` calls are independent and
  safe to fan out; 4 parallel workers is a sane default and scales the wall
  clock down proportionally.

See `references/image-generation.md` for the resumable batch driver pattern.

## Windows host: binary location and headless invocation

On the Windows dev box the binary is **not on PATH**; call it by absolute path:

```bash
AGY='C:/Users/Pargon/AppData/Local/agy/bin/agy.exe'
"$AGY" --version                       # 1.4.x
"$AGY" models                          # slug<TAB>display, e.g. gemini-3.8-flash-high
```

Headless one-shot, with the target tree as the working directory (AGY reads it
and returns real file references):

```bash
cd /c/Users/Pargon/dev/<project>
"$AGY" --model gemini-3.8-flash-high \
       --dangerously-skip-permissions --output-format text \
       --print="$(cat BRIEF.md)"
```

- **Never pass `--effort` together with an effort-encoded slug.** `agy` rejects
  the pair instead of resolving it:
  `error: invalid model selection (--model "gemini-3.8-flash-high" --effort "xhigh")`.
  The tier is already in the slug, so `gemini-3.8-flash-high` alone means High.
  Pass `--effort` only for a model whose slug carries no tier.
- **Not every model offers every effort tier, and the requested tier may not
  exist at all.** `gemini-3.8-flash` reports `available: low, medium, high` and
  refuses both `xhigh` and `max`. When the owner names a tier, confirm it is in
  the live catalog before dispatching and say plainly what the ceiling actually
  is rather than silently running a different tier.

- **Attach the prompt to the flag** (`--print="…"`). A bare `--print` consumes
the next argument as the prompt, so `--print --model X` fails with
"`--print` took `--model` as its prompt, so the intended prompt was left as an
argument and ignored".
- `--dangerously-skip-permissions` is the headless equivalent of Grok's
`bypassPermissions`; without it a print run stalls on tool approval.
- Bound it with `--print-timeout 20m` **and** the `terminal` `timeout=`; a model
that has to write and render files needs the longer one.

### Roster reality check: Neon and Carbon are gated, not missing

`agy models` lists only what the CURRENT auth can use. As of agy 1.5.18 on an
OAuth `antigravity-oauth-token` sign-in, the roster is Hydrogen (all tiers),
Gemini 3.8 Flash (all tiers), Claude Sonnet 4.6, Claude Opus 4.6, GPT-OSS 120B.
**Neon and Carbon are absent**, because `agy changelog` states they are added
only when you connect with `AGY_ADC_AUTH` (Application Default Credentials), a
`GEMINI_API_KEY`, or an enterprise model gateway. With a plain OAuth token their
slugs are rejected outright:

```
error: invalid model selection: model gemini-4-neon-high is not recognized
```

So when the owner asks for Neon: check `agy models` AND the changelog, then
sentinel-dispatch the slug (`--print="Reply with exactly: OK"`). Report which
roadblock it is — auth class vs. removed model — and fall back visibly to the
named default rather than silently substituting. Carbon is the same story, and
`Orchestrator` (which plans with Carbon and executes with Hydrogen) appears only
for enterprise/ADC accounts.

## Model/build-lane preference (Vonix owner, standing)

The split has moved; treat it as routing rather than a fixed roster, and record
which model actually produced each artifact.

- **Implementer: the Hermes/DeepSeek lane** — the orchestrator plus parallel
  `delegate_task` subagents. Subagents get their own tree, their own brief, and
  must commit; the parent verifies hashes and log lines.
- **Default delegation lane: `agy` on Gemini 3.8 Flash** (`--model
  gemini-3.8-flash-high`) — **use this whenever work is being handed to `agy`
  via delegation**, which is the owner's standing instruction. Subscription, no
  per-call cost, sees images. Confirm the slug against `agy models` immediately
  before dispatch; the display name in the second column is not a valid `--model`
  value.
- **`agy` Hydrogen** (`--model gemini-4-hydrogen-xhigh`) — a heavier tier for
  substantial builds (a full dashboard, a page overhaul) when a specific model is
  asked for by name. It is NOT the default delegation lane; do not reach for it
  because the task is large. Gemini 3.8 Flash handles those tasks and is what the
  owner expects to see in a delegation dispatch.
- **Ask before switching the model on a running lane.** If a lane is already
  dispatched on one model and you think another would serve better, say so and
  wait — re-dispatching cancels work in progress. Verify the tree is clean
  (`git status --short`) before re-launching so a half-written candidate is not
  lost.
- **Secondary reviewer: GPT 5.6 Luna via Codex CLI** (`routera_codex`), used when
  the owner asks for it or as a cross-check. It bills per call.
- **Grok 4.7 was the builder for a long stretch** and its artifacts remain valid,
  but a lane that dies on `402 Payment Required` must hand off immediately: commit
  the WIP tree first, then re-dispatch, never leave uncommitted work behind.
- Whatever the roster, the reviewer must not be the model that wrote the
  artifact, and image-generating assets still go through the artifact gate below.

### Background-dispatch, then work in parallel — never idle on a worker

When important work goes to `agy`, dispatch it in the background and **continue
your own list immediately**. Waiting for a worker to finish before doing anything
else burns the whole wall clock for no gain, and it reads as stalling when the
owner is watching.

- **Split by kind, not by convenience.** Route the bulk, mechanical, or
  long-running item to the worker; keep the items that need your judgement, your
  credentials, or a gate you must own. Do not hand off something you cannot later
  verify.
- **Write the brief to a file and dispatch it**, then report the exact split: what
  went to the worker, with what bar and what it must verify before reporting; what
  you are running yourself, and the evidence each of those produces. Owner
  confidence comes from that split being stated, not inferred.
- **A worker's self-report is not acceptance.** Verify its output against the same
  gates the hand-written work passes — counts, artifact diffs, content rules —
  before accepting any of it. Require the brief to state its own verification
  commands so the check is re-runnable.
- **Do not put the below-bar backlog behind a worker while it sits published.** If
  you discover work that violates a standing quality bar, restore the bar first
  with a cheap reversible action (demote to draft), and let the worker do the deep
  repair. Queued curation does not justify a live violation.

### Brief the build AND the review, then review it yourself

When `agy` is the implementer, the parent still owns acceptance. What makes that
work:

- **The brief lives in a file, not in the command line.** Write it to a path,
  dispatch with `-p "$(cat <file>)"`, and name that path in the progress report.
  A brief that exists only as a shell argument cannot be re-read when the
  candidate looks wrong or handed to a second reviewer.
- **Tell the worker not to commit and not to deploy.** A linked worktree cannot
  commit under a workspace-write sandbox anyway (its index sits outside the
  workspace root), and the parent needs to author the commit after review.
  `git status --short` in the parent is how you confirm edits landed.
- **Give it the exact boot/probe env vars and the exact test commands**, including
  any `CARGO_TARGET_DIR` override. A worker that invents its own probe setup
  reports failures you then have to re-diagnose.
- **Search the repo for an existing contract before you describe the deliverable.**
  When the task is "port feature X" or "build the tool set for Y", the shape of
  the thing very often already exists as data: a spec table, a snapshot, a
  generated catalog. Grep the tree for it and point the brief at the file. A brief
  that enumerates the deliverable from your own understanding will disagree with
  the codebase — and a worker will faithfully build your wrong list. If you cannot
  find one, say in the brief that no existing contract was located, so the worker
  knows the shape is being defined rather than ported.
- **Require it to render what it built** — fetch the page, screenshot it, count
  rows from the real endpoint. "It compiles" is not a dashboard.
- **Then verify its claims independently.** A worker summary is a set of claims,
  not evidence. Check the counts it quotes against a base run, and read the test
  it says it wrote before believing either a "tests are green" or an "isolation
  is tested" line.

## Pitfalls

- **Dispatch `agy` from the host that owns the files, or say explicitly that it
  does not.** `agy` reads the filesystem it runs on. Launching it on a remote
  box because the *content* lives there fails with
  `nohup: failed to run command 'agy': No such file or directory` when the binary
  is only installed locally — and on a box where it is installed, its workspace
  is that box's tree, not the one you meant. Decide the shape first: either run
  it locally with the brief telling it to reach the remote tree over `ssh` (and
  give a worked example of the quoting), or install it where the work is. State
  which in the dispatch note, because a failed dispatch is silent otherwise.
- **`--mode auto` is not available on every account.** The run prints
  `warning: --mode auto is not available for this account; continuing in the
  default mode` and proceeds — so a brief that assumed auto-approved edits may
  stall on the first tool prompt. Pair `--dangerously-skip-permissions` with
  whichever mode IS offered, and read the first ten lines of the log before
  assuming the run started the way you described it.
- **Progress is files changing, not a living PID and not an empty log.** After a
  dispatch, check the deliverables' mtimes against the dispatch time — a process
  that has written nothing in its first few minutes may simply still be reading,
  but a long idle window with no file changes is a stall. The first tool call of
  a well-briefed worker is often a read-only survey (schema queries, cataloguing
  the input), which produces log lines but zero output files; that is healthy.
  Judge it by whether the log line names a concrete next action.
- **Smoke-test the lane with a sentinel before a long dispatch.**
  `"$AGY" --model <slug> --output-format json --print="Reply with exactly: OK"`
  proves auth, entitlement and model identity in seconds via the returned
  `status`/`num_turns`, and catches a bad flag combination before a 30-minute
  background run dies on argument parsing with an empty tree.
- **A rate-limit or invalid-selection error arrives as `status: ERROR` inside a
  JSON envelope with exit code 0** when `--output-format json` is used; a shell
  `exit=1` from a redirected run is usually argument validation, not task
  failure. Read the envelope or the log tail before re-dispatching, and confirm
  the candidate tree is untouched (hashes) before assuming work happened.
- **A running Antigravity window can swallow touch/pointer input in its screen
  region** without showing anything: Windows still draws the touch ring, the app
  underneath never receives `pointerdown`, so a whole screen area looks
  "unresponsive" while the digitizer is fine. Diagnose with an HTML page that
  logs `pointerdown` coordinates (map coverage by 10% grid); if a rectangular
  dead region exists and closes when Antigravity is quit, it was the overlay.
  Check `Get-Process | ? ProcessName -match antigravity` before blaming drivers,
  scaling, or hardware.

- Plugin test suites may still spawn the real `agy` binary despite mocks; run them only when quota/network side effects are acceptable, or patch command resolution and subprocess boundaries explicitly.
- `agy help` shows wrapper commands, not interactive slash commands.
- `agy --version` is the safe non-interactive version check; `agy version` is
  interactive and can fail without a real TTY.
- First place to look for failures: `~/.gemini/antigravity-cli/log/cli-*.log`
  (read with `read_file`).
- Don't confuse persistent JSON settings with launch-time overrides.
- `~/.gemini/antigravity-cli/bin/agentapi` is a thin wrapper to `agy agentapi`.
- On WSL, token storage is file-based, so auth issues are usually local-file /
  session-state problems, not browser-only problems.
- Workspace identity can depend on launch directory and the `.antigravitycli`
  project marker.
- `agy -p` defaults to plain text; `--output-format json|stream-json` and
  `--json-schema` are available when a script needs to parse the result.
- Bound print runs with `--print-timeout` (default `5m`), not `--max-turns`
  (which does not exist on `agy`).
- **Judge a dispatch by its artifacts and its conversation record, never by
  elapsed time or a live PID.** A background `agy` run that has stopped writing
  files still shows a process, and calling that "still working" is how a stalled
  worker gets reported as progressing. When asked (or before gating), settle it
  with facts in this order:
  1. **Run window vs `--print-timeout`.** The per-run log is
     `log/cli-<YYYYMMDD>_<HHMMSS>.log` (a new one per invocation — do not read
     the shared daemon log and mistake its heartbeats for activity). Compare its
     first timestamp to the last line. A window of *exactly* N minutes ending in
     `pubsub: Publish after Close` / `file_watcher` shutdown noise is the timeout
     firing, not a finish.
  2. **File mtimes vs that window.** `stat -c %y` on the deliverables. A 30-minute
     idle gap before shutdown means it was stuck, not thinking.
  3. **The conversation DB.** `~/.gemini/antigravity-cli/conversations/<id>.db`,
     table `steps`: `count(*)` proves work happened, and the **last** step's text
     tells you whether it ended on a summary or an interim progress line
     ("Running headless Chrome verification…" = cut off). Zero rows in
     `error_details` means it did not error — it ran out of clock.
  4. **The task log it was blocked on.** `brain/<conv>/.system_generated/tasks/task-<n>.log`
     at **0 bytes** means the command was launched and never produced output —
     the hang point.
  Corpus grep for `print timeout` may find nothing even when the timeout fired;
  the timing and shutdown markers are the reliable signal.
- **A worker that writes its own verification harness can hang itself on one.**
  Two successive `edit_file` calls on `verify_dashboard.mjs` followed by
  `run_command` on the half-finished script is a self-inflicted stall: the script
  blocks and the whole dispatch burns its budget waiting. Either forbid the worker
  from authoring a harness (tell it to hand the tree back and let the parent
  render/gate it), or cap the harness run with an explicit timeout in the brief.
- **Cap the timeout against the task, and expect the cap to be reached.** A
  visual/design pass that renders pages needs more than a text-edit run; if the
  window ends mid-verification you get a partial tree and no report. Size
  `--print-timeout` for reading + editing + rendering, and treat any timeout as
  "candidate present, unverified" — never as deliverables.
- **A print-timeout returns exit code 0 with partial output.** The only signal in
  the log is `[agy] print timeout after Nm with turn in progress; returning
  partial output` plus `terminating N background task(s) on exit`, and stdout may
  be a few dozen bytes. Exit 0 therefore proves nothing: for any run that must
  produce artifacts, check each required file on disk (and the tree hashes)
  before reporting completion, and size `--print-timeout` generously for work
  that has to read many images or render pages. This marker does not always land
  in the log — confirm the window arithmetic above as well.
- `--model` takes the **slug** column of `agy models` (`gemini-3.1-pro-high`),
  not the display name column.

## Verification

Confirm the install is real and usable, all through the `terminal` tool (read
files with `read_file`):

1. `terminal(command="command -v agy")`
2. `terminal(command="agy --version")`
3. `terminal(command="agy help")`
4. `terminal(command="agy plugin list")`
5. `read_file` on `~/.gemini/antigravity-cli/settings.json`
6. `read_file` on the latest `~/.gemini/antigravity-cli/log/cli-*.log`
7. If needed, `read_file` on `~/.gemini/antigravity-cli/keybindings.json`

## Support files

- `references/cli-docs.md` — condensed notes from the getting-started, usage,
  and features docs.
