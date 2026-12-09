---
name: hermes-cli-operational-accuracy
description: Use for Hermes CLI worker dispatch and recovery.
license: MIT
author: Hermes Agent
version: 1.1.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/hermes-cli-operational-accuracy sha256:c2947fdf2b0b71cb; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Hermes CLI operational accuracy

Use before any long Hermes/Grok/SOL CLI invocation or continuation. The installed CLI is authoritative; never infer flags from memory or from another launcher.

## Preflight

1. Run the narrow command help first and read the actual accepted flags:
   ```bash
   hermes chat --help
   ```
2. For the current Hermes CLI, the flag is `--reasoning <level>` with levels `none|minimal|low|medium|high|xhigh|max|ultra`; do not use `--reasoning-effort` on `hermes chat`. (The separate `grok` binary does accept `--reasoning-effort high` — flag names are per-launcher, which is why the help read comes first.)
   - **`hermes -z` and `hermes chat -z` are both wrong.** `-z`/`--prompt` is a top-level one-shot option; under the `chat` subcommand it is rejected as `unrecognized arguments: -z` and the run does nothing. For a scripted worker use `hermes chat --query-file <abs> --oneshot`, and never copy a `-z` invocation into a `chat` command.
   - **Write the brief in one turn, launch in the next.** Creating the brief file and starting the worker in the same tool call races the write: the worker starts before the file is flushed and exits immediately with `cannot read --query-file …: No such file or directory` even though the path is absolute and correct. Guard the launch with `test -f "$BRIEF" && …` so a missing file fails loudly, and re-check the brief's size in the log's first lines (`Query: # …`) to prove the worker actually read it.
3. Confirm the exact model/provider route, workspace, toolsets, and output paths before starting a long run.
   - Treat `hermes chat --help` as the combined CLI surface, not proof that the deployed gateway accepts every listed option. Prove both creation and same-session resume with no-write exact-marker turns before enabling automatic recovery.
   - When gateway mode rejects `--no-restore-cwd`, omit it and use the frozen workspace through supported `--in <dir>` plus `--resume <session-id>`. Do not switch execution modes or create a replacement session merely to evade the refusal. Retain the rejected attempt as a launcher failure, not a source no-progress result.
   - **A resume cannot change provider, model, base URL, or reasoning.** Repeating the same creation flags is fine; a different value is refused before inference with `Resume retains gateway session policy; creation overrides are unsupported on resume`. Moving a lane to another provider therefore means a **new session seeded from the preserved tree and a written handoff** — never a resume with new flags, and never a claim that the live worker was migrated. Its accumulated context is lost; say so.
   - **Exit 130 with `turn_exit_reason: interrupted_by_user` is an interruption, not a failure.** The source edits survive and the tree is resumable. Pin the partial tree before resuming; do not re-dispatch from baseline and do not report the interrupted round as a completed one.
   - Live-control methods are a separate capability: a working session resume does not prove mid-turn steering works. Preserve refusal evidence, cancel and read back only your own queued control admissions, and never claim an unsupported steer was delivered.
