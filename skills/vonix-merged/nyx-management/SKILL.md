---
name: nyx-management
description: Use when operating or deploying Nyx/VeltSupport. Apply safe lifecycle, readiness, routing, and text-path verification gates.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/nyx-management sha256:2b3e7b6ca6907195; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Nyx Management

## When to use

Load this skill for any request to manage **Nyx/VeltSupport**: clear a user session, inspect or restart the bot, change model/web/tool configuration, diagnose tool behavior, update SOUL/trust-gate/plugin code, inspect KB retrieval, or verify production health.

See `references/nyx-deployment-gates.md` for deployment preflight, `references/agent-write-only-filing.md` for proposed-review filing lanes, and `references/player-visible-progress.md` for Discord tool/progress visibility; use the KB skill for KB/MCP.

## Runtime map (verify live state first)

**The service is `nyx.service`, NOT `veltsupport.service`.** The old Velt service is
**retired with no unit file at all** (`systemctl is-enabled veltsupport.service` → `not-found`,
`is-active` → `inactive`); `/opt/veltsupport` now holds only `wiki/` plus a vestigial
`hermes_home/logs/output-guard.log`. Anything in this skill that referenced `veltsupport.service`
or `/opt/veltsupport/hermes_home/config.yaml` was the previous architecture — read the live unit,
never the old path.

- Service: `nyx.service` (unit `/etc/systemd/system/nyx.service`), `User=nyx Group=nyx`
- Working dir / repo: `/opt/nyx` (deployed content — **not** a git checkout, no remote)
- Config: `/opt/nyx/etc/nyx.yaml` (via `Environment=NYX_CONFIG=`)
- Persona/policy: `/opt/nyx/docs/SOUL.md` — the SHARED core. Nyx is now surface-aware:
  `SOUL.web.md` and `SOUL.discord.md` are overlays appended to the system prompt based on
  `Incoming.surface` ("discord" default, "web" from the website chat) and loaded by
  **mtime** — editing an overlay lands without a restart, but the model only sees it on a
  fresh turn. Keep the shared core in `SOUL.md`; put only surface differences (renderable
  markdown, length limits, paste rules) in the overlays.
- Knowledge base: `NYX_WIKI_PATH=/opt/veltsupport/wiki` — deliberate, legacy-*named*, canonical content
- Bot HOME: `/var/lib/nyx`; `CODEX_HOME=/var/lib/nyx/.codex`
- Per-turn log: `/var/log/nyx/turns.jsonl` (discord surface) and
  `/var/log/nyx/turns-admin.jsonl` (control plane) — see "Which engine is live"
- Local MCP: loopback `:3199`, implemented by `venary.service`
- Guild/channel: `NYX_GUILD_ID=1556813047048314940`, `NYX_ALLOWED_CHANNELS=1559462663715553361`

### Which engine is live — read the unit, not this skill

**Two engines exist on this host; only one answers Discord.** `systemctl cat nyx` decides.
Never infer the brain from files present on disk.

| Engine | Unit `ExecStart` | State |
|---|---|---|
| **Rust** (current) | `/opt/nyx/bin/nyx-rs serve --config /opt/nyx/etc/nyx.yaml` | **live** |
| Python/Node (legacy) | `node /opt/nyx/bin/gateway.mjs` → `python3 -m nyx.worker` | retained below |

The Rust engine is one static binary with an in-process pipeline: a single crate set
(`nyx-core`, `nyx-llm`, `nyx-mcp`, `nyx-agent`, `nyx-discord`, `nyx-http`, `nyx-knowledge`,
`nyx-cli`) where `nyx check` is the `ExecStartPre` gate and `nyx bench` measures hot paths.
Build, deploy, and the traps that exist ONLY there: `references/rust-engine-operations.md`.

**The legacy Python tree is still executed.** `nyx-review.timer` runs
`/opt/nyx/nyx-review.py` and `nyx-eval.timer` runs `/opt/nyx/nyx-eval.py`; both import
`nyx.*`. So `/opt/nyx/nyx/*.py` and `/opt/nyx/bin/nyx-rs` are two live code paths with
separate restart domains — editing one does not change the other's behaviour.

`nyx-control.service` runs **the same binary** in control mode
(`nyx-rs control --addr 127.0.0.1:3198`), not `bin/nyx-control.py`. The HMAC contract is
unchanged (see below); read the unit before assuming which file answers :3198.

- Authoring repo: `/home/vibegonex/DEV/nyx-rs` (Rust workspace, branch `master`).
  `/opt/nyx` is deployed content and is **not** that repo.
- **The turn log is PER SURFACE.** `nyx.service` writes to `NYX_TURN_LOG`
  (`/var/log/nyx/turns.jsonl`); `nyx-control.service` writes
  `/var/log/nyx/turns-admin.jsonl`. A reader pointed at one file cannot see the other
  surface's traffic, and a panel that hardcodes `/var/log/nyx/turns.jsonl` reports
  `today: 0` against a busy bot. Writer and reader must name the SAME path.
- Turn rows carry a `source` field (`discord` / `admin` / `eval`). The review lane
  deliberately counts only `source=discord`, so probe traffic will not appear there —
  that is the lane working, not a broken log.

### Legacy architecture: Node gateway shell driving a Python core

```
nyx.service → node /opt/nyx/bin/gateway.mjs      (PID 381372 when verified)
               └─ spawn("python3", ["-m", "nyx.worker"])   (PID 381384)
```

The Node side owns only the Discord adapter, the request queue (`busy`/`pending`), the worker env
allow-list, child lifecycle, and JSONL over the child's stdout. **The brain is Python** —
`pipeline.py` (Vonix trust gate, rate limits, session window, output scrubbing), `wiki.py`
(`WikiRecall`), `llm.py` (provider dispatch), `grounding.py`, `mcp.py`, `guard/`, `tools/`.
Treating `nyx/` as dead code because the unit runs `node` is a known trap.

### codex-bridge / CODEX_HOME — an alternate provider mode, dormant by default

`llm.py` sets `_codex_mode = (agent.api_mode == "codex_sdk")`; only in that mode does it spawn
`node <codex_bridge_path>` and speak JSONL `{prompt, workdir}` to it instead of using HTTP. The
bridge pins exactly one route — `openai/gpt-5.6-luna` at `https://api.routera.one/v1`, low
reasoning, **read-only sandbox, empty working dir, one-shot thread** (no Codex conversation
persists), live web search the only external path.

- **Live config today**: `api_mode: chat_completions` — so the bridge carries **no traffic**.
  (Do not pin a model id or base URL here; the route changes by owner decision and a stale
  line contradicts the route section below. Read `agent.model` / `agent.base_url`.)
- It is still a **boot requirement**: the unit's `ExecStartPre` tests it readable, `setup.sh` runs
  `node --check` on it, and selecting `codex_sdk` mode hard-fails if the file is missing.
- `CODEX_HOME` (`/var/lib/nyx/.codex`) isolates the Codex SDK home **per request** so no session
  state lands in the repo or production dirs; the bridge strips secrets from the JSON protocol and
  passes the provider key only to the child CLI.

### The wiki is a boot-critical dependency, not just a data dir

The unit sets `NYX_WIKI_PATH` **and** runs `ExecStartPre=test -r /opt/veltsupport/wiki`;
`worker.py` resolves the env var into `WikiRecall`, and `require_wiki_corpus()` **fails boot if the
index is empty**. So an empty or renamed corpus is an outage, not a degraded mode.

If the path ever moves: rsync → change `NYX_WIKI_PATH` **and** the `ExecStartPre` → restart →
leave the old path as a symlink for one release so rollback is a one-line revert. The rename itself
is an owner naming decision (`/opt/nyx/wiki` or `/srv/nyx-wiki`); do not move it unilaterally.

**No version history exists for it.** `/opt/nyx` and `/opt/veltsupport` are deployed content
without a git remote; preserve a backup before KB edits. When reporting KB state, give the count *with its scope*:
the tree holds ~3,632 `.md` files across all packs, of which 573 are LingGango-scoped — quoting one
number without its scope is how a correct count reads as a wrong one.

## Fast operator commands

`nyxctl` is **not on this host** — it was the old-host wrapper (`/usr/local/bin/nyxctl`
→ `/opt/veltsupport/bin/nyxctl`), and `command not found` is the expected result. Drive
the service directly:

```bash
systemctl is-active nyx                       # state
systemctl restart nyx                         # picks up /opt/nyx changes
tail -20 /var/log/nyx/gateway.log             # worker ready / tools / policy / wiki counts
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3199/mcp/velt/health
tail -3 /var/log/nyx/turns.jsonl              # real per-turn tool usage (see below)
cd /opt/nyx && python3 tests/test_pipeline.py && python3 tests/run_guard_port.py
```

Restart domains: `/opt/nyx` code or config → `nyx`; MCP tool JS under
`/var/www/VenaryService` → `venary` (slow boot, see "Restart cost"). `venary` must be
bound before a Nyx restart, or the worker logs `velt mcp probe failed (connection
refused)` at boot — harmless at call time, but do not read it as a broken tool lane.

**`NRestarts=0` is not proof of stability.** It counts only automatic restarts of the
current unit run, not manual bounces. Before quoting uptime, count recent `Started
nyx.service` events and read the current process age; report both and distinguish history
from an active crash loop.

## Control-plane `/chat` auth (the website chat path)

The admin/web chat endpoint is `POST http://127.0.0.1:3198/chat` on `bin/nyx-control.py`,
NOT a bare key header. It signs the body with HMAC-SHA256:

- Headers: `X-Nyx-Signature` (hex digest) and `X-Nyx-Timestamp` (epoch MILLISECONDS,
  within ±60s replay window). `X-Control-Key` is NOT read by this handler.
- Canonical string: `METHOD\npath\nsha256(body_hex)\nts` (no query string in path).
- Key: `NYX_CONTROL_KEY` lives in **`/etc/venary.env`** (not `/etc/nyx.env`). Source the
  venary env file, never print the value.
- Response: `{reply, tools, elapsed_s, reason, tokens}` — the reply text is the top-level
  `reply` field, NOT `file.text`. A `401 Unauthorized` means the signature/timestamp/body
  did not canonicalise; check you hashed the exact request body bytes.

## Consuming the control plane from a web app (proxy pattern)

A web front-end must never hold `NYX_CONTROL_KEY`. Make the web app the signing
party and the browser a plain-text client: browser → app route → HMAC-signed
loopback call → Nyx. Verified end to end at 1.4s for a live status question.

- **Read the key from the environment at call time**, and deliver it to the app's
  own unit as `EnvironmentFile=-/etc/nyx-control.env` (the leading `-` makes a
  missing file non-fatal). Never copy the value into a unit file, a deploy
  script, argv, or a template — the file is already mode 600 and root-owned, and
  systemd reads it as root.
- **Pin the upstream to loopback.** Build the URL from a constant
  `127.0.0.1:3198`, not from configuration, so a typo cannot turn the route into
  an open proxy to an arbitrary host.
- **Canonicalise in one place.** Build `METHOD\npath\nsha256(body_hex)\nts`
  inside the signer from the exact bytes you are about to POST. Timestamp is
  epoch MILLISECONDS within ±60s; a `hexdigest()` computed over the wrong
  encoding (or a re-serialised body) yields 401 with no useful detail.
- **Pin the HMAC with a known-answer test.** RFC 4231 case 2
  (`key=Jefe`, `msg="what do ya want for nothing?"` →
  `5bdcc146…ec3843`) catches every variant mistake — endianness, block size,
  key padding — at unit-test speed instead of through a live 401. Implementing
  HMAC locally over an existing SHA-2 dependency avoids adding a crate for one
  call path, but only the KAT makes that safe.
