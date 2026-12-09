---
name: omp-system-agent-console
description: Use for web/voice consoles over omp RPC.
license: MIT
author: Oro
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/omp-system-agent-console sha256:9b42a475e00a8c4c; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# omp system-agent console (voice HUD over RPC)

## When to Use

Use when building a web or voice front end onto omp (`omp --mode rpc`), making omp
behave as a persistent system agent rather than an interactive coder, or operating
the `omp-jarvis` package (`packages/jarvis-voice` in the Vonix fork of oh-my-pi).

Companion to `omp-coding-agent` (config/routes). This covers the *service* layer:
protocol binding, doctrine injection, lifecycle, and the UI gates that catch what
unit tests cannot.

## Bind to the protocol, not to hopes

Read `docs/rpc.md` in the omp tree before writing a line. The facts that matter:

- stdin = one JSON object per line (commands), stdout = one JSON object per line
  (a `ready` frame first, then responses and session events).
- **Negotiate protocol v2 immediately.** The ready frame advertises
  `supportedProtocolVersions: [1,2]`; send
  `{"type":"negotiate_protocol","protocolVersion":2}`. Under v1 an oversized
  event is silently elided or errored; under v2 it arrives as base64 `rpc_chunk`
  frames that must be reassembled in index order and validated. A HUD that skips
  v2 will one day render a truncated tool result as truth.
- Frame shape gotchas, all verified live:
  - `message_update` carries `assistantMessageEvent`; text lives in
    `text_delta.delta`, thinking in `thinking_delta.delta`.
  - `tool_execution_start` gives `{toolCallId, toolName, args}`;
    `tool_execution_end` gives `{toolCallId, toolName, result, isError}`.
  - `message_end` carries the whole message and is **authoritative** — a rebuilt
    delta stream can disagree with it.
  - role can be `toolResult`; do not render it as an assistant bubble.
  - `prompt` is acked on *admission*, not completion; wait for `prompt_result`,
    and `session_settled` before calling the conversation finished.

## Server-side voice does not work without credentials — say so

`live_start` fails with "No Codex OAuth credential is available for a live call"
and `dictation_start` fails with "Speech-to-text is disabled" on a stock install.
Probe both before designing around them. The working split:

- **Browser does STT and TTS** (Web Speech API) — no credential, no model.
  Chrome/Edge only; detect absence and say so in the UI instead of faking it.
- **omp does the agent work** over RPC, so tools/rules/skills/MCP all still apply.

## Make omp a system agent via the append route

Use `--append-system-prompt <file>`, not `--system-prompt` (which replaces the
whole instruction block and drops tool policy and workflow guidance). The append
keeps generated sections intact and lands your text at the end.