4. Keep the prompt in a durable file and request a structured report at a durable path. Make every preflight, pin, contract, input and output path inside the brief absolute too: `--in` sets the worker's workspace, and the brief's own directory does not become the base for relative references. Before long dispatch, use the actual worker tool path to read a small pinned input and return its hash; compare it locally. If only an input path was wrong, correct the absolute path and resume the same session with its original creation policy instead of restarting route discovery. This proves read/tool/continuation capability only, not implementation or candidate acceptance.
5. For a continuation, inspect live processes, the recorded launch argv, and prior session lineage first; resume the existing session rather than launching a duplicate. Preserve the session's original creation policy, including `--max-turns`: changing a pinned creation override can reject resume before inference. If the CLI reports that policy mismatch, retain the failed transcript, retry with the original value or omit the override as instructed by live help/error, and use new evidence paths. A deliberate policy change belongs in a separately pinned new session, not a silent continuation.
6. **Make the route probe a plain-text sentinel, and parse it defensively.** Ask for one exact token and nothing else; a model asked to return JSON often wraps it in a ```json fence or appends commentary, and an automated launcher that calls `json.loads()` on the raw result crashes after the probe already succeeded — which reads as "route blocked" when the route is fine. Assert on a normalized token (strip one exact fence, then compare) or avoid JSON entirely. Never let the launcher's parser decide whether a working route is usable.

## Provider attribution: prove it, never assert it from your own launch line

"Which provider is this work running on?" is answered from **live process argv plus the session
record**, not from the command you believe you issued. Owners watch billing dashboards and will
challenge the claim.

- **A user-defined provider records `billing_provider = custom`.** That is the label for any entry
  in `providers:` in `config.yaml`, not a fallback or a misconfiguration. The discriminator is
  `billing_base_url`, which holds the real upstream (for example `https://api.deploy.com/api/v1`
  versus `https://api.g0i.ai/v1`). Read the base URL; do not read the provider label.
- **Workers do not hold outbound sockets; the gateway does.** A worker CLI process holds only a
  loopback socket to the gateway. The gateway process (one PID, e.g. `hermes ... gateway run`) owns
  every outbound `:443` connection on behalf of all sessions. So "this PID is talking to provider X"
  is never derivable from a worker PID — resolve the peer IP back to the hostname and attribute the
  call to a *session*, not to a process.
- **Your own orchestrator session is a separate billed lane.** In a long delegation the parent
  conversation keeps calling its own provider for every status check, tool call, and reply. Traffic
  observed while the worker is idle is usually the parent, not a stray worker. Check the parent
  session's own `billing_base_url` and `api_call_count` before hunting for a phantom process.
- **`session.interrupt` stops the running turn; it does not drain the queue.** A session can hold
  many queued admissions behind the one in flight. Interrupting cancels only the running turn, then
  the FIFO advances and the remaining admissions execute — on whatever provider that *session*
  launched with. This is the usual explanation for provider traffic long after the worker looks
  stopped, and it bills the old route even after you have moved new work elsewhere.

  Detect it from the resume snapshot, not from process state — a session with queued work shows no
  worker process at all:

  ```python
  snap = await client.rpc('session.resume', session_id=SID)
  # pending = [{'admission_id':…, 'status': 'started'|'queued'|'unknown'}, …]
  ```

  Drain it deliberately: `prompt.cancel` each `queued` row, then `session.interrupt` the running
  generation. Re-resume and require `pending == []` and `running is False` before reporting the
  lane stopped — cancelling the visible turn alone leaves the queue intact.

  Sanity check: a worker idling at 0 CPU with an unchanged log mtime can still be accruing API
  calls. Compare `api_call_count` across two samples several seconds apart before concluding either
  "stalled" or "stopped"; a rising count with no process means queued admissions, and a flat count
  with no process means genuinely idle.
- **A provider switch does not move the running worker.** See the resume-policy rule below; the
  successor is a new session on the new route while the old session's calls stay on the old
  provider. When reporting, name which lane produced which evidence, because gate results from the
  old provider are still valid but are not attributable to the new one.
- **Zero charges on the new provider while calls are recorded locally is a finding, not a rounding
  error.** Report the local call count and the base URL and say the billing side is unconfirmed;
  do not declare the switch successful because argv says so.

## Safe dispatch shape

### Top-level one-shot (`-z`) is the simplest worker shape on Linux

For a bounded implementation turn, the top-level one-shot avoids the whole `chat`-subcommand
flag surface:

```bash
hermes -p <profile> \
  --provider <provider> -m <exact-model-id> --reasoning max \
  --ignore-rules -t terminal \
  --in /abs/candidate/root \
  --usage-file /abs/evidence/usage.json \
  -z "$(cat /abs/brief.md)"
```

`--provider`/`-m`/`--reasoning`/`--ignore-rules`/`-t` are all accepted here and are **creation**
options: they apply to a new session only. `--usage-file` is written on completion (including on
failure), so its absence means the run has not finished — not that accounting failed.