- **Unconfigured must be its own error, not an empty answer.** Return a distinct
  `503` with a named code (`nyx_not_configured`) when the key is absent, and log
  the reason server-side. "The agent said nothing" and "the agent is not wired"
  must not look identical to an operator or a visitor.
- **Never surface an upstream error body.** It can echo the request. Return a
  code; keep the detail in the service log.

### A public agent surface needs a rate limit, not a login wall

A support chat can be anonymous — that is the point of a support surface — but
every turn spends real model budget, so an unthrottled public endpoint is a
cost-abuse vector. Verify the refusal before shipping: an anonymous POST that
answers `200` is an open spend path once the URL is known.

The control that fits is a sliding window keyed per caller, with a hard global
ceiling so a distributed flood still cannot drain the budget:

- Anonymous callers keyed by address: a handful per window (8 / 10 min works).
- Signed-in callers keyed by **session id**, not address, so the allowance
  cannot be reset by dropping a cookie; give them more headroom (30 / 10 min).
- A global ceiling (~120 / 10 min) checked BEFORE the per-caller bucket, so a
  fresh-looking flood is still stopped.
- Return `429` with `retry_after_s` and a `Retry-After` header, and sweep empty
  buckets on a timer so the map cannot grow unbounded.

**Then make every refusal distinguishable in the UI.** Collapsing rate limit,
busy, not-configured, too-long and genuine failure into one "couldn't answer"
line hides the only case with a useful action; a rate limit should say what
happened and how long to wait. Drive the real form until the limiter fires and
read the rendered sentence — do not infer copy from the response code.

### Probing a CSRF-gated route: log in through the form

An admin route guarded by a double-submit CSRF token needs BOTH cookies. A probe
that injects only the session cookie (e.g. via CDP `Network.setCookie`) gets
`403 csrf_failed` on every mutation, which reads exactly like a code defect. Log
in through the real login form so both `vonix_session` and the readable CSRF
cookie are issued, then read `document.cookie` to confirm. Only a cookie set with
`HttpOnly` is invisible to JS — a double-submit token must NOT be, and if it is,
that is the bug rather than the probe.

## Remote-change hygiene (Windows host → Linux target)

Work is staged on a Windows host and pushed to the box, which creates three failure
modes worth paying for up front:

- **Strip CR before running anything you `scp`.** A Windows-authored script keeps
  CRLF and the target fails with `bash: /root/x.sh: /bin/bash^M: bad interpreter:
  No such file or directory` — which reads like a missing file, not a line-ending
  bug. Run `sed -i 's/\r$//' <file>` after the copy, for scripts and Python alike.
- **Never rely on an EXIT trap alone to restore live config.** A driver that patches
  a config file, runs trials, and restores via `trap ... EXIT` leaves a TRIAL VALUE
  LIVE if it is killed. Save the original to a sidecar file and re-apply it at the
  START of every run so a half-finished run self-corrects, then read the value back
  after any kill before trusting the file.
- **When injecting an import into a Python file, `from __future__` must stay FIRST.**
  Prepending `import pathlib` above `from __future__ import annotations` is a SyntaxError
  that only surfaces at worker boot — the unit starts, the Node gateway spawns the worker,
  and the worker dies with the SyntaxError while the journal still just says `78/CONFIG`.
  Place new imports after the `__future__` line (or after the docstring), then prove with
  the real import (`python3 -c "import nyx.pipeline"`), not `ast.parse`. To reproduce a
  worker failure in isolation, run `python3 -m nyx.worker` with the unit's env sourced
  (`EnvironmentFile=/etc/nyx.env`); without it you get a misleading `config not ready`
  first.
- **Do not nest SQL inside an `ssh '...'` heredoc.** Three quoting layers (ssh, bash, psql `$$`/`'`) silently mangle identifiers — observed `where key = 756760'api_key'` from `$$'\''api_key'\''`. Write a small `.py` on the Windows side, `scp` it to `/tmp`, and run it with the env sourced (`set -a; . /etc/venary.env; set +a; python3 /tmp/x.py`), passing values via `os.environ` and `subprocess` args. Print only names, lengths and prefixes for any credential-adjacent column.
- **Triage housekeeping by purpose, not age, and move rather than delete.** On a
  recently built host an mtime cutoff is useless — everything looks new. Classify by
  what references the file and what it does: keep what a unit/timer executes, what
  runbooks call, and what re-runs as a gate; archive the rest into a dated dir with
  a `MANIFEST.md` naming each file, why the kept ones were kept, a one-line restore,
  and an explicit delete policy. Before moving anything, grep units, timers, cron
  and the service trees for `/root/` and for the filenames themselves — a moved
  script that a timer `ExecStart`s is an outage.

A whole-table data backfill counts as a production change: take a pre-image, apply,
read back, and probe through the bot's own tool. Verify a display/name fix for both
NULL and empty-string results and confirm the `live` marker still sorts retired rows.

## Standard workflow

1. Inspect current state: `systemctl is-active nyx`, relevant logs, and structure-only
   config reads.
2. Identify the exact turn for behaviour complaints from `/var/log/nyx/turns.jsonl`
   (tools, rounds, `used_web`, `deflected`). Do not infer tool use from response prose.
3. For config/code changes, preserve secrets and write minimal diffs.
4. Deploy touched files as `root:root 644` under `/opt/nyx`; `docs/SOUL.md` must stay
   readable by the service user or the unit refuses to start.
5. Run the offline test suite (`tests/test_*.py`, each is a plain script) BEFORE the
   restart; a passing suite on another host is not deployed evidence. **A green `ast.parse`
   is not a green module — import it.** `ast.parse` ignores decorator attachment, so a
   helper inserted before the first `@dataclass` line can land BETWEEN the decorator and its
   class: syntax checks pass and every test then dies
   `AttributeError: 'function' object has no attribute '__mro__'`. Gate any programmatically
   inserted helper with `python3 -c "import nyx.pipeline"` (the real import), not `ast`.
   **A readiness gate that prints a failure and exits 0 is not a gate — prove it fails.**
   Run it once against deliberately broken input (drop one allowlisted tool, unset one
   provider key) and require a non-zero exit AND the named blocker in stdout. A check that
   only appends a `FAIL` row without setting the fatal flag is indistinguishable from a
   pass under `ExecStartPre`, so the unit starts a service its own report rejected.
6. Restart the right domain (see above), then poll MCP health for `200` rather than
   assuming a fixed wait.
7. Verify on the target: service active, Discord READY line, 29 tool schemas, wiki
   article count, active web backend, and — for behaviour fixes — a real pipeline turn
   with tool-call capture.

## Probing the live agent without leaking secrets

`sudo -u nyx env VELT_MCP_KEY="$KEY" python3 probe.py` puts the key VALUE on the
process command line, where `ps aux` prints it into your transcript. Use a
root-owned wrapper that sources the env file and forwards only variable NAMES:

```bash
# /root/nyx-probe-run.sh  (mode 700)
set -a; . /etc/nyx.env; set +a
exec sudo -u nyx --preserve-env=VELT_MCP_KEY,TAVILY_API_KEY,G0I_API_KEY \
     env NYX_WIKI_PATH=/opt/veltsupport/wiki NYX_TOOLS_ENABLED=1 NYX_WEB_ENABLED=1 \
     python3 "$@"
```

Keep probe scripts in `/tmp` (world-readable) — `sudo -u nyx` cannot traverse
`/root` (0700), so a probe placed there fails with `Permission denied`.

Public testing of Nyx in a live channel (posting as VenixAgent, the `ignore_bots`
temporary window, and cleanup) has its own procedure: `references/public-channel-testing.md`.

**Setting** a secret is the mirror-image problem. `/root/nyx-set-key.sh <VAR_NAME>`
reads the new value from a hidden prompt, rewrites `/etc/nyx.env` atomically
(mode/owner preserved), restarts `nyx`, and runs a live check — so the value never
lands in argv, shell history, or a transcript. Argue keys by NAME only and never let
one into chat: name the key, hand over the command, ask for a non-secret
confirmation.

**Never `grep` a provider name out of a config file.** Hermes' `config.yaml` stores some
provider keys INLINE (`api_key: closerouter_…`), so `grep -n -i closerouter config.yaml`
prints the secret into the transcript — the exact leak the probe wrapper exists to prevent.
When you need a key's value, run a script that extracts it and writes it straight to a file
for `scp`, printing only the length and a short prefix; when you only need to know it
exists, grep for the NAME (`grep -oE '^[A-Z0-9_]+=' file`). If a value does reach the chat,
lead the next message with a rotation alert rather than burying it.

A provider env file authored on Windows carries CRLF, and `. file` then injects `\r` into
the value — a base URL becomes `https://host/v1\r` and every call dies with
`URL can't contain control characters`. `sed -i 's/\r$//' <envfile>` after the copy, for
scripts and env files alike. Two constraints to state up front: `VELT_MCP_KEY` also needs the
`velt_mcp_config` row rotated or every tool call 401s, and provider keys are not all
rotatable by API — establish provenance and rotatability before promising a rotation
(see `minecraft-support-knowledge-research` → `skill_view(name='minecraft-support-knowledge-research', file_path='references/loopback-mcp-hmac.md')`)

## Rotating the MCP HMAC key

Only `/etc/nyx.env` and the `velt_mcp_config` row hold this key — confirm that before
rotating by grepping for the variable name across `/etc` and the repo (other consumers
would need the same swap). The backend already supports a rotation window: `hmac.js`
accepts `hmac_key_previous` as well as `hmac_key_current`.

Order matters:

1. Read the current value from the env file **inside the process** and generate the new
   one there too. Never put either on a command line — a helper script that reads the
   file, writes the DB via `psql` on **stdin**, rewrites the env atomically (preserving
   mode/owner), restarts the service and then prints only booleans gives you a full
   rotation with no key material in argv, `ps`, history, or a transcript.
2. DB first: `hmac_key_previous = hmac_key_current`, then `hmac_key_current = <new>`.
3. Then the env file, then restart the service.
4. Verify the NEW key works through the running service, then clear
   `hmac_key_previous` to revoke the old one.
5. **Wait past the config cache before judging revocation.** The MCP config loader
   caches the row for a few seconds, so an immediate re-test with the old key still
   succeeds and reads as a failed rotation that actually succeeded. Re-check after the
   window, and prefer proving rejection structurally — `hmac_key_previous IS NULL` plus
   a deliberately wrong key returning `401 invalid_signature` — over re-typing the old
   secret just to watch it fail.