Verify reachability rather than assuming: after startup, ask the live model to
quote its own instructions (e.g. "state the risk rows and reporting contract you
were given"). A model that reproduces them verbatim proves the file reached the
prompt. Commit that transcript as evidence; "I passed the flag" is not proof.

## Orphan prevention: stdin EOF is the real guard

omp exits when its **stdin closes** — that is documented, needs no signal
handler, and survives `SIGKILL` of the parent (where no handler runs at all).
Layer it deliberately:

1. On parent `exit`/signals: `child.stdin.end()`, then SIGTERM after a grace.
2. Watch `process.ppid` changing to 1 and self-terminate.
3. Never rely on SIGTERM alone; a child wedged mid-turn may ignore it.

Gate it for real: `kill -9` the **node** process (not the bash wrapper — that is
the classic false pass), then assert the child pid is gone and the port is
released. `pgrep -af` matching a shell wrapper will lie to you twice: once when
you "kill" the server, once when you "verify" the child died.

## Production checklist that actually bites

- **Readiness ≠ listening.** Return 503 from `/api/health` until the `ready`
  frame arrived *and* a `get_state` round-trip succeeded. Exit non-zero on a
  startup readiness timeout so systemd sees the failure.
- **Exempt health/metrics from the rate limiter**, or a supervisor polling every
  second 429s itself and reports a healthy daemon as down.
- **A closed stdout pipe must not kill the daemon.** Piping into another
  consumer that exits early raises EPIPE asynchronously; attach a
  `process.stdout.on('error')` that disables the console sink, and ignore `EPIPE`
  in `uncaughtException`.
- **Single-instance lock.** Treat a holder pid equal to your own as *alive* —
  otherwise a second acquire steals the lock it already holds. Reclaim only a
  dead pid.
- **Non-loopback bind = token + explicit allow flag.** This console drives an
  agent that edits files; refuse to start otherwise rather than warning.
- **Constant-time token compare** over SHA-256 digests (equal length, so
  `timingSafeEqual` cannot throw or leak length).
- **Command allowlist with per-command field allowlists.** Never forward a
  browser body to RPC wholesale; `bash`, `login`, `logout`, `fork` must not be
  reachable from a page.
- **Restart backoff with a ceiling** (e.g. 500ms → 30s) so a crash loop cannot
  spin the CPU.

## Serving beyond loopback is a different test

Exposing a console on a LAN address exercises paths loopback never touches. Run
it and use it from a browser before calling a deployment done — every defect
below was invisible on `127.0.0.1`:

- **Gate data and effects, never the app shell.** A browser cannot attach a
  header to its own `<script>`/`<link>` request, so putting static assets behind
  the token serves blank HTML plus 401s for the app's own files. Serve `web/`
  unauthenticated and require the token from every `/api/` handler. The shell
  holds no secrets; the transcript and the commands do.
- **A WebSocket upgrade cannot carry a header from page JS.** Read `?token=`,
  persist it (`sessionStorage`, not `localStorage`, so it dies with the tab),
  strip it from the visible URL with `history.replaceState`, and send it on the
  `ws://` URL. A HUD that only reads the query string connects unauthenticated
  even when the token is valid.
- **`return await` when a `try` wraps a call that can reject.** Returning the
  promise unawaited lets its rejection escape the `catch`: the 404/403 handler
  never runs, no response is written, and the request hangs until the client
  times out. A hang reads as "server is broken" and slips past any test that
  only asserts the status codes it did happen to receive.

Verify from the non-loopback address, not localhost: shell 200, an unknown path
404 **in milliseconds**, traversal refused, data 401 without a token and 200
with one. Then drive a real turn through the HUD at that address.

Deployment recipe (config layering, token flow, systemd unit, probe commands):
`references/remote-access-and-auth.md`.

## UI gates that catch what tests do not

Unit tests passed while the HUD was visibly wrong. Render it:

- **Duplicate bubbles.** A composer echoes the prompt locally, then the server
  sends the same message with a real `messageId`. Adopt the echo by id; do not
  append a second bubble. Passing the local key *as* the messageId defeats the
  adoption check.
- **Stuck "running" tool.** A `tool_execution_end` with no matching start must be
  rendered already-finished; otherwise it spins forever.
- **Mobile overflow from flex rows.** A status rail with `flex:1` stats and no
  `flex-wrap` measures 630px wide inside a 390px viewport. Classify overflow
  *per element* with ancestor-scroll detection, not by the page-level number.
  Zero page overflow can still hide 65 overflowing elements at desktop width
  while mobile reports 251px.
- Measure the orb, not the intent: sample the canvas for painted pixels and
  report a bounding box, since a CSS-correct canvas can be blank.
- **A turn is not a message.** One agent turn spans several assistant messages
  (narration, tool call, more narration). Attaching tool lines to the streaming
  message splits one turn's work across near-empty bubbles; collect them in a
  single activity block for the turn, and drop any assistant bubble that ended
  with neither prose nor reasoning.
- **Tool results arrive as an envelope** (`{content:[{type:"text",text}],details}`).
  Rendering it as JSON buries the output in metadata; unwrap and join
  `content[].text` before display.
- **Dead space is a real defect with a measurable signature.** A single-column
  stack on a tall tablet leaves a void below the transcript. Measure
  `unusedBottomPx` (viewport height minus the lowest content edge) and
  `transcriptFillPct`; a stacked orb at 768x1024 needs a side-by-side
  breakpoint around 720px, not just a desktop one.
- **A four-stat rail does not fit 390px.** Below ~480px, stack deliberately:
  brand and status on one row, stats on a single horizontally scrollable strip,
  actions on their own row. Cramming them into one row shrinks type to ~10px and
  reads as unfinished even when overflow measures zero.

## Verification ledger to quote in a report

```text
[ ] protocol v2 negotiated and chunk reassembly unit-tested (dupes, gaps, length)
[ ] doctrine reachable: model reproduces its own rules verbatim
[ ] real tool-call round trip through the UI's own composer
[ ] orphan: kill -9 node -> no omp child, port released
[ ] auth: no token 401, bad token 401, good token 200
[ ] rate limit: N+1 request 429; health not rate-limited
[ ] renders at 1440/768/390 with 0 edge-clipped pixels and 0 overflow
[ ] non-loopback: shell loads unauthenticated, data 401/200 by token
[ ] non-loopback: unknown path answers 404 fast (a hang is the bug)
[ ] service: kill -9 child -> new pid, restarts incremented, unit active
[ ] graceful SIGTERM: child exits, port released, shutdown logged
```

## Pitfalls

- **A fork is not your stale clone.** `gh repo fork --clone=false` creates it,
  but the fork may already track newer upstream than your working copy. Fetch,
  read `fork/main..HEAD` and `HEAD..fork/main`, then rebase — never force-push
  over upstream commits. Configure `git config user.email/user.name` in the repo
  first, or `git rebase --continue` silently refuses to make the commit.
- **`node --test` on a directory needs the trailing path form** (`node --test
  ./test/`) and reports exit 0 through a pipe; read the pass/fail summary.
- **A test asserting a stale-lock behavior must use a unique path per run**, or a
  leftover lock from the previous run is (correctly) reclaimed and masks the
  assertion.
- **Verify the remote, not the push output.** `gh api repos/<org>/<repo>/contents/<path>`
  proves the files exist at the pushed sha.
- **`StartLimitIntervalSec`/`StartLimitBurst` belong in `[Unit]`, not `[Service]`.**
  systemd ignores them in `[Service]` with only a warning, so the rate limit
  silently does not apply. Run `systemd-analyze --user verify <unit>` after
  writing one; it names the misplaced key.
- **A self-healing service is proven by killing its child, not by reading
  `Restart=`.** `kill -9` the agent process, wait, then assert the health
  endpoint reports a new pid and an incremented restart count while the unit
  stays `active`.