### `chat` subcommand shape

```bash
hermes chat \
  --provider routera_openai \
  --model xai/grok-4.6 \
  --reasoning xhigh \
  --in /absolute/candidate/root \
  --toolsets terminal,file \
  --max-turns 40 \
  --quiet \
  --query "$(cat /absolute/brief.txt)" \
  > /absolute/evidence/worker.log 2>&1
```

Use exact supported options from local help if they differ. Never expose credentials.

### Resolve the provider slug and model id from live state, not from config prose

- **One-shot provider slugs come from the credential-pool labels, not from `custom_providers[].name`.** `hermes auth list` prints the pool labels (`custom:deploy-openai`, `custom:g0i-gemini`, …) and the CLI accepts the label's short form (`--provider deploy-openai`); the config entry's display name (`Deploy.com`) fails as unknown, and a bare `custom` resolves without credentials when the credential lives in the pool. Prove the exact pair with a one-turn exact marker (`-z "Reply with exactly: WORKER_OK"`) before any long dispatch.
- **Model ids are spelled per gateway.** The same model is `zai-org/glm-5.3-flash` on one gateway and `glm-5.3-flash` on another; take the exact id from the target gateway's `/api/v1/models` (or the profile's provider-models cache) and never from memory or another gateway's listing.
- **A pool credential's plan can cover only part of its catalog.** Selecting an excluded model returns an HTTP 403 plan message that looks like a bad model id but is billing; route by plan coverage and tell the owner which lanes a plan strands rather than retrying the same pair.
- **A gateway's `/models` list is not evidence that a model lacks native imaging.** The catalog often advertises only chat models while the routed model still carries its own image-generation toolset in a live worker turn (owner-named lanes like a "GLM via Deploy with imaging" case exactly); concluding "no image model" from the catalog and stripping the imaging phase from the brief silently cuts a requested capability. Probe with a one-turn worker asked to call its image tool and save a file, and read the file back — not from the model list.

## Programmatic dispatch: an app driving Hermes as a worker fleet

When a program (not a person) spawns Hermes workers — an orchestrator UI, a daemon, an agent fleet — use this exact shape and treat each worker as a bounded candidate producer:

```bash
hermes -p <profile> chat \
  --query-file "C:/abs/path/brief.txt" \
  --oneshot -Q --format stream-json \
  --continue worker-<name> --create-if-missing \
  --in "C:/abs/workspace" --source <tag> \
  --max-turns <pinned-iteration-budget> \
  -m <model> --reasoning max
```

