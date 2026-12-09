# Grok Build headless dispatch — recipe & gotchas

Condensed from the VenaryAdminMUI dashboard wave (2026-07-16) and the
Tecton code-complete dispatch (2026-07-23, CLI **0.2.111**).

## Mandatory preflight (every dispatch)

```bash
grok --version
grok models
# auth probe — fixed token only; stop if not exact
timeout 45 grok -p "Reply with exactly: GROK_AUTH_OK" -m <pinned-id> \
  --cwd /tmp --output-format plain --max-turns 1 --always-approve
# flag allowlist — do not use anything missing from help
grok --help | head -200
```

If the first real job exits in seconds with `unexpected argument` / `usage:`,
it is a **CLI parse failure**, not a coding failure. Read the log, fix flags,
relaunch. Do not fall back to G0I worker for a SuperGrok flag typo unless auth
or SuperGrok itself is actually down.

## Continue warm sessions (token hygiene)

CLI agents must re-orient on every cold start. Prefer:

```bash
# same cwd — continues most recent SuperGrok session for that tree
grok --continue --cwd /absolute/repo --always-approve --max-turns 80 \
  --disallowed-tools Agent --output-format plain \
  -p "Successor pin: ... only the repair delta ..."

# or explicit
grok --resume <session-id> --cwd /absolute/repo ...
```

Only cold-start a **new** CLI agent when: session is dead, scope/risk pin changed enough that the old brief is invalid, or cwd/repo changed. Pass a short successor pin + failures from independent verify — do not resend the entire original epic.

## Completion → pin → verify (order is load-bearing)

1. Wait for **one** `notify_on_complete` (or confirmed process exit).
2. Record `git rev-parse HEAD` + `git status --short` as the **candidate pin**.
3. Only then start independent verification.
4. If HEAD or owned paths change during gates (worker still writing/committing), **invalidate** all evidence collected so far; wait for quiescence; re-pin; rerun gates.
5. Never attach gates run against a moving tree to the final verdict.

## Verified headless invocation (Grok CLI 1.0.70)

```bash
mkdir -p "${TMPDIR:?}/grok-waves"
grok --prompt-file /absolute/packet/slice.md \
  -m <owner-selected-live-model-id> --reasoning-effort <owner-selected-effort> \
  --cwd /absolute/pinned-candidate --permission-mode bypassPermissions \
  --no-subagents --disable-web-search --output-format streaming-json \
  > "${TMPDIR:?}/grok-waves/slice.jsonl" 2> "${TMPDIR:?}/grok-waves/slice.stderr"
```

Supply actual values from the fresh catalog/owner packet; `grok-4.7` and `xhigh` were accepted through this exact client, with backend `grok-4.7-build` reported separately. This is a command template, not a standing model binding. Use the task's authorized limits; do not invent tiny per-lane token/time cutoffs. Do not add `--no-alt-screen` to redirected substantive work.

Probe the intended launch's working directory and exact scoped artifact paths before multiplying optional flags across a wave: local help and backend session support can differ. If a directory option is rejected before tool execution, preserve prepared worktrees and failed evidence, remove only the incompatible option, and re-prove the specific harmless output write. A successful write does not grant broader filesystem or effect authority.

A JSON headless envelope may concatenate pre-tool narration with the final sentinel. Preserve that as a failed exact-text auth probe, not a pass; use a separate no-tool exact-sentinel probe and separately verify the real tool-written nonce. Require both genuine proofs. `streaming-json` provides incremental tool events for substantive workers; do not equate those events with finished candidates.

- `--reasoning-effort medium` is acceptable only for bounded mechanical/static lanes; use `high` for broad/concurrency/lifecycle work.
- Omit `--disallowed-tools Agent` only when native disjoint subagent fan-out is explicitly wanted; the parent integrates and gates all lanes.
- Use one prompt input: `-p`/`--single` for a small probe, or `--prompt-file` for a file-backed assignment. Both forms are exposed by live help; do not label the single-turn form obsolete or combine it with the file-backed form.
- `--always-approve` auto-approves tool execs; scope still depends on the brief.
- Always pin a real model ID from `grok models` — never invent `grok-build`.

### Historical Venary flags (DO NOT COPY BLIND)

Older notes used `--check` and `-p "$(cat …)"`. Those recipes are **stale** on
current CLI. Keep the waves below as scope examples only.

## Hermes background launch pattern

Create the artifact directory before launch. Bind `BRIEF`, `CANDIDATE`, `ARTIFACTS`, `GROK_MODEL` and `GROK_EFFORT` as shell variables from the exact approved packet; these are launcher inputs, not new Grok configuration keys. Use the terminal tool's background lifecycle instead of a shell background wrapper:

```text
terminal(
  command='grok --prompt-file "${BRIEF:?}" -m "${GROK_MODEL:?}" --reasoning-effort "${GROK_EFFORT:?}" --cwd "${CANDIDATE:?}" --permission-mode bypassPermissions --no-subagents --disable-web-search --output-format streaming-json > "${ARTIFACTS:?}/stream.jsonl" 2> "${ARTIFACTS:?}/stderr.log"',
  workdir="<pinned candidate absolute path>",
  background=true,
  notify=true
)
```

This uses the current terminal schema's `notify` field. Verify each worker's actual CLI arguments and tool execution before reporting the wave as active. Preserve failed launch artifacts and repair only the invalid invocation; do not recreate or overwrite the already pinned partial worktrees.

## Long background builds and resident continuation