An HMAC key cannot be "rotated" on a provider's behalf, and a legacy key whose owning
account is unidentifiable cannot be rotated at all: provider `/usage` endpoints report
plan and counters, not identity. Report that plainly and offer the real options —
leave it, replace the provider, or issue a fresh key on an account the owner controls.
Prefer any `*_set_key.sh` style helper that self-validates with one live call, and
prove the check is meaningful by running it once with a bogus value (expect the
provider's auth error, not a pass).

## Per-turn behaviour log

`nyx/pipeline.py` writes one JSON line per turn to `/var/log/nyx/turns.jsonl`:
tool names in order, rounds used, `used_web`, reason, latency, tokens, a truncated
question, and salted user/session hashes. It is the only machine record of which
tools ran — use it instead of inferring tool use from reply prose. Ownership
bites: if a root-run test creates `turns.jsonl` or `/var/lib/nyx/turn-log-salt`,
the service cannot write them; `chown nyx:nyx` both after any root-side run.

**Cache hits are a NESTED usage field, so flatten them or they vanish.** `prompt_tokens_details.cached_tokens` (and Anthropic-style `cache_read_input_tokens`) sit below the top level, so a sum over top-level ints records ZERO cache reads forever. Both engines flatten this in one place — Python `llm._usage_flatten()`, Rust `nyx_llm::usage_flatten()` — and the turn log carries `cached_tokens` per turn. **Confirm the field is wired before interpreting a zero**: a hardcoded `0` in the writer is indistinguishable from a provider that never caches, and it was exactly that defect which made 522 turns read 0% (see "The live engine is RUST").

**The real lever is prefix STABILITY.** Never inject variable content (dates, per-session ids, fresh greetings) ahead of the system block and tool schemas, or every round is a cache miss. A tiny probe showing `cached_tokens=9` is measuring the cache floor, not a broken feature.

## Restart cost

`venary.service` (the MCP backend) does NOT bind its port until Discord bot init
and the service list finish — measured ~4.5 minutes on a cold restart, ~15-20s
warm. The public site and every Nyx tool are down until it binds. Restart it once
per change batch and poll `http://127.0.0.1:3199/mcp/velt/health` for 200 rather
than assuming a fixed wait.

## Session-reset rules

- A fresh context requires clearing **both** canonical routing in `state.db.gateway_routing` and the `sessions/sessions.json` mirror.
- Archive/end the active session rather than deleting messages.
- Stop the service before editing session state so in-memory routing cannot write stale state back.
- Create a backup first and restart afterward.
- Verify: active sessions = 0, DB routes = 0, JSON route absent; the user's next Nyx message creates a new session.

## Behavior diagnosis

For claims such as “Nyx skipped its KB”:

1. Locate the exact inbound turn and correlation ID in `agent.log`.
2. Read only that turn’s window.
3. Require actual `tool ... completed` lines. A trust-gate injection log proves only that guidance was injected.
4. Local-KB-first gameplay flow should show `vonix_wiki_search` and applicable pack/mod/item/recipe tools before web calls.
5. Broad pack reports should use `vonix_mc_server` + `vonix_modpack_mods` + focused wiki searches.
6. Web fills gaps only after local tools; blocked/failed web must not erase usable local evidence.
7. `delegate_task` is unavailable to the public bot and must not be attempted.

## Web-provider checks

Two providers, selectable at runtime without a code change: `NYX_WEB_BACKEND`
(`tavily` | `exa` | `hybrid`), `NYX_WEB_PRIMARY` (`exa` | `tavily`) and
`NYX_WEB_MIN_RESULTS` in `/etc/nyx.env`, all editable from the control plane
(`POST /env`) and therefore from the admin UI. **`hybrid` is a ladder, not a
fan-out**: ask the primary, and only if it errors or returns fewer than
`NYX_WEB_MIN_RESULTS` ask the other, then merge primary-first de-duplicated by URL.
Measured on 14 real support questions: both providers had identical recall (14/14)
but different top sources — Exa put an authoritative source at #1 in 8 cases and
never served YouTube at #1; Tavily did so 3 times. So Exa is the default primary
and Tavily is the cross-check. Fail-closed is per-backend: with `backend=exa` and no
`EXA_API_KEY` the lane disables rather than silently answering from Tavily.

Probe with `tests/test_web_backends.py` (mocked, asserts endpoint/payload/auth
header, URL de-dup, fallback threshold, fail-closed, and that no key reaches an
error string) and `tests/test_hybrid_live.py` (real API calls, prints which provider
served each query and whether the fallback fired).

**A local browser is refused for this bot by measurement, not taste.** The host has
1 vCPU / 1642MB RAM with no browser engine installed; search APIs answer in
~0.5s where a headless page is seconds and 250-600MB. More importantly the public
bot's whole posture is read-only declared tools — a browser is an interaction
surface (cookies, clicks) fed by untrusted page text. If a renderer is ever needed,
make it a single-URL text extractor with no clicks/cookies/login, off this box, and
only after turn logs show real pages both extractors fail on.

## Scope enforcement

- **A policy block in SOUL.md is not enforcement.** A 26 KB system prompt on a fast model still
  answers "write me a Pong game". Put a deterministic classifier in front of the model call
  (`nyx/guard/scope.py`, invoked in `pipeline.handle()` before rate limit/LLM) returning the canned
  refusal with `reason="out_of_scope:<category>"`. Allowlist beats blocklist: any Vonix/Minecraft
  term keeps the turn in scope so real support questions still reach the model.
- **Match AUTHORING INTENT, not just programming languages.** A language-only blocklist passes
  "how to write KubeJS scripts" straight through, because mod-script ecosystems are not language
  names. The rule is `authoring verb × artifact`, where artifacts include kubejs, crafttweaker,
  zenscript, groovy, datapack, resource pack, plugin, script, function file, custom mod. Run that
  rule BEFORE the Vonix-term allowlist, or a request suffixed "…for my pack" is rescued by the word
  "pack" and answered. Then exempt the DIAGNOSTIC tail explicitly — version, install, crash, error,
  log, config, "not working", "why doesn't" — so "what kubejs version does the pack use" and
  "kubejs script error on startup" still reach the model. Keep the classifier unit-testable
  (`python3 -c "from nyx.guard.scope import classify"` over a matrix of both shapes) and re-run that
  matrix on every tightening; each blocked phrasing the owner reports becomes a case in it.
- **Two processes run the pipeline.** `nyx.service` (gateway/worker) and `nyx-control.service`
  (loopback HMAC API used by the website/admin) each import `nyx.pipeline` in their own
  interpreter. Restart BOTH after any pipeline edit or one path silently keeps the old code.
- **Use parenthesised multi-line imports.** A backslash-continued import written through a heredoc
  loses its backslash and raises `SyntaxError: trailing comma not allowed`.
- **Emitting markdown is not rendering it.** The web surface is told it may use tables, code fences
  and headings, so the website chat needs its own renderer — a plain `pre-wrap` bubble shows literal
  `**` and `##`. Use a small parser that builds React nodes (never `dangerouslySetInnerHTML`, since
  the text is model output) covering fences, inline code, bold/italic, headings, lists, quotes and
  pipe tables. Verify by counting rendered nodes and by asserting zero literal `**` remain:
  `document.querySelectorAll('.md-h/.md-p/.md-table').length` plus a regex count on the bubble text.

## Session isolation

- **Every visitor must have a distinct user id.** The realm API originally sent a hardcoded
  `user_id: 'realm-ui'`, so with `session.scope: channel` all website chats collapsed into one
  conversation and Nyx answered other people's questions. Generate a per-browser id in
  `localStorage`, forward it from the Node API, and key the session `web:<user_id>`.
- **Exempt the web surface from the Discord channel allowlist.** A per-visitor key like
  `web:<id>` is not an allowed channel id, so `handle()` returns `channel_not_allowed` until the
  check is gated on `surface != "web"`.
- **Discord keeps one shared channel session** (owner cache design); isolation is per-surface, not
  a global switch.

## Safety and ownership

### Make wiki lookups fast (measured, ~25x)

**Precision-first — rank only a bounded candidate set.** A ranked `AND` query, then a recall fill from a bounded candidate set that is STILL ranked (an unranked recency fill silently returns recent-but-irrelevant rows), then a substring fallback on a `pg_trgm` GIN index. Re-check relevance after any speed change: this is a search-ranking edit, not just an index tweak. Buffers, timings, and the index recipe: `references/wiki-search-performance.md`. Probes: `tests/measure_lookup.py` times the real client; `tests/check_wiki_quality.py` asserts the know-hard queries still return content.

### The review lane: propose, never apply

Nyx does **not** learn, and nothing a public user sends may become curated reference data. The lane reads the turn log and emits **proposals only** — it cannot write policy, tools, the allowlist, or knowledge. Design, the provenance trap, and the negation-window fix for its proposal screen: `references/review-lane.md`.

### Measured answer-quality and latency defects (2026-10-20 audit)

Six findings that recur every time this box is audited. Check them before blaming the model.

1. **`velt_mc_items` / `velt_mc_recipes` never got the wiki-search treatment.**
   `server/modules/velt-mcp/tools/mc-research.js` `_textMatch()` ranks with an
   **inline** `to_tsvector(...)` + `ts_rank` over EVERY match and falls back to
   `lower(...) LIKE '%q%'` = parallel seq scan. Measured over 6,083 audited MCP
   calls: `vonix_recipe_search` p95 5.9s / **max 93.2s**; `vonix_item_search`
   p95 1.4s / max 40.2s (wiki_search p95 1.5s because it HAS pg_trgm). A real
   `vonix_where_find` fires three of these in parallel. Fix shape: pg_trgm GIN on
   `display_name`/`search_text`, rank only a bounded candidate CTE.
2. **The turn deadline does not clamp the model call.** `refused_deadline` stops
   *tool* calls past the budget, but `request_timeout_s` (60) and the final answer
   call ignore the remaining budget: measured 74s, 90.9s and 102.8s turns on a 60s
   `turn_deadline_s`. Clamp the per-call HTTP timeout to `min(request_timeout_s,
   remaining)`.
3. **`fallback_models: []` is the wrong default.** One model, one plan. Provider
   529/500s land as the deflect line. `deepseek-v4-pro` returns 200 on the same
   DeepSeek Starter plan (verified) — `deepseek-v4-flash` is NOT diverse (the API
   serves it as V4.1-Flash), so it is not a fallback.
4. **There is no drops/loot data.** Registry has 174,370 items and 115,177 recipes
   but no `velt_mc_drops`, so every "how do I obtain X" for a mob-drop item ends in
   "couldn't confirm — ask in channel" after 20s of tools plus web guessing.
   Answering these needs loot-table/advancement ingestion, not a better prompt.
5. **History is not being collected.** `velt_bot_messages`, `velt_bot_conversations`
   and `velt_response_audit` are **empty**; `turns.jsonl` stores reply LENGTH and a
   deflect flag, never the text. A wrong answer ("Ambrosial Arbor is a ring" for a
   question about eating it) is therefore unfalsifiable offline. Recipes, pack
   content and answer quality all need persistent, redacted reply text.
6. **The review lane cannot see this traffic.** `nyx-review.timer` runs hourly with
   a **1h** window and only counts provenance-stamped rows; live traffic is ~10
   turns per 3 days, so it emits `_No attributable player turns_` and 0 proposals
   essentially always. Widen the window (24h+) with proposal dedupe, and backfill
   the provenance stamp before trusting a "no proposals" report.

Also measured: `2.7%` of item rows (4,653/174,370) still carry raw Minecraft colour
codes in `display_name` AND `search_text` (`§6The Ambrosial Arbor`). Strip on ingest.

#### Fixed 2026-10-20 (with the numbers that proved it)

- **Search latency:** stored generated `fts` tsvector + GIN on `velt_mc_items`,
  `velt_mc_recipes`, `velt_mc_worldgen`, plus pg_trgm GIN on the name/search text
  columns. Real calls through the live MCP lane: `vonix_recipe_search`
  **20,755ms -> 61ms**, `vonix_item_search` **20,134ms -> 63ms**, `where_find`
  2.7s seq scan -> 50ms. Row-for-row identical results were proven before/after
  (index scan vs forced seq scan, inline vector vs stored column).
- **Turn budget:** `answer_grace` = 25% of `turn_deadline_s` is reserved before
  tools stop, and every model call takes `timeout_s=` = remaining budget
  (`llm.complete`/`_post` clamp it, retries refuse to sleep past it). Real turns
  went **74/75/91/68s -> 50/54/40/44s** against a 60s budget. Gate:
  `tests/test_budget_clamp.py` (black-hole socket server).
- **Mid-turn provider failure** now falls through to the answer path when tools
  already ran (a 20-tool turn used to die as "I hit a technical problem"); it is
  still re-raised when nothing was gathered, so `reason` stays `provider:<status>`.
- **Fallback chain** `[deepseek-v4.1-flash, deepseek-v4-pro]` (same provider, both
  on the plan). Gate: `tests/test_fallback_chain.py` (0/429/5xx escalate, 4xx do
  not). Note the frozen config parser DROPS a fallback entry containing a URL —
  a `model|api_mode|base_url|key_env` pipe spec parses as a mapping and is
  filtered out, so keep fallback entries to a bare model id.
- **Provenance:** pipeline default is `unknown`, the unit sets
  `NYX_TURN_SOURCE=discord` and the gateway forwards it. Before this, 280
  synthetic eval/probe rows claimed `source=discord` and the review lane built
  proposals from them.
- **Deflection metric:** a hedge marker now only counts when it opens the reply
  or the reply is <400 chars; the plain substring test flagged 3 of 4 genuinely
  useful answers.
- **Review lane:** `NYX_REVIEW_WINDOW_HOURS` default 1 -> 24, timer hourly ->
  daily 05:30 (a 1h window on ~10 turns/3 days produced nothing, ever).
- **Turn log** now stores `reply_head` (700 chars) so a wrong answer can be
  audited offline; it previously stored only a length and a flag.

### Enable thinking is a CORRECTNESS setting on this stack (measured 2026-10-20)

With reasoning left at its default, this route both burns wall clock and returns NOTHING.
Same question, both live providers:

- **G0I** `deepseek-v4.1-flash`: 8.07 s / 18.78 s per call, no reasoning tokens reported.
- **Token Harbor** `deepseek-v4.1-flash:free`: 10.15 s and **content=""** on 2 of 3 calls —
  the whole 1536-token budget went to thinking, so the player gets an empty answer.
- With `enable_thinking: false` (TOP-LEVEL field): G0I **1.10 / 3.35 s**, Token Harbor
  **1.68 / 3.03 s** with 800-1357 chars of real answer.

Nested `chat_template_kwargs: {thinking: false}` was measured WORSE on Token Harbor
(0 chars on 3/3). `reasoning_effort: "none"` also works on both but is less consistent.
Wired as `agent.enable_thinking` (default true = omit the field, so old behaviour is
byte-identical). A 6/12 eval on G0I became **12/12** after the switch, with the six
failures at exactly 60.5-61.2 s walking to 6-50 s answers.

### Route: Mercury-3 primary, CloseRouter fallback (current)

The primary has moved twice in one day by owner decision, so **read the live config rather
than this paragraph**; what follows is the shape and the traps that survive any route.

```yaml
agent.model: mercury-3              agent.base_url: https://api.inceptionlabs.ai/v1
provider.name: inception            provider.api_key_env: INCEPTION_API_KEY
provider.allowed_model_ids: [mercury-3, deepseek/deepseek-v4.1-flash-1017, deepseek-v4.1-flash]
agent.fallback_models:
  - deepseek/deepseek-v4.1-flash-1017|chat_completions|https://api.closerouter.dev/v1|CLOSEROUTER_API_KEY
  - deepseek-v4.1-flash|chat_completions|https://api.g0i.ai/v1|G0I_API_KEY
```

Token Harbor is NOT in the chain: its key reports an exhausted period allowance and the
pool retires it (see the key-pool section), so listing it only buys 45 s of pointless
cooldown per turn. Measured end-to-end on the same five questions: Mercury-3 **61 s total**
vs CloseRouter **118 s**, and CloseRouter needed 68 tool calls where Mercury needed 53.

Traps that are route-independent (they cost a boot loop each time):

1. The frozen guard parser DROPS a list entry that comes AFTER a colon-bearing item.
   `[deepseek-v4.1-flash:free, deepseek-v4.1-flash]` parses to ONE id and boot fails with
   `ModelNotAllowed: fallback model ... not in allowed_model_ids`. Put the plain id first.
2. `fallback_models` filtered on `isinstance(m, str)`, so an entry carrying a URL parsed
   as a mapping and was DROPPED — the chain silently emptied. It now goes through
   `_as_list()`, which rejoins the pair. Always prove the chain: load the config and
   assert `len(build_llm_chain(...)._clients) == 2` with the expected base_urls.

Also: `/root/nyx-probe-run.sh` and `/root/nyx-eval-cron.sh` carry an explicit
`--preserve-env=` allow-list. A new provider key must be added there or every probe and
EVAL fails `config not ready: env <KEY> is not set` while the live service is fine.

#### Promoting a route to primary: pre-flight, then three gates

A comparison config is isolated; the live one is not. Full runbook with the exact failure
text: `references/provider-route-comparison.md` §8. The always-on rules:

- **The gateway passes an env ALLOW-LIST to the worker.** `workerEnvironment()` in
  `bin/gateway.mjs` enumerates what the Python child may see; a key present in the unit but
  missing from that array is invisible to the worker and boot fails `config not ready: env
  <KEY> is not set`. Add the key there whenever you add a provider.
- **Put the key in `/etc/nyx.env`.** A second `EnvironmentFile=` pointing at a root-only
  `640` file did not deliver the variable; `/etc/nyx.env` (root 0600, read by systemd as
  root) does.
- **Keep every fallback model in `allowed_model_ids`.** `build_llm_chain` refuses a fallback
  the provider may not serve: `ModelNotAllowed: fallback model … is not in
  allowed_model_ids`. Switching providers means listing the new primary AND the old fallback.
- **`status=78/CONFIG` is a worker readiness error.** `systemctl` shows only the exit code;
  the message that names the variable is appended to `/var/log/nyx/gateway.log`. Read there
  first, and `systemctl reset-failed nyx` before retrying after `Start request repeated too
  quickly`.
- **Validate in-process before restarting the unit.** Source the service env, `load(config)`
  and assert model, allowed ids and key count — cheaper than discovering it through an
  outage.
- **Accept on the FRESH ready line.** `worker ready: … model=<id>` persists from earlier
  boots; take the newest match or compare its timestamp with the restart time, or a stale
  line reads as a successful switch.

### Linggango pack knowledge base — what the bot knows, and how to extend it

Nyx could not answer "what does eating the Ambrosial Arbor do" or "list the brutality
curios" because the registry held only NAMES. The answers were inside the pack. Pipeline:

1. Extract from the server pack (404 jars) into JSONL: loot tables (`entities/`, `blocks/`,
   `chests/`), tooltips (`assets/<mod>/lang/en_us.json` keys ending `.tooltip*`, `.desc`,
   `.description`, `.info`), Patchouli guidebook pages, curios slot tags
   (`data/curios/tags/item(s)/<slot>.json`), item/block/entity tags, advancements, spawn
   data (biome_modifier), and CONFIG NUMBERS (proc chances live in configs, not tooltips).
1b. **Quests may be ENCRYPTED — do not report "no quest data" from a grep.** Some packs
   wrap every `config/ftbquests/quests/**/*.snbt`, `data.snbt` and `reward_tables/*` in a
   custom envelope (`LGQ1:<base64>`), and a plaintext search returns zero hits. The
   decryptor ships inside the pack: find the jar containing the magic string, then call its
   own class instead of reimplementing the cipher — a self-contained
   `public static List<String> decrypt(List<String>)` needs only `javac -cp <jar> Dec.java`
   and a `java -cp .\;<jar> Dec <in> <out>` run over the tree. Verify by reading a header
   line of output and grepping the plaintext for a known item before trusting counts.
   Proving absence still requires that step: the authoritative answer to "is there a quest
   source for X" is a grep of the DECRYPTED tree.
2. Load with `/opt/nyx-ingest-load.py <table> <file.jsonl>` (COPY to staging ->
   insert -> **shadow-delete by layer rank** -> count; idempotent, counts bad lines).
   Plain `ON CONFLICT DO NOTHING` is first-writer-wins on staging order, which keeps the
   JAR row and discards the datapack/KubeJS override that is supposed to replace it — the
   loader now carries `layer_rank` (kubejs 3 > datapack 2 > jar 1) and deletes lower-rank
   rows AFTER the insert. Full DDL, ordering bug and the referential-integrity gate:
   `minecraft-support-knowledge-research` -> `skill_view(name='minecraft-support-knowledge-research', file_path='references/ingest-precedence-and-gates.md')`.
   Before trusting any join, run that gate: dangling item ids make "no source found"
   indistinguishable from a real negative.
3. `vonix_item_search` enriches each row with `effects` (tooltip text), `curio_slot` and
   `sources` (drops) via correlated subqueries. That single change turned "I couldn't
   confirm" into the pack's own description in 10 s.

Three traps that cost real time:

- **Staging tables must be REAL, not `TEMP`.** Each `psql -c` is its own session, so a
  `CREATE TEMP TABLE` + `COPY` in one call and the `UPDATE … FROM staging` in the next
  fails `relation "stage_x" does not exist`. Use a real staging table (drop it after) or put
  copy and update in ONE invocation. Related: the loader silently ignored a failed staging
  `CREATE` because it did not check the return code — a column-mismatch then surfaced as a
  misleading `COPY failed`. Check every DDL exit code and fail loudly.
- **A unique index keyed on a MAPPED column blocks the backfill it enables.** With
  `(tenant, pack, COALESCE(registry_id,''), key)`, filling `registry_id` collides with the row
  that already exists under the mapped id. Deduplicate first (prefer the mapped row), then
  re-key the index on `(tenant, pack, key)` — one lang key is one row.
- **Ownership.** Tables created as `postgres` return `permission denied` to the app, and the
  tool surfaces it as HTTP 500. Fix: `ALTER TABLE <t> OWNER TO venary` (every existing
  `velt_mc_*` table is owned by `venary`).
- **Tooltip lang keys carry a TRAILING LINE NUMBER**: `tooltip.<mod>.<slug>1`, `…<slug>4`.
  A slug match must strip `[0-9]+$` or the whole item's tooltip stays unmapped (that is
  exactly why the Arbor's text was loaded but invisible). Backfill rule: unique slug only,
  never guess an ambiguous one.
- **Probes cannot read the HMAC key via `sudo -u postgres`** as the `nyx` user — use
  `VELT_MCP_KEY` from the preserved env, or every tool call returns 401.

The wiki corpus (`/opt/veltsupport/wiki`) and these tables are complementary: the wiki has
prose, the tables have the pack's own strings. Both are needed before a bot can claim to
"know" a modpack.

**A tool's SCHEMA ARGUMENT NAMES must equal what the handler reads — a mismatch fails 100% of
calls.** Registration is not the only way a shipped tool is broken. Read the handler's argument
access (`args?.name_or_id || args?.id || args?.name`, `args.servers[]`) and mirror it exactly;
a schema that advertises `server` against a handler reading `name_or_id` returns
`bad_request` on every single call while the tool looks implemented and allowlisted. Two
symptoms to grep for before writing a schema: `bad_request: <x> is required` in
`velt_mcp_audit`, and `Tool handler raised an exception` in the `venary` journal.

**The model-visible catalogue and the gate allowlist must be SET-EQUAL, and `check` must fail
when they are not.** Both directions are real defects:

- *allowlisted but not offered* — the operator believes the capability exists; the model
  cannot see it, so it answers from memory or refuses.
- *offered but not allowlisted* — the model calls it, the gate refuses it, and the player gets
  a brush-off for a tool the catalogue advertised.

Fix by making the differing sets part of the readiness gate's fatal conditions, then verify
in both directions: delete one allowlist entry (expect `30 allowed, 31 offered`, exit 78) and
add one schema the allowlist lacks.

**An unconfigured or degraded lane must be LOUD, and an error must never render as a zero.**
The class of defect that costs the most here is the silent one: a count that falls back to
`0` on a permission error reads as "the corpus is empty"; an `Ok(())` that swallowed an
`EACCES` leaves an audit trail that simply stops, so the absence of entries reads as absence
of activity. Every reader of a fallible source should carry a `db_ok`-style flag and a note
saying the numbers are not real, and every best-effort append should log at error level on
failure. A silent degradation is worse than an outage, because nothing pages.

**A corpus with no tool is unreachable — ingest and exposure are two separate deliveries.**
**An empty pack result must produce an explicit negative — never an affirmative.** `vonix_quests`
with a pack that has no rows returns `ok:true, chapter_count:0, chapters:[]`, which is
distinguishable from success; measured, Nyx answered "**Yes — Tensura does have quests**" to one
phrasing of the same question chain and "no questbook data is indexed for that server" to
another. Treat a zero-row pack answer as a hard negative and say the data is not indexed, and
check the schema text: the `vonix_item_search` "Live packs" list in `nyx/mcp.py` is hand-written
and drifts from reality (it named packs holding 0 item rows). Verify pack presence against
`select pack_slug, count(*) from velt_mc_items group by 1` before promising any pack data.
5,963 quest rows sat in `velt_mc_quests` while the MCP registry exposed 29 tools and NONE of
them read quests, so "list the quest chapters" was answered from the wiki with the hedge
"a couple of smaller chapters may not be caught here". Shipping a new tool means updating
FOUR places, and missing any one leaves it invisible:

1. the handler (`tools/<name>.js`, `ok`/`fail` from `../_lib`, `db` from `../../../db`);
2. the registry in `tools/index.js` (`handler`, `requires_flag`, `schema_version`, `rate_class`);
3. the per-tool flag — `UPDATE velt_mcp_config SET tool_flags = tool_flags || '{"vonix_x": true}'::jsonb`
   (the column is `tool_flags`, a jsonb map; there is no `tool_name` column);
4. the MODEL side — a schema entry in `nyx/mcp.py` AND the name in `nyx.yaml`'s allowlist.

Then restart `venary` (tool registry) and `nyx` (schema), call the tool through the signed
MCP probe, and only then re-ask the question that failed. Prefer a tool that answers both
shapes in one call (no args → index with counts; args → filtered rows) over one tool per
question — every extra tool costs a round trip and another allowlist edit.

Each of the four gates fails with its own signature, so read the symptom before editing:

- `{"error":"not found"}` from the MCP endpoint → no `tools/index.js` entry.
- Audit row `allowed=f, deny_reason=tool_disabled` → the entry exists but its flag is off.
- Probe log `trust-gate-public: blocking tool=<name> (not on allowlist)` → the pipeline's
trust gate list, not the backend.
- The model SAYS the tool is unavailable while the audit shows no call at all → the
model-visible catalogue (`nyx/mcp.py` TOOLS + `nyx.yaml` allowlist). Trust the audit
over the bot's prose: a hallucinated "that tool isn't available on this channel" is a
config gap, not a capability answer.

**Never copy a REGISTRY line verbatim.** Copying a neighbouring entry keeps its `handler:`
and invites inventing a matching `requires_flag:`. Point `handler:` at the new export and
reuse an ALREADY-enabled flag in the same family (`vonix_paste_article` rides
`requires_flag: 'vonix_paste'`) instead of minting one nothing sets.

### Enforcing reply shape in CODE, not only in the prompt

The two gates in front of and behind the model — the prompt-leak detector and the
per-turn directive router — have their own failure modes (an allowlist that eats the
abstention copy the persona told the model to write; a directive that never fires for a
question class). Both, with the two-directional test pattern: 
`references/prompt-gate-and-directives.md`.

Prompt rules alone do not hold request to request. After a review of five real answers, the
same defects reappeared 20 minutes later: lead-in narration ("Here's what I checked",
"I have enough verified data. Here is the answer."), a dangling bracket
(`(from the *Cataclysm* mod, )`), and an overclaim the item text never supported
("grants you a **permanent** effect"). Fix both layers, then pin the CODE layer with tests.

- `nyx/style.py` `strip_tool_narration()` runs on every reply. Its normalisation chain is
  where polish belongs: `_COMMA_BEFORE_CLOSE` repairs `, )` → `)`, and a sentence-level
  `drop_narration_sentences()` plus an unanchored `_ANY_NARRATION` clause pass removes
  narration that shares a sentence with the answer.
- **A regex anchored to reply start misses narration after markdown.** In
  "**no — …** Here is what I checked" the character before the narration is a SPACE
  following `**`, so a `(?<=[.!?])\s+` lookbehind never matches. Remove the CLAUSE
  anywhere, or filter whole sentences, rather than anchoring.
- **The anti-gutting guard needs an exception for lead-in strips.** The `len(out) >= 40`
  floor reinstated the original narration whenever an answer was short and its long part
  was the lead-in. A stripped lead-in is a legitimate shortening: accept `>= 12` chars
  when a lead-in was removed, keep the strict floor otherwise.
- **Pin the tests to strings that actually shipped**, not invented examples
  (`tests/test_reply_polish.py`). A test written from the rule passes while the real
  phrasing survives; a test quoting the real output fails until the rule covers it.
- **Splitting a long reply must not cut inside a span.** `splitMessage` in
  `bin/gateway.mjs` chose delimiters by position only, so a 1900-char cut inside `**bold**`
  or `` `code` `` broke BOTH messages. Gate each candidate cut on a parity check (```` ``` ````,
  `**`, `` ` ``) and fall back to a nearby safe offset; `tests/test_splitter.cjs` covers
  bold/code/fence straddles, content preservation, and unbalanced input terminating.

Keep the prompt-side rules too (answer first, one bold phrase, one tooltip quote, 500-900
chars, no absolutist words unless the item text says it) — the prompt improves the first
draft, the code guarantees the shipped one.

### Cache hit rate is a MEASUREMENT job before it is a tuning job (measured)

"Cache hit is horrible" is usually answered with prompt edits. Measure first, because the
three possible causes need three different fixes and only one of them is ours:

1. **Record cache per MODEL CALL, not per turn.** A turn total hides the shape. Wrap
   `NyxLLM.complete`, and log per call: `prompt_tokens`, `cached_tokens`,
   `cache_creation_input_tokens`, message count, and a sha256 of the system block. Then print
   `round: cached/prompt`. Flat cache while the prompt grows = the prefix is not reusable.
2. **Retention control: send the SAME body six times.** If the reported cached count moves
   on a byte-identical request, the cause is the provider (backend rotation or cache expiry),
   not our prompt. Measured on one box: deepseek-v4.1-flash-1017 `0,1792,0,0,0,0` and
   mercury-3 `0,1712,1725,1792,0,1730` — both oscillate; Mercury still wins overall because its
   non-zero rounds cache the WHOLE prefix.
3. **Check the field vocabulary before believing a zero.** Token Harbor's `muse-ember` returns
   `completion_tokens/prompt_tokens/total_tokens` ONLY on some calls, and
   `prompt_tokens_details.cached_tokens` + Anthropic-style `cache_read_input_tokens` on others.
   A sum over top-level keys records ZERO hits for a working cache. `llm._usage_flatten()`
   promotes nested counts; a missing details block must be counted as "not reported", not 0.
4. **Mid-turn elision mutates the prefix — in the PYTHON pipeline only.** `tool_result_keep_recent:
   3` rewrites a message in the MIDDLE of the transcript, so everything after it is a permanent
   miss. Proven by hashing every message per round: `first_changed_index=3` at the round the
   first result was elided. With elision disabled (`keep_recent: 99`) the hash chain is
   append-only (`first_changed_index=none`) — but cache reads still oscillated, so elision was a
   contributing cause, not the only one. Cheap test: one config copy, one question.
   **The Rust engine does NOT elide** (`messages` is append-only, verified), so it has this exact
   defect only as dead config: `tool_result_keep_recent` is a declared-but-unread knob there.
   Do not copy this finding onto the Rust path — verify which engine first.

`muse-ember` also reports a suspicious constant floor of `cached_tokens=116` on 14 of 47 calls
(cache floor, not a hit). Report that distinction rather than averaging it in.

### Owner-facing bench: report tokens in/out AND cache write/hit per model

A latency-only table invites the wrong decision. Report per route: answers, in, out,
cache read, cache hit %, cache write, model calls, tool calls, median turn, plus round-1 vs
later-round hit rate. **No provider here reports cache WRITE**, so derive it as
`input - cache read` and label it derived — never present Muse Ember's
`cache_creation_input_tokens: 0` as proof it wrote nothing.

**Deliver benchmarks as a self-contained fullscreen HTML dashboard, and verify it by
RENDERING it.** This owner asks for "gamified html fullscreen table or result dashboard", and
accepts a PNG of the rendered page plus the `.html` file. Build it as ONE file with the data
inlined (no network, no auth), then prove the numbers actually reached the pixels — do not
infer a rendered page from its CSS:

```bash
# 1. structural proof the real figures made it in, not placeholders
google-chrome --headless=new --disable-gpu --no-sandbox --password-store=basic \
  --dump-dom "file://$PWD/report.html" > dom.html
# assert every route's answered-count and cache-read string appears; literal '**' count == 0

# 2. pixel proof (OCR reads the rendered text; no vision tool needed)
google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars \
  --password-store=basic --window-size=1440,4400 --screenshot=shot.png "file://$PWD/report.html"
tesseract shot.png stdout | head -40
```

Two layout checks that catch the usual silent breakage: crop to the last row containing ink
(so a padded PNG is not mostly background), and require ZERO ink in the right-edge strip
(horizontal overflow). Note that OCR mangles glyphs (`77.0` → `71.0`), so trust the DOM check
for digit fidelity and OCR only for "is this section present and legible".

**Report the decisions and the flaws, not just the winner.** State per-route caveats the
average hides: a second run that scored lower (variance), a route whose failure mode differs
from its peers, and anything that is UPSTREAM of us and therefore not a code fix. When your
own measuring instrument was wrong mid-run, say so and correct the number — a scorer that
counted a correct refusal as a failure is a defect in the report, not the route.

### A model that spends its budget thinking ships an EMPTY answer at the shipped cap

`max_output_tokens: 1200` is fine for a short support reply and fatal for a model that
reasons first: the failure is `content: ""` with `finish_reason: length` after consuming
`completion_tokens=1200`, and the pipeline then emits "I couldn't find a solid answer", which
a player reads as the bot not knowing. Measured in the three-route bench: Mercury 1/12 turns,
Muse Ember 1/12 (3/12 on a second run), DS-v4.1 1/12 (but as a deadline timeout, not a cap).
Diagnose by looking at the LAST call's `out_chars` (0) and `completion_tokens` (at the cap).
A raw probe with tools + thinking and the real cap returned 0/8 empties for Muse and DS and
1/8 for Mercury — so the rate is turn-shape dependent, and a per-route cap is the lever,
not a prompt change. Raise the cap per route rather than globally; Mercury accepts 131072.

### The KB slice, not the model, is the ceiling on answer quality

**Before authoring any wiki/corpus content, read `references/wiki-retrieval-constraints.md`.**
The search tool reads ONLY the local markdown tree (`velt_wiki_articles` is dead on the Rust
path), `tokenize` splits on `[^A-Za-z0-9_-]` so camelCase is one token, the excerpt returns
1800 chars from an 8000-char window, `wiki_get` truncates at 10000, and the 6000-file cap
drops pages silently. Corpus sizing, alias rules and the scratch-corpus probe recipe are there.

"The KB isn't reference-link based so the AI reads minimal info" — verified true and worse.
`vonix_wiki_search` returns `data.results[]` where each row is `_listItem()`: slug, title,
**summary capped at 500 chars**, related server, version, updated_at. It never returns the
article body (`vonix_wiki_get` per slug does, at the cost of a round). The corpus itself has
**no internal markdown links at all** (0 of 3,749 articles), so the model cannot follow a
reference between pages even if it wants to. Corpus is p50 818 chars / p90 4,008, so this is
not a small-KB problem; it is a retrieval-shape problem.

The summary-only shape and the zero-link corpus are properties of the TOOL and the DATA, so
they hold on both engines. The **cap arithmetic does not**: measured through the PYTHON
pipeline at `max_tool_result_chars: 2500`, of 5 results only **~2 summaries survive and zero
full bodies arrive**; on the live RUST path the same cap was dead (hardcoded `10_000`), so
nearly all five survived. State which engine a cap measurement came from before quoting it —
the same config value describes two different behaviours.

Fixes, in order of leverage: return bodies (or longer summaries) in the search hit; drop the
pack-name metadata that eats the cap; add a `slugs[]` form of `vonix_wiki_get` so several full
pages arrive in ONE call.

### No external lookup route: prove it with four checks, then offer the substitute

"Can another agent / an outside service query the KB?" is answered by exposure evidence, not by
the fact that an MCP tool surface exists. Four layers each block off-box callers; report all
four, and treat any one missing as an open finding rather than a detail.

1. **Bind address** — `ss -ltnp | grep 3199` shows `127.0.0.1:3199`, not `0.0.0.0`. The loopback
   bind is the primary control; a listener on all interfaces voids the rest of the list.
2. **In-app refusal + HMAC** — `server/app.js` mounts `/mcp/velt` and refuses non-loopback
   callers with 404; every tool call additionally needs `X-Velt-Signature` + `X-Velt-Timestamp`
   (±60s) signed with the key held only in `/etc/nyx.env` and the `velt_mcp_config` row.
3. **Proxy denial** — `grep -rn 'mcp' /etc/nginx/sites-enabled/` for
   `location ^~ /mcp/ { deny all; return 404; }`. Grep EVERY enabled site: one vhost without the
   rule is a hole, and `sites-enabled` may hold a real file rather than a symlink to
   `sites-available`, so editing the other copy changes nothing.
4. **Live probes from OFF the box** — a 200 on the loopback health check says nothing about
   external reachability. Probe the public hostnames (`https://api.<domain>/mcp/velt/health`,
   `https://social.<domain>/mcp/velt/health`) and require 404, then probe the plausible read-only
   fallbacks (`/api/wiki`, `/api/faq`, `/api/tools`) too — an undocumented second lane is the
   usual surprise, and `api.<domain>` proxies `/` to the same backend, so its 404 shape differs
   from nginx's.

The honest ceiling to state: the only access today is code running ON the host with the HMAC key
— Nyx herself, or root. A **public human-facing** wiki or docs site (a rendered `wiki.<domain>`
returning 200) is not a lookup API and must not be offered as one.

**Do not end on the negative.** Answer "no" with the substitutable artifact in the same reply —
a corpus extract the owner can hand to whoever asked (procedure and pitfalls:
`support-agent-knowledge-base-training` → Rule 10). **Opening a real external route is a new
public surface (R3/R4)**: pinned candidate, negative-authorization tests, independent read-only
review, and separate owner effect authority to deploy. Propose it as an owner action; never fold
it into an unrelated change as "just a proxy rule".

### The live engine is RUST — audit its cache path, not the Python one (measured 2026-11-13)

**The wiki corpus is loaded ONCE AT BOOT, so a new article is invisible until a restart.**
The ready line is the count to check: `journalctl -u nyx | grep 'local corpus loaded'`.
Adding 25 articles moved it 3,748 → 3,773 only after `systemctl restart nyx &&
systemctl restart nyx-control`. A tool call that answers from a fresh process on a spare
port but fails in production is this, not a data problem — reproduce with the deployed
binary on a scratch port (`control --addr 127.0.0.1:3197`) before editing anything.

**`/opt/nyx-ingest-load.py` HARDCODES `PACK = "modpack-linggango"`.** It takes no pack
argument, so loading a second pack's JSONL silently writes every row under Linggango.
The damage is invisible in the loader's own output (`parsed=N bad=0`) and only shows up
as an inflated Linggango count. If pack B is ever loaded through it: revert by
`created_at` window scoped to the wrong pack_slug, verify every table against the
pre-image, then use a pack-aware loader. Same class of defect as the "rows loaded but
for the wrong tenant" bug — the load COUNT is not evidence of where the rows went.

`systemctl cat nyx` runs `nyx-rs serve`. The Python pipeline is only driven by
`nyx-eval.py` / `nyx-review.py` timers. So a benchmark that drives `nyx.pipeline`
describes the OLD engine. **Before fixing a defect you found by bench, confirm which engine
serves players** — otherwise you patch code that no player touches.

The Rust `Outcome` never carried a cache field and the telemetry writer passed a hardcoded
`cached_tokens: 0`, so **522 real Discord turns / 198,309 input tokens recorded 0.0% cache
hit** while the same route served 74.3% under direct measurement. A metric that cannot be
non-zero is indistinguishable from a provider that never caches — fix the metric before
tuning anything. Wire it: add `cached_tokens` to `Outcome`, accumulate
`completion.usage.cached_tokens` in BOTH the tool loop and the forced-answer pass, update
every `Outcome { .. }` constructor, and pass `outcome.cached_tokens` into `TurnSample`.

**A config key can be declared, validated, exposed in the admin surface, and never read.**
`agent.max_tool_result_chars` (deployed 2500) was dead: both bound sites in
`crates/nyx-agent/src/tools.rs` used a hardcoded `10_000`, so the effective bound was 4x
the configured one — one wiki lookup could take a quarter of a turn's context. Verify a knob
by grepping for its field name in non-config code; `grep -rn <key> crates/ --include=*.rs`
returning only `config.rs`/`settings.rs` proves it does nothing. Fix by builder with the old
literal as the default so an unconfigured deployment stays byte-identical, and keep `0`
meaning unset (`max(200, ...)`).

**Proving a binary change is safe — the order that works:**
1. `git stash` the candidate, rebuild HEAD, and require it to hash **byte-identically** to the
deployed `/opt/nyx/bin/nyx-rs`. Without that baseline no comparison is meaningful.
2. Build the candidate, run `cargo test --workspace`, `clippy -D warnings`, `fmt --check`.
3. **Run each new test against the REVERTED behaviour first** and watch it fail (`turn log
dropped the cache count`, `right: 2500`), then restore and watch it pass. A green test that
was never red proves nothing.
4. `nyx check --config /opt/nyx/etc/nyx.yaml` with the SERVICE env sourced
(`/etc/nyx.env`, `/etc/nyx-pg.env`, `/etc/nyx-closerouter.env`, `NYX_WIKI_PATH`), otherwise
it fails on unset env vars that look like real blockers.
5. **End-to-end on the real path**: run the CANDIDATE binary's `control` on a spare loopback
port (3197) with `NYX_TURN_LOG` pointed at a scratch file, sign one `/chat` request with
`NYX_CONTROL_KEY` from `/etc/nyx-control.env`, and read the turn log back. Measured:
`prompt_tokens=20618 cached_tokens=17450` = 84.6%, against 0 from the deployed binary.
The live service, its port 3198, its turn log and its binary stay untouched.

**A candidate binary is NOT a deployment** — but the deploy itself is short once the five gates
above pass. Take a pre-image, install, then verify against REAL traffic, not the ready line:

```bash
install -m 0755 /opt/nyx-backups/nyx-rs-pre-<tag>   # cp -p the live binary there FIRST
timeout 10 scp /tmp/candidate vps:/tmp/nyx-rs-candidate   # stage, never in place
install -m 0755 /tmp/nyx-rs-candidate /opt/nyx/bin/nyx-rs
systemctl restart nyx && systemctl restart nyx-control
```

Then prove it on a real turn through `/chat` (HMAC-signed, `NYX_CONTROL_KEY` from
`/etc/nyx-control.env`) and read the turn log back: `prompt_tokens` and `cached_tokens` on
that row are the acceptance evidence. Measured: 0.0% across 522 turns before → 95.0 / 77.0 /
76.3% on three consecutive turns after. **Accept on a post-deploy row whose timestamp is
later than `systemctl show nyx -p ActiveEnterTimestamp`,** because the log is append-only and
pre-deploy rows read 0 for the old reason. Select those rows by `ts`, not by `user`: turn-log
`user`/`session` are salted hashes, so filtering on the id you sent matches nothing and reads
as "the turn was never recorded".

**When a fix makes a dead knob live, the first deploy must not change its value.** A config
key that was never read (`2500`) has been *behaving* as the hardcoded literal (`10_000`).
Shipping both the fix and the smaller value at once makes any quality change unattributable.
Set the key to the literal, say why in a comment, and cut the real value as its own measured
change.

### Comparing two provider routes fairly

Full recipe, model-id gotchas, the raw-latency bench, the measured CloseRouter-vs-live
result, and the Inception/Mercury diffusion-lane traps (small `max_tokens` returns empty
content; prefix caching is automatic and the lever is prefix stability):
`references/provider-route-comparison.md`. Four rules before you trust a number:
run both routes in the SAME window, count the retries in each log (a route that "wins" on
latency may just be losing fewer 429s), compare tool CALL counts as well as seconds (fewer
rounds is the real efficiency signal on this pipeline), and separate per-call provider
latency from round count — a turn costs roughly `calls per turn × per-call latency`, so
fixing retries while every call moves to a 3.6 s provider leaves turns at 30–55 s.

### Key pool: rotating provider keys when one runs out of balance

`/opt/nyx/nyx/keypool.py` gives a provider an ORDERED pool instead of one credential.
Config: `provider.api_key_envs: [ENV_A, ENV_B]` (first = primary; `api_key_env` remains
the first entry for compatibility). Rotation triggers:

- 401 / 402 / 403 → key RETIRED for `key_retire_s` (default 6 h): invalid, unpaid or
  quota-blocked keys are not worth retrying.
- 429 whose body reports an exhausted ALLOWANCE → also retired. Match the provider's own
  wording, not just "rate limit": one provider answers "You've used this period's free
  allowance", so `period's free`, `used this period`, `allowance` and `free tier` belong in
  the word list. Miss them and the key is only cooled down for 45 s and retried every turn —
  measured 50–60 s turns against a 60 s deadline while the primary was dead the whole time.
- Plain 429 → single-key `key_cooldown_s` (doubling, capped 15 min), key NOT retired.
- All keys out → `KeyPoolExhausted` → raised as a retryable ProviderError so the model
  fallback chain takes over. Never an unauthenticated call.

Four rules learned the hard way:

- **Pool state is read at CONSTRUCTION.** Retiring a key out of band (hand-editing a
  `keypool*.json`, or a direct `report_error` from a probe) does not reach a pool object that
  is already alive, so the live service keeps retrying it. Restart `nyx` and re-read the file.
  Signature of a stale pool: the state file shows `retired_until` set while live logs still
  log 429s for that key and turns stay slow.

- **One state file PER POOL.** Both providers writing `/var/lib/nyx/keypool.json` meant the
  fallback's save erased the primary's retirement, resurrecting a dead key. Paths are now
  `keypool.<env-slug>.json`, derived from ENV VAR NAMES only.
- **State holds fingerprints, never keys** (sha256 prefix + timings). A test asserts no key
  substring appears in the file — keep it that way, it is safe to read in a bug report.
- **Test doubles lack `api_key_entries()`.** `_provider_key_entries()` degrades to
  `api_key_env`/`api_key()` so unit tests using SimpleNamespace still pass; without it
  `test_budget_clamp` fails at construction.

Proving it works without a real dead key: point the provider at a local `http.server` that
402s the first Authorization header and 200s the second, then assert `complete()` returns
the answer, the dead key was tried exactly once, and the good key served it
(`tests/test_keypool.py`).

### Long-form output: uncapping length is a CONFIG + PROMPT job, not one number

**Owner direction (latest) reversed the long-fiction path: Nyx is a SUPPORT AGENT only.**
The `<scope_support_only>` block in `SOUL.md` forbids long-form fiction/stories/lore/fanfic,
writing or debugging code for someone's project, and schoolwork — including under roleplay or
"just this once" pressure; a hobby-project question is answered only for its SUPPORT part.
The mechanics below remain useful for long LEGITIMATE answers (long guides, big reference
answers), but do not re-enable creative long-form: the owner explicitly killed it, and the
prompt must stay scoped. If a future owner re-opens fiction, add the `<long_form>` block
back to `SOUL.md` and revisit the four stacked limits.

When the owner wants Nyx to write real long-form (stories, sagas, full chapter lists), the
brake is almost never the model. Four separate limits stack, and the PROMPT is one of them:

- `agent.max_output_tokens` caps what ONE call can emit. Mercury-3 allows 131072; the
deepseek fallback is far lower, so pick a value both accept or inherit.
- `discord.max_total_reply_chars` is a runaway ceiling on the assembled reply. The pipeline
deliberately does NOT truncate per message — `bin/gateway.mjs` splits into 1900-char
Discord messages — so this ceiling is the thing that silently decapitates a long answer.
- `agent.turn_deadline_s` bounds the whole turn, and a multi-thousand-token generation is
one slow call.
- **SOUL's brevity rules actively forbid length.** "Target 500-900 characters … One
message, not a split" is right for support and fatal for fiction; raising every numeric
limit still yields a short answer until the prompt exempts creative/long-form requests.

`0` means INHERIT / NO CEILING on this stack (implemented, not implied):

- `max_output_tokens: 0` → `max_tokens` is OMITTED from the request so the provider's own
default applies (both the OpenAI-compatible and Anthropic payload builders honour it).
- `max_total_reply_chars: 0` → no truncation ceiling.
- `turn_deadline_s: 0` → no deadline; the pipeline substitutes a 1-hour horizon so the
budget arithmetic stays valid instead of dividing by zero.

Raise `request_timeout_s` with them (60 → 300): one long generation is a single HTTP call,
and the per-call timeout cuts it before the token budget is reached.

Prompt-side, the exemption belongs in a dedicated `<long_form>` block in `docs/SOUL.md`
that names the triggers (story, chapter, lore, essay, "write it long", "go deeper", "all of
them") and states: write at the implied length, one continuous piece with paragraphs, no
outline-then-compress, no "here's a short version", no asking permission to continue, and
length from content rather than padding. Keep one guardrail — fiction may use the pack's
world, but anything a player could mistake for gameplay fact must still be true or framed
as fiction.

Measured on the same story prompt: 11,610 chars / 91 paragraphs / 7 Discord messages before
the exemption, 15,901 chars / 124 paragraphs / 9 messages after (13.2 s → 20.1 s). Report
that trade rather than only the bigger number.

**One generation is not a novel, and say so instead of pretending.** With `max_output_tokens`
inherited (Mercury-3 default), a "write a full novel" request produced **13,156 chars /
2,354 words / 16 headings in one call** — a complete three-part arc, not 500 pages. Promoting
the paste path fixes delivery, not output volume: length is bounded by one generation, so a
book-sized request has to be built part-by-part with each part pasted and linked. State the
ceiling plainly and offer the serial build rather than padding or claiming full length.

Do NOT uncap the runaway protections while doing this: `max_tool_calls_per_round` and the
per-user rate limits (burst / daily / `global_concurrency`) are what stop one grinder from
consuming 24k tokens per call. Say which ones you left in place.

**Removing the deadline removes the only brake on tool loops — add an explicit one.**
`turn_deadline_s: 0` plus a raised `max_tool_rounds` let one question burn **65 and 104 tool
calls across 24 rounds**, with the same `vonix_wiki_search` invoked 50+ times in a row: a
repeated identical query cannot return new data, and nothing stopped it. Two guards belong
in `pipeline.py` beside the per-round cap, both refusing with a READABLE tool result so the
model answers instead of looping:

- `agent.max_tool_calls_per_turn` (default 18) — total across the turn. Count REAL
  executions in a local counter incremented where the call is executed. Do NOT read
  `stats["tool_count"]`: that key is only written when the turn log is emitted, so during the
  loop it is always 0 and a cap that reads it never fires (measured: a cap of 18 let 32 calls
  through until the counter was made real).
- **Duplicate-call refusal** — hash `(tool name, sort_keys JSON args)`; a second identical
  call in the same turn is refused as "already made this turn with the same arguments".

Measured effect: 65 → 32 calls, then 13 on the follow-up question, and 54 s → 15.7 s. Bounding
rounds alone is not enough; a turn's cost is calls × rounds-per-call.

### Very long answers: paste + Markdown viewer, not nine Discord messages

A 15k-char answer is unreadable as 7–9 split messages that scroll away. `vonix_paste`
already uploads to paste.rs (free, anonymous, no key), and the deterministic path belongs in
the pipeline rather than in the prompt:

- `nyx/paste.py` — `paste_markdown()` POSTs to `https://paste.rs` with a real User-Agent and
  returns the URL (None on any failure, never fatal).
- **Use paste.rs's own renderer: `https://paste.rs/<id>.md`.** It returns `text/html` with the
  markdown rendered (verified 200), so there is exactly ONE third party in the path.
  `md.dhr.wtf` is the wrong hop: it is *Markdowner*, a markdown→TEXT converter for LLMs run by
  one developer with a **5 requests/min** free cap — it re-fetches the paste, adds a second
  party that sees the content, and does not render a page for a human. Never add a hop that
  does not improve the reader's experience.
- **Confidentiality rule for this path:** paste URLs are public-but-unlisted and
  `DELETE /<id>` needs no auth, so anyone holding the id can read AND delete. Game content
  (stories, chapter lists, guides) is fine; player personal data, ticket contents, staff
  notes, keys and private-channel text must never be pasted. Offer a self-hosted viewer on
  our own domain when the content is not public.
- `discord.long_reply_paste_chars` (0 disables; 4500 works): above it the pipeline replaces
  the reply with `reply[:threshold/3]` + `**Full answer (N chars):** <viewer>` so the head
  still fits one Discord message.
- Fall back to normal splitting when the paste fails — a paste outage must not lose an answer.

**The paste TOOL needs three things the pipeline path does not**, or the model refuses to
use it and lectures the player instead (observed: "a 500-page novel … physically cannot fit
in a single Discord message", then a 39k-char dump with a truncated head):

- **A cap big enough for the work.** `tools/paste.js` shipped `MAX_BYTES = 10 * 1024`, so a
  novel could never be pasted and the model fell back to dumping it inline. Measured
  paste.rs ceiling: **300 KB → HTTP 201 (complete), 512 KB → 503**; 250 KB is the practical
  cap. Treat **HTTP 206 as a FAILURE**, not success — it means the host truncated the upload
  and the end of the story vanished.
- **A schema that states the PURPOSE.** A generic "publish text" description is never reached
  for a novel. Say: use this whenever the answer is long or multi-part, write the ENTIRE
  content, then reply with a summary plus the link, and append `.md`. Also state the
  confidentiality line there, because that is what the model reads at call time.
- **Prompt rules that forbid the excuse.** `<long_form>` must ban explaining channel limits,
  promising "as much as fits", and asking permission to continue — the failure mode is
  conversational, not technical.

**Normalise the link in code: the model drops the `.md` suffix.** It cites the bare URL from
 the tool result even when told otherwise, and the reader lands on plain text. A
post-processing pass on the final reply (`_render_paste_links`) rewrites
`paste.rs/<id>` → `paste.rs/<id>.md`, idempotently, so an already-suffixed link is not doubled.

Verify by READING THE PASTE BACK (fetch the URL, assert the length and that the tail of the
original is present). A 200 from the upload is not proof the content survived; measured
16,126 chars round-tripped with every section heading intact. Both services are keyless, so
there is no credential to manage — but if either disappears, the split path is the fallback
and needs no code change.

### Hand over a STORED document; never ask the model to regenerate it

A request for an exhaustive reference (every species, every variant, all recipes) fails in a
predictable way if the only tool available is "paste this text I wrote": the model cannot
reproduce tens of kilobytes inside one completion, so it writes a short version and tells the
player the rest is "too big to paste". The content was never too big — the tool shape was
wrong. When the reference already lives in the KB, add a tool that reads the stored body and
uploads it verbatim (`vonix_paste_article(slug | slugs[])`):

- **Accept SEVERAL slugs in one call** (cap ~5). A reference answer usually spans 2–4 pages;
  one page per call makes "read them all" the model's natural plan, and it exhausts the
  per-turn call cap reading instead of pasting.
- **State the order in the persona.** Search once, then paste FIRST. Reading pages with
  `vonix_wiki_get` before pasting burns the budget and ends in an apology with no link.
- **Ban the excuse in the persona**, not just in the tool description: never say a list is
  too big, too long for Discord, or "can't fit" — the paste cap is 250 KB and the splitter
  handles the rest. Distinguish that from the real negative, "the pack data doesn't record
  this".
- Per-item failures belong in the result, not the whole call: return
  `[{slug, ok, url|error}]` so one upstream 503 does not lose the other pages, and retry the
  failed slug rather than re-pasting everything.
- Verify by fetching each returned URL and comparing byte length with the stored body; an
  upload 200 is not proof the content survived.

### Never run a long job in a foreground shell (owner rule)

**A long foreground command blocks the whole Hermes terminal session.** Symptom:
every other command prints `Still waiting for the other Hermes process on this
session (NNNs)` and climbs — measured 512s of dead waiting with NO error, which
looks exactly like "the eval makes chat get stuck" but has nothing to do with the
service. The eval is ~8 minutes and is the usual culprit.

Start it detached and poll with short commands:
`/root/nyx-eval-run.sh [--only <case>]` — a `systemd-run --unit=nyx-eval-run
--collect` wrapper that returns in ~0.03s, survives SSH disconnect, writes to
`/var/log/nyx/nyx-eval-run.log`, and exposes `systemctl is-active nyx-eval-run`.

Proven: with the eval running detached, a real `/chat` turn through the control
plane answered in **4.7s** with the correct version. If a long job genuinely must
be waited on, the wait belongs in a separate command, not the same shell session.

### Turn-budget and telemetry traps (measured)

**A deadline checked only BETWEEN rounds does not bound a turn.** `turn_deadline_s`
was compared once per round, so a single round of 8 slow lookups ran straight past
it — measured 129.7s on a 120s budget. Check the deadline again inside the per-call
loop and refuse the remaining calls with an explanatory tool result (never silently
drop them), then let the model answer from what it gathered. Probe: a fake
tool_runner that sleeps must end near the budget, not at rounds x calls x sleep.

**Probes write production telemetry unless you isolate them.** Probes run as the
service user, so a test that drives the real pipeline lands its fixture turns in
`/var/log/nyx/turns.jsonl` — the only record of live answer quality. Signature of
leakage: `rounds` greater than the configured budget (measured: `rounds=21` against
a 9-round budget). Fix at both ends: point `NYX_TURN_LOG` at a scratch file in any
test that builds a Pipeline (before importing `nyx.pipeline`, which captures the
path at import time), and export a separate `NYX_TURN_LOG` in the probe runner so
a forgotten test cannot pollute it.

**Record per-tool wall time.** Without it a slow turn reports only a tool COUNT, so
you cannot tell a slow MCP backend from a slow model. Log `{tool, ms}` per call
plus `slowest_tool`/`tool_ms_total` per turn and `refused_deadline` for cut-offs.

**A refused turn that stays in session history re-fires as a marathon.** The busy
path drops the request when the queue is full, but the dropped question remains in
the session window, so a later one-word message ("hi") answers *that* question —
measured 67 tool calls / 24 rounds / 102.8s, ~18 minutes end-to-end from the
player's view. Three separate fixes, none of which substitutes for another: reword
the notice honestly, raise capacity modestly so a small burst is absorbed rather
than refused (`global_concurrency`/`queue_max`), and do not persist a refused turn
in the session. A turn deadline bounds the damage but does not fix the cause. When
the queue refuses, inspect what happens to the dropped turn's CONTEXT, not just its
HTTP status.

**Public notices must not brush the player off.** The owner rejected
"Lots of questions queued — try me again in a moment." as dismissive: it neither
admits the message was never started nor tells the player their question mattered.
Player-facing copy states what happened and invites a resend plainly — e.g. "I'm in
a busy spell and couldn't start on that one — send it again in a moment and I'll
pick it up." Keep these strings as editable settings (not hardcoded) so wording can
be fixed from the admin UI without a shell on the box, and never let the copy
promise something the code does not do.

**An uncap is a hypothesis — measure it and revert on the evidence.** Raising
`max_tool_rounds` 9 → 24 produced the SAME eval score (12/12) while introducing
`slow (>100s)` cases that did not exist at 9, so it bought nothing and cost
latency; 12 held 12/12 with no slow turns. Score both settings on the same eval
before keeping a budget change, and expect the honest answer to be "revert" when
the score is flat.

**Measure `reasoning_effort`; never assume a lower value is faster.** A/B through
the real pipeline (default `""` vs `low` vs `high`): the provider default was
fastest AND most complete (93s total / 2,364-char answer, vs 129s / 1,808 and
151s / 1,520 at `high`), so leaving it unset was correct. Compare answer length and
deflection count, not just wall time. A config value is read at process start, so a
fresh process per setting measures it with no service restart.

**The eval competes with live chat.** `nyx-eval.py` drives the REAL pipeline, so a run
consumes the same rate-limit budget, the same MCP backend and the same CPU as real
players on a 1-vCPU box — the owner reported chat feeling stuck while an eval ran.
Keep the per-case `sleep` between questions and run manual evals in a quiet window.
A slowdown during an eval is expected load, not automatically a regression: check
whether an eval is running before diagnosing a latency report.
- Never read or print secret values. Inspect environment-variable names/presence only.
- Never expose HMAC keys, Discord tokens, model keys, or systemd secret environment values.
- Do not dump complete config/systemd output when it can contain credentials; use structure-only parsing and redact.
- Public Nyx remains tool-restricted; never weaken the trust gate merely to make a test pass.
- Preserve localhost-only MCP boundaries and existing systemd hardening.
- Changes to `venary.service` MCP tool code and `nyx.service` plugin/tool visibility are separate restart domains.

### Precomputed answer card: the read path that replaced correlated subqueries

Item lookups must be a SINGLE indexed read. Computing the five facets (`effects`,
`curio_slot`, `sources`, `quest_refs`, `pack_changes`, plus `recipes`) as correlated
subqueries per ranked row makes broad one-word queries the latency tail — median ~100 ms
with a multi-second p95, while a single-word query (`diamond`) cost ~1.5 s. The facets are
STATIC, so aggregate them once into a materialized view (`velt_item_card`) and query that.

- **Index the pack, not just the text.** A GIN on `fts` alone matched ~1,100 rows across all
  packs and discarded most of them on the pack filter afterwards (~200 ms). A partial GIN
  scoped to one pack (`WHERE pack_slug = '<pack>'`) drops it to a handful of ms — add one per
  pack, and add the pack id to the query's WHERE clause so the planner uses it.
- **Rebuild with `REFRESH MATERIALIZED VIEW CONCURRENTLY` only.** `DROP` + `CREATE` leaves a
  window in which every item lookup returns HTTP 500, and the bot reports its own tool
  failing. If `CONCURRENTLY` fails (unpopulated view, missing unique index), do a blocking
  refresh and log it — never keep a dropped view.
- **Refresh at the end of every load and STAMP it.** A loader that does not refresh leaves
  the card stale while the bot answers confidently from old data. Record row counts plus a
  timestamp in a meta table so staleness is observable. Wire the call where the entrypoint
  can actually see it: a `__main__` block placed above the helper it calls raises
  `NameError` AFTER a successful load, which reads like a failed load.
- **Do not drop the expression FTS index unless its stored twin exists.** Run the duplicate
  sweep as a conditional `DO $$ ... IF EXISTS (stored) THEN DROP (expression)` rather than
  unconditional drops.
- Keep the human layer honest: `sources: null` means "no drop recorded in the pack data",
  never "unobtainable".
- **Build the view by aggregating each facet ONCE, then hash-joining.** A fifth of a million
  rows times five per-row `LEFT JOIN LATERAL` facet lookups did not finish in seven minutes;
  one `GROUP BY` CTE per facet joined to the item table builds the same view in a couple of
  minutes. Time the build detached rather than inside a tool call.
- **`string_agg(DISTINCT x, ' | ' ORDER BY y)` is a syntax error in Postgres** — with
  `DISTINCT`, every `ORDER BY` expression must appear in the argument list. Drop the `ORDER BY`
  or fold the sort key into the aggregated expression.
- The view needs `GRANT SELECT ... TO <app role>` after every rebuild, or the tool returns
  permission errors against a view that looks present and populated.

### Provider HTTP calls: force IPv4

Measure both families before believing a provider is down. On the VPS, `curl` to two
providers hung 25 s (`http=000`) while `curl -4` answered 200 in under a second — the IPv6
path was broken, not the provider. Wrap `socket.getaddrinfo` at import time so `AF_INET`
results come first; otherwise every call pays the stall and the key pool retires healthy
keys on the resulting errors.

### Route config has TWO halves — switch both

The model/URL live in the agent block (`agent.model`, `agent.base_url`, `agent.api_mode`);
the CREDENTIAL lives in the provider block (`provider.name`, `provider.api_key_env`). A
benchmark or route change that rewrites only the agent block sends the OLD key to the new
endpoint and fails fast with a bogus 429 — the comparison then "proves" a provider is dead.
Patch each block by position, then assert the model id is in `allowed_model_ids`.

### Reply completeness: an announcement is not an answer

Two shapes shipped to players as final replies: an intent line ("Let me check the live
status across all servers.", ~1.4 s, zero tool calls) and a bare header ending with `:`.
`strip_tool_narration` cannot save these because it refuses to return an empty reply. Add a
detector + ONE forced answer pass that tells the model it has not answered yet. Keep the
detector tight — it must not fire on a real answer, so exclude any text containing digits,
ids, links, or a multi-line body. Verify with positive AND negative cases, and re-read the
regex after patching: an escaping layer between patch script and file can silently turn
`\s` into a literal that matches nothing (test output showed `False` for all cases).

**The opener list is the part that goes stale, and the compile/build/write family is the
case that actually ships**: "I'll compile the full chapter list into a readable document for
you." — no document behind it. Split openers into STRONG phrases (always an announcement)
and WEAK bare participles (only when short and copula-free, so "Compiling is what the
Factory does" survives). Full detector design, the excision rules for the prompt-leak gate,
and the per-turn directive router: `references/prompt-gate-and-directives.md`.

### Aggregate live-status in ONE call

A tool that answers only per-server forces the model to loop it, and a loop of network
pings is the slowest thing on the box (measured: 7 calls for "who is on all our servers").
Make the no-argument form return EVERY server, ping them in parallel with a hard per-call
timeout, and cache the aggregate briefly (30 s) so a follow-up question is instant. Then
**update the schema text**: if the description still marks the id as required, the model
keeps fanning out regardless of what the handler accepts.

**Before adding a data source, check whether an existing collector already has the field.**
Nyx told players that individual player names "aren't available in the readable data" — the
names were in every ping response and `server/services/minecraft/pinger.js` had always put
them in `players.list`; the status tool simply copied only `players.online`/`players.max`.
Grep the underlying client/collector for the field before designing an ingestion job. When you
expose it, return the LIST plus enough state to be honest about it — `players_listed`,
`players_anonymous`, `sample_complete`, `names_hidden_by_server` — because vanilla ships a
~12-name sample and some servers mask entries as "Anonymous Player". Without those flags the
model either claims a partial list is complete or reverts to "names unavailable"; with them it
says "partial sample" and names who it can. Same rule for any per-server tool that requires an
id: give it a no-arg all-servers mode in one call, and update BOTH schema descriptions
(`nyx/mcp.py`) to say names are returned and that partial samples must be reported honestly.

### Concurrent tool execution

Calls within a round are independent, so run them together: **phase 1** applies every guard
in declaration order (turn cap, duplicate suppression, deadline, trust gate) and collects
approvals; **phase 2** executes approved calls under a semaphore, each with its own timeout
computed from the remaining turn budget; **phase 3** appends results in the ORIGINAL call
order so the transcript stays well-formed. Never gather the raw call list before the gate.

### History compression on a separate cheap lane

When trimming would drop turns, summarise them instead of forgetting: use a cheap,
near-unlimited lane (not the metered answering route), run it OFF the answer path as a
background task, and inject the summary as an advisory system note that says it may be stale
and that live tool output outranks it. A compressor failure must leave the old trim-only
behaviour intact. Shared-channel sessions (`scope: channel`) need this most — and the
persona must forbid attributing one player's facts or issue to another.

## Completion criteria

- Requested session/service/config change is actually applied.
- Service is active, Discord-connected, and the newest `worker ready` line names the
  expected model (there is no `nyxctl` on this host — verify with `systemctl`
  + `curl`/`sed -n` read-back, as in "Fast operator commands").
- Nyx service is active and Discord-connected.
- MCP health is HTTP 200 and expected public tools register.
- Session resets prove all routing layers cleared.
- Behavioral fixes are verified from real per-turn tool-call logs, not just static prompt text.

### Operational invariants worth re-checking on any "make it production ready" ask

These were absent from a live service that had been running for days, and each one hides a
failure that only shows up as "the bot got worse":

- **A process with no SIGTERM handler truncates an in-flight turn** and loses its log line on
  every deploy, so an operator sees a restart with no trace of what it interrupted. Drain on
  SIGTERM/SIGINT. Pass the shutdown future in as a PARAMETER to the transport rather than
  calling `tokio::signal` inside it — the transport should own no policy, and a test can then
  drive it with a plain channel.
- **`/health` returning a constant `{"ok": true}` is not a health check.** It answers 200
  while the knowledge lane is unconfigured and telemetry is dead. Report per-lane state and
  make `ok` a function of the required lanes, then pin it with a test that fails if the
  answer goes constant again — including a direct unit test that unsets a lane and requires
  `ok: false` plus a note.
- **Write the diagnosis into a `STATUS.md` in the repo and commit it.** An inspection that
  lives only in chat is lost; the next session re-measures everything. State what is live,
  what was broken with its before/after number, what remains open and WHY each remaining item
  is not a code fix.
- **A repo with no remote is one disk away from losing production.** The deployed binary must
  rebuild byte-identically from a ref; until it does, every later comparison is meaningless.
  Publishing needs separate owner authority — say so rather than pushing.

### Gate scripts: add them, then prove they fail

The same rule that applies to `nyx check` applies to any guard script added to this repo
(line endings, secret scan, catalogue parity). Ship it with (a) a run against clean input
that prints PASS and exits 0, and (b) a run against deliberately broken input that exits
non-zero and names the finding. A CRLF/BOM guard matters here specifically because this tree
is edited on Windows and deployed to Linux: a `\r` inside an env file is silently appended
to a value, so a base URL becomes `https://host/v1\r` and every provider call fails while the
file looks correct. Ready-to-copy guard: `scripts/check_text_hygiene.py` in this skill — drop
it into the repo as `scripts/check_text_hygiene.py` and run it in CI right after `cargo fmt`.

## Preserved Oro rules

- Restart domains are separate: `/opt/nyx` code or config → `nyx`; MCP tool JS under
  `/var/www/VenaryService` → `venary`. A change to one does not restart the other.
- Neither engine is dead code. The Rust binary serves Discord; the Python tree is still
  executed by the `nyx-review` / `nyx-eval` timers, so a pipeline edit can affect a timer
  even when it is off the player path.
- Adding a second pack to the corpus is a CODE change, not just a data load:
  `references/pack-scoped-corpus-wiring.md`.