- **`-p <profile>` is a top-level flag, before the subcommand.** Pin it explicitly instead of relying on inherited state; `hermes profile list` shows the model and gateway state per profile.
- **`--query-file` must be absolute.** A relative path is resolved *after* `--in` changes directory and fails with `cannot read --query-file …: No such file or directory`, which looks like a missing file rather than an ordering problem. Prefer `--query-file` over `--query` for anything the model or a user wrote — nothing is shell-interpreted. When a detached launcher passes a restricted `PATH`, resolve the CLI executable to an absolute path with `command -v hermes` before dispatch; a launcher that cannot exec has created no worker. Check for zero tool/API events before retrying with fresh evidence paths.
- **Scrub the parent's session env before spawning.** A child launched with `process.env` inherits `HERMES_SESSION_*`, `HERMES_PARENT_*`, `HERMES_SPAWN`, `HERMES_GATEWAY_SESSION`, `HERMES_SUPERVISED_CHILD`, `HERMES_UI_SESSION_ID`, `HERMES_TURN_LEASE_TIMEOUT`, `HERMES_MAX_ITERATIONS` and can believe it is the parent turn. Pass a filtered env plus `HERMES_PROFILE=<profile>`, `HERMES_QUIET=1`, `HERMES_NONINTERACTIVE=1`.
- **`--format stream-json` emits** an init event, interleaved text/tool events, then one authoritative result event. Parse each JSONL event by `type`: count paired `tool_use`/`tool_result` events before reporting execution, join text fragments only for progress, and use the final `result` for the answer. The init event's `session_id` may be empty; read the actual session ID from the CLI's completion metadata/stderr and reconcile it with the selected profile. A direct provider probe proves only that API route; separately verify Hermes CLI tool execution and profile/session identity before claiming a worker fleet is running. Label a requested reasoning level as requested unless the response attests enforcement. An init event, PID, or text fragment does not establish a tool-executing worker or a finished candidate.
- **Session continuity is the `--continue <name> --create-if-missing` pair** on a stable per-worker name. A missing session without `--create-if-missing` prints `No session found matching …` and exits without doing work; `--continue` cannot be combined with a flag placement that puts it before the subcommand.
- **Log the exact argv** the worker was launched with to a durable file (`{kind:'exec', argv}`) next to its stream output. It is the only cheap way to prove later which profile/model/reasoning a report came from.
- A worker is a candidate producer: its report is data until parent-owned gates re-read the workspace. Pin the iteration budget and reserve a final checkpoint/report. Use `--run-budget` only when the owner or named task contract requires a wall-clock bound; do not impose an artificial timeout on long coding or review agents. Prove the continuation path before relying on an iteration ceiling.
- **Separate worker isolation from profile cloning.** For transient concurrent lanes, use the approved existing profile with distinct sessions, worktrees, scratch homes and build outputs. Do not clone credential-bearing configuration, private identity or memory merely to obtain parallelism. Create a durable profile only when separately required and authorized.
- **Prove isolation in the tool process.** A CLI launch environment does not prove that gateway-managed terminal tools inherited it. Before builds, initialize the worker's own persistent shell with isolated application homes, caches/targets and display settings; verify non-secret paths there. Do not dump environment values or let tests discover the owner's real profile.
- **Prove profile pinning**: `hermes -p <name> sessions list` shows the worker sessions (titled with your worker names) under that profile — that read-back is the evidence that `-p` took and the `--continue` targets exist.

## Headless worker versus interactive UI

Use `hermes -p <profile> chat --oneshot -Q --format stream-json --query-file <absolute-path>` for a scripted worker, and launch long work detached with a captured transcript. Verify a complete `result` event and actual tool execution; a startup banner alone is not progress. Do not launch an interactive TUI from a headless script or infer that all `hermes chat` invocations require a console from an interactive-mode failure. For a tool-registration probe that needs no model turn, use the registry-dispatch alternative below.

To prove a plugin tool or toolset is registered and callable in a profile **without** a console, drive the host's
own dispatch path instead of a chat turn:

```python
import sys; sys.path.insert(0, r"C:/.../hermes-agent")      # the agent root, not a profile venv
from tools.registry import registry
# register the plugin's tools the way the host would — PluginManager if importable, else its register(ctx)
# through a recording context that calls registry.register(...)
out = registry.dispatch("my_tool", {}, task_id="t", session_id="s", parent_agent=None)   # -> JSON string
```

`registry.dispatch` is the code a model turn actually calls, so it is strictly stronger than importing the module:
it exercises result normalisation (`_normalize_handler_result`) and the signature-narrowed kwarg filter
(`_kwargs_accepted_by`). Assert the result is a `str`, `json.loads` it, require an `ok` key — a handler returning a
dict comes back as `error_type: tool_result_contract`. When the host's `PluginManager` exposes no load method,
register through your own recording context against the same `tools.registry`; that is still the host's registry
and the host's normaliser.

This proves registration and invocation. It does **not** prove the model *chose* the tool inside a live turn —
for that, hand the owner the one-line interactive command to run, or accept the turn-level check as untested.

## When the launcher binary is blocked by OS policy (Windows Smart App Control)