Distinguish model/tool rounds from the frontend's wait after a final response. A headless client can perform many tools and then abort still-running builds and queued follow-ups when its background-drain deadline expires. Inspect the explicit error and owned tasks; do not classify this as quota or accept the last narration as completion.

Preserve source, logs and session ID, then resume in a private owned PTY:

```text
grok --resume <exact-session-id> --cwd <same-pinned-worktree>
  -m <owner-selected-live-model-id> --reasoning-effort <owner-selected-effort>
  --permission-mode bypassPermissions --always-approve
  --no-subagents --disable-web-search --minimal --no-alt-screen
  "<compact repair/continuation prompt>"
```

Use the positional prompt, not `-p` or `--prompt-file`, and omit headless output flags. An owned supervisor supplies the controlling PTY, PID, log and completion artifact without opening a desktop window. Prove a harmless tool action in this frontend before substantive resume; headless auth alone does not prove the resident tool loop.

Do not guess that zero disables a numeric timer or replace the owner's no-cutoff instruction with a huge arbitrary deadline. Reconcile interrupted background commands, preserve valid completed evidence, and rerun unfinished or invalidated gates against the correct source.

Detect readiness from durable structured output, actual completion of required builds/follow-ups and stable source/artifact identities—not process exit or log size. A settling window alone does not prove a compiler finished. Freeze an immutable source snapshot for parent checks; readiness is not acceptance.

## Do NOT poll (owner directive)

- Looping `process(action=poll)` re-fires the orchestrator and burns face usage.
- Dispatch → useful parallel parent work (or end turn) → handle **one**
  `notify_on_complete` event.
- A single status glance on user request is fine; a poll loop is not.

## Fast-fail log triage

| Log symptom | Meaning | Action |
|-------------|---------|--------|
| `unexpected argument '--check'` | Stale flag | Drop `--check`; put gates in prompt |
| `You are not authenticated` | SuperGrok auth dead | Owner re-auth (`grok login`); do not silently G0I |
| `Max turns reached` on turn 1 with tiny work | `--max-turns` too low or probe | Raise turns for builds; keep 1 for auth probe |
| Empty / 0-byte output during a run | Completion-buffered JSON or a launch/path failure; not enough evidence to call a hang | Check output mode, stderr and exact process; use `streaming-json` for incremental evidence and never duplicate a healthy worker |
| Worker claims PASS, gates missing | Self-report | Parent re-runs tests; reject candidate if gates fail |

## Vonix large-archive candidate briefs

For large Minecraft archive workflows, pass only sanitized metadata (paths, sizes, mount type, and process symptoms). Never provide archive contents, credentials, signed URLs, API keys, or world data. Ask Grok for procedure/guide advice, not acceptance; Hermes executes and verifies every gate.

This reference is retained for CLI details only. The current owner-facing face is Luna through the live configured Hermes route; authenticated Grok Build CLI is the eligible non-sensitive worker route. Routera/G0I Grok is not an automatic fallback. Reverify the exact live route and model before dispatch.

For the current Grok Build route, see `agent-delegation/references/cli/grok-build.md`.

Reusable large-archive corrections:

- Prefer the storage host's local path (`/srv/...`) for hashing, tar validation, and extraction; avoid NFS client paths for long CPU/IO jobs.
- Use script files plus `scp`, then explicit remote `python3 /absolute/script.py` or `bash /absolute/script.sh`; avoid nested quote-heavy SSH one-liners.
- Run long jobs under persistent supervision with PID, logs, heartbeats, and atomic reports; SSH exit 0 proves only that a launcher ran.
- Keep original archives immutable. Trim on fast local scratch, emit a new archive and sidecar, then transfer the verified candidate to private VonixStorage.
- Verify present chunks below the `InhabitedTime` threshold; selection CSVs can contain empty/deleted slots and are not sufficient proof.
- Worker advice/self-report is candidate data only; parent reruns deterministic gates.

## Verify-don't-trust

Workers self-report is not acceptance. Parent must:

1. Confirm worker quiescence and pin candidate HEAD/tree (see completion order).
2. Read actual diff vs owned paths against that pin only.
3. Re-run the brief's verification commands at that pin.
4. Prefer **composed/production-shaped** artifact checks over template-only:
   - systemd: verify generated **instance + drop-ins**, not only `*.service` templates
     (`systemd-analyze verify` with a temp root that installs template + drop-ins).
   - runtime: exercise concurrent lifetime (`both` mode) if claimed — not only argparse.
5. Confirm no secret values, no forbidden paths, no deploy side effects.
6. Record candidate status separately from effect authority.

Venary wave lesson: workers said PASS while `App.tsx` routes were unwired and
`tsc` failed unused imports. Tecton Sol lesson (2026-07-23): template
`systemd-analyze` passed while UUID drop-ins produced duplicate `ExecStart` and
an unstartable unit. Always run the project gates yourself on the composed shape.

## Disjoint-file fan-out example (Venary — scope pattern only)

- Wave A: `src/pages/Minecraft*.tsx`, commerce pages + fixtures
- Wave B: `src/pages/discord/*.tsx` + discord types/fixtures
- Wave C: system/admin pages + system types/fixtures
- Parent-owned: `App.tsx`, `nav.ts`, `AppShell.tsx`, `theme.ts`, `auth.tsx`,
  `lib/api.ts`

For Tecton code-complete (2026-07-23): parent kept `dashboard/**` dirt out of
worker scope; worker owned `tenant-runtime/**`, `agent-host/**`, selected
`control-plane/src/runtime/**` + docs.

## Result contract reminder

Require `.workflow/<task>-RESULT.json` with
`status: candidate_complete|blocked|needs_escalation|failed` — never `accepted`.