`hermes.exe` in `<agent root>/.hermes/bin/` (and `hermes/bin/`) is an **unsigned wrapper that Hermes
regenerates**, not a signed release binary. On a machine with Smart App Control enabled, `CreateProcess` on it
fails with `WinError 4551 An Application Control policy has blocked this file` — from bash, a bare
`Permission denied`. Every path that shells out to the wrapper (`hermes <sub>`, a dashboard launcher, a cron
entry, a fleet worker spawn) fails identically, and a parent process wrapping it reports the error as though the
*child* were at fault.

Confirm the policy and the signature before suspecting flags:

```powershell
(Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard).CodeIntegrityPolicyEnforcementStatus  # 2 = enforced
(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy').VerifiedAndReputablePolicyState  # 1 = SAC on
Get-AuthenticodeSignature <agent root>\.hermes\bin\hermes.exe | Select-Object Status                       # NotSigned
```

**Run the same CLI through the interpreter** — identical code, no blocked binary:

```bash
cd <agent root> && python -m hermes_cli.main --version                     # Python: 3.14.x / Up to date
cd <agent root> && python -m hermes_cli.main -p <profile> plugins list --plain
```

Use that form in everything you script: launchers, gates, verification probes. Leave the `hermes` wrapper to the
owner's own interactive use, where he can approve the prompt himself. Turning SAC off is a security decision —
surface it, never flip it silently.

**Never hardcode the pinned interpreter path.** The tools directory carries an opaque build segment
(`tools/python-3.14.9+<hash>-win32-x64`) whose middle can be masked in tool output or change on a repin, so a
literal path silently stops matching and reads as "interpreter missing". Resolve by glob, newest wins:

```python
found = glob.glob(os.path.join(localappdata, "hermes", "tools", "python-*", "python.exe"))
```

## Direct `grok` CLI dispatch (candidate worker)

1. Pin the model from the live catalogue every dispatch: `grok --version && grok models`. Record the exact id (the default tracks the shipped generation).
2. **Marker probe before the long run**, on a scratch cwd, and gate on the parsed envelope rather than the exit code:
   ```bash
   grok -p 'Return exactly ROUTE_OK_SENTINEL and nothing else.' -m <id> --cwd "C:/Users/<u>/DEV/scratch" --output-format json \
     | python -c "import json,sys; d=json.load(sys.stdin); print(d['stopReason'], repr(d['text']))"
   ```
   Require `stopReason == end_turn` **and** byte-exact sentinel text. A zero exit with a cancelled/empty envelope is not a pass.
3. Long worker, detached, one brief file, one log file:
   ```bash
   grok --prompt-file "C:/.../brief.md" -m <id> --cwd "C:/.../candidate" \
     --reasoning-effort high --always-approve --no-subagents --max-turns 160 > "C:/.../worker.log" 2>&1
   ```
   Run it as a background process with completion notification, not in the foreground.
4. Reconcile on the filesystem: `git status --porcelain`, the changed-path list against the worker's claimed list, then your own `tsc`/build gates. A green worker log is not acceptance.

**Pitfalls specific to the `grok` binary**

- **`--cwd` must be a native path** (`C:/Users/...`). An MSYS `/c/Users/...` value fails immediately with `Failed to resolve --cwd ... os error 3`, which looks like a missing directory rather than a path-format problem.
- Record the ids the worker had to infer (routes, permission keys) and grep-diff them against baseline; a UI worker can silently rename an API path or drop a `can()` gate while still compiling.

## `hermes mcp add` is interactive — drive it non-interactively

`hermes mcp add <name> --command node --env K=V --args <entrypoint>` discovers tools, then blocks on `Enable all 3 tools? [Y/n/select]:`. Piped stdin answers it:

```bash
printf 'y\n' | hermes mcp add venary --command node \
  --env 'VENARY_ADMIN_URL=https://api.example/api/admin' 'VENARY_ADMIN_KEY=${VENARY_ADMIN_KEY}' \
  --args C:/path/to/mcp/src/index.js
```

- Without the piped `y` the run prints `Cancelled.` and writes nothing to config — the discovery output makes it look successful.
- **Pass secrets as a `${VAR}` placeholder in single quotes** so the shell does not expand it into argv, and keep the real value in the profile `.env`. Verify presence and length only.
- `hermes mcp test <name>` proves transport + tool discovery now; the new tools only appear in a session after `/reload-mcp` or a fresh session, so do not claim they are live in the current one.
- The agent cannot hand-edit `config.yaml` (writes are refused as security-sensitive) — go through `hermes mcp add` / `hermes config set`.

## Completion wake-up for detached jobs (terminal tool)

A long gate/build that must wake the parent on exit needs a *tracked* background process; a bare `systemd-run` unit is invisible to the notifier.

- Start the unit detached (`systemd-run --user --collect --unit=<name> ...` with log files; add `--wait` only when the call itself is the tracked process), then start a second `terminal` call with `background=true` that blocks on the unit and ends by echoing a unique sentinel: `while systemctl --user is-active --quiet <unit>; do sleep 20; done; echo <SENTINEL>; tail -c 1500 <controller.log>`.
- Set `notify` to `true` for exit notification. If the tool rejects the boolean (`notify must be true/false (notify on exit) or a list of strings`), pass `notify: ["<SENTINEL>"]` — a pattern list is accepted and fires on the echoed line. Read the call result: a returned `error` means no watcher exists and nothing will wake you.
- Read back `session_id`/`watch_patterns` in the result before reporting that a job "will notify"; an `error` key or missing watch is a silent job. Do not poll in a sleep loop as a substitute.

## Evidence and recovery

- **A silently hung worker is not a running worker.** A CLI child blocked on a socket that
  will never answer sits in `epoll_wait` with 0.0–0.2% CPU, an unchanging log mtime and zero
  writes, indefinitely. Before reporting "still running", check `ps -o stat,pcpu`, the log's
  mtime against `date`, and the workspace diff. Flat CPU plus stale log plus no diff means
  dead — kill it and re-dispatch with a hard `timeout` so the hang ends itself. Report the
  last observable artifact (bytes, files, mtime), never the PID alone.
- **Process CPU and the launcher's stdout log are NOT a Hermes worker's liveness signal — the
  session record is.** A CLI worker streams its transcript into the profile's `state.db`, so a
  `> worker.log` redirect can sit at **0 bytes** for the entire run while the worker is perfectly
  healthy, and a MAX-reasoning worker sits at **0.0% CPU between long calls**. Condemning a lane on
  `ps` + log size + file diff alone will kill a working worker. Read the row instead:

  ```bash
  sqlite3 'file:'$HOME'/.hermes/profiles/<profile>/state.db?mode=ro' \
    "select api_call_count,tool_call_count,message_count,last_activity_at,last_activity_description \
     from sessions where id like '%<session-fragment>%'"
  ```

  A rising `api_call_count`/`tool_call_count` with `last_activity_description =
  'receiving stream response'` means alive. A worker that looked dead at 51 min / 0.0% CPU / 0-byte
  log / zero file edits was in fact healthy at api 35 / tool 61, mid-call. **Sample twice, minutes
  apart,** before calling any worker stalled or dead; reserve the flat-count-plus-flat-CPU case for
  the genuine hang above.
- **Do not hunt a worker's transcript with a recursive file search over the profile tree.** A
  `grep -r`/`find` there can run for minutes and time out (exit 124) while the answer is one
  indexed row in `state.db`. Query the DB to identify and read the session; search files only after
  the DB has named the session.
- **Zero output plus a hang has three causes; distinguish them before diagnosing.** A
  first-run prompt on stdin, an auth/route failure, and a provider plan/quota limit all look
  identical from outside. Probe the provider endpoint directly with `curl` rather than
  guessing: a `429` with a plan-limit body and a `retry-after` is provider exhaustion, not a
  broken CLI and not a bad flag — report the limit, window and reset time and stop.
- **A route can be alive and exhausted at the same time.** A successful `--version`, a
  catalog listing, or a `--help` read proves the binary, not the account. When the owner says
  a provider is out of balance, stop dispatching to it and say which lanes are stranded;
  do not keep retrying a path whose failure mode is silence.
- A CLI parse or resume-policy error means the worker did not start; confirm zero inference/tool activity and unchanged candidate state before retrying with corrected launch policy and new evidence paths. Exclude pre-inference refusals from source no-progress detection: an identical patch after a rejected command is a wrapper failure, not proof that a resumed model failed to edit.
- **A queued steer can be lost entirely, and there is no error when it is.** Steering a running subagent is delivered at its next tool boundary; if the worker is mid-long-call, finishes first, or the queue drops it, the instruction never reaches the model and the run continues on the original brief. Grep the transcript for a distinctive phrase from the steer: zero hits means it was not received. When the worker is still early, stop it, fold the requirement into the brief, and redispatch — do not assume delivery because the call returned `queued`. When it is late, treat the output as written to the old brief and re-dispatch rather than patching afterwards.
- **A steered requirement is not in force until it is in the brief.** For anything material — a truth constraint, a framing change, a new forbidden string — reissuing the brief is cheaper and safer than steering, because the brief is verifiable before the run and the steer is not.
- **A provider usage/quota stop mid-run is a partial, not a verdict.** A `429` or plan-limit result arrives as an ordinary `result` event with a non-zero exit and prose explaining it. Before reporting the run as producing nothing, read the run's own evidence directory and result files: the worker may have completed an earlier phase (a baseline, a build, a fixture run) before hitting the cap. Report what actually completed, mark the remainder `BLOCKED:provider-quota`, and never treat the aborted phase as a candidate failure.
- After a tool-iteration limit or contradictory final response, reconcile the exact Git HEAD, dirty paths, artifact hashes, and result-file existence. A late prose claim that a commit or report was not written can be stale; retain the failed run, but report the actual read-back rather than treating either the prose or the exit status as the complete state.
- A clean exit without a durable structured report is no verdict. On a same-session continuation, treat a final text fragment or narration about the next intended file write as incomplete even when the CLI exits 0; read back the exact report path before closing the lane, preserve the session and source, then resume with a short report-first brief when safe. If a tool-executing worker instead exits with an interrupted-provider result after leaving scoped edits, pin the partial tree and confirm its exact session is no longer executing before resuming it; never restart from baseline or report the edits as a completed candidate. On resume, request a durable checkpoint through the worker's file tool before further exploration and require its exact RESULT path on exit; an exit-zero narration or an interrupted stream without that file remains partial.
- **Chain a follow-on dispatch behind a live supervisor by waiting on the process, not by polling or by duplicating it.** Open a pidfd (`os.pidfd_open(pid)`) and block in `select.select([fd], [], [])`; that returns on real exit with no sleep loop and no wall-clock timeout. Verify ownership before waiting: a backgrounded supervisor's PID is usually a `bash -lic` wrapper whose `cmdline` holds the whole command as one quoted argument, so a byte-substring test against the raw argv fails even though the PID is correct — `shlex.split()` each element and look for the exact script path instead. Identify processes by their recorded argv, never by the fact that some Python process exists.
- **After any supervisor exit, confirm its agent child is gone before resuming the same session.** A wrapper can exit while the Hermes child keeps running; scan `/proc/*/cmdline` for the exact `--continue <session>` pair and refuse the new dispatch if it is still there.
- During long runs inspect process state, report mtime/size, and candidate diff; do not duplicate a live worker.
- Parent-owned gates rerun independently. Worker claims never equal acceptance.
- If source changes but the worker stalls before its report, inspect state, preserve the candidate, and resume the same lineage with a compact bounded request.
- For a named reviewer, verify the observed model/provider/client against the active task pin rather than a historical model example. A wrong route, incomplete output or unsupported claim of independence is no verdict.

## Windows profile/provider routing

- Treat a Windows config write, a profile display, a running gateway, and a successful worker turn as separate claims. Verify each one independently.
- Use the installed Windows executable directly for structured config writes. PowerShell may serialize mapping values incorrectly; pass compact JSON from a controlled process and read the target back.
- Treat `auth.json` credential-pool rows as redacted metadata, not portable credentials. Never migrate authentication by copying pool rows, fingerprints, labels, or status fields; use the approved secret/auth source and verify that the live runtime resolves it.
- A direct provider request or `/models` response proves only provider reachability/catalog access. Prove the Hermes path with an exact-marker worker invocation and a usage-file read-back containing the intended profile/model/provider.
- If the Hermes worker returns an authentication error, classify the route as blocked even when a direct provider request succeeds. Do not claim the Windows orchestrator has begun operating and do not silently switch provider, profile, or model.

Load `references/windows-provider-routing.md` for the bounded Windows mutation, proof, and credential-resolution diagnostics.

## Reporting

(Tool availability: see the Pitfalls entry on platform toolsets above.)

Record exact command, route/model, workspace, session/process ID, exit code, durable report path, changed paths, parent gate results, unresolved blockers, and effects performed (normally none). Keep accepted artifacts separate from deployment/publication authority.

## Pitfalls

- Do not use `--reasoning-effort`; this CLI rejects it.
- Do not put `-z`/`--prompt` after the `chat` subcommand; it is rejected as an unrecognized argument and no worker starts.
- **A tool absent from the session's toolset is a platform toolset gap, not a missing capability.** Before saying a tool such as `vision_analyze` is unavailable, list the platform's toolsets (`hermes tools list --platform <platform>`) and enable the missing one (`hermes tools enable <toolset> --platform <platform>`, backing up `config.yaml` first). Platform toolsets are configured per platform, so a Discord session can lack a tool that the CLI has. An enable takes effect only in a new session, so do not claim the tool works in the turn that enabled it; test it first in the next session.
- Do not write the brief and launch the worker in the same command; the read races the write and the worker exits on a missing file.
- Do not assume a queued steer was received. Grep the transcript for it; reissue the brief if it is absent.
- Do not pass a relative `--query-file`; it is resolved after `--in` and fails.
- Do not let a spawned worker inherit the parent's `HERMES_SESSION_*`/`HERMES_PARENT_*` env.
- Do not claim a worker started when the CLI only printed usage.
- Do not poll repeatedly without checking durable progress.
- **After a detached worker exits, its stdout log can still be 0 bytes — including the launcher's own exit sentinel appended with `tee -a`.** Transcript loss on teardown is silent. Treat completion as proven by (a) the process actually exiting and (b) the worker's output files read back from disk, never by log content or a captured exit line. If the worker died before its final-mile deliverables (contact sheet, overview composite, hash manifest, report), assemble the missing pieces yourself from the produced intermediates instead of re-dispatching.
- **Do not report a worker as "running" from a process table alone — but do not declare it dead from
  one either. Flat CPU, a 0-byte stdout log and a zero workspace diff occur in a **healthy**
  MAX-reasoning worker; confirm liveness from `state.db` `sessions` counts before killing or
  re-dispatching.
- Do not diagnose a silent CLI hang as a broken tool or a bad flag before probing the provider endpoint directly — a `429` with a plan-limit body is account exhaustion, not a CLI defect.
- Do not launch a fresh worker while the original process is alive.
- Do not treat a model self-report, successful build, or clean exit as independent acceptance.
- Do not launch an interactive Hermes UI from a headless worker. Use explicit `--oneshot -Q --format stream-json` for agent work, or `registry.dispatch` when only tool registration/invocation needs proving.
- Do not report `WinError 4551` / `Permission denied` on `hermes.exe` as a broken install or a bad flag: it is OS policy refusing an unsigned wrapper. Verify with `python -m hermes_cli.main --version` — if that works, bypass the wrapper everywhere you script.
- Do not hardcode `tools/python-<ver>+<hash>-win32-x64`; the build segment is opaque and changes. Glob `python-*` and take the newest.
