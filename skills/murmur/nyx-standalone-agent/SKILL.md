---
name: nyx-standalone-agent
description: Build or modify Nyx, the standalone Discord support bot.
license: MIT
author: Vonix
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:nyx-standalone-agent sha256:0dbf5c6e6256cf85; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Nyx — standalone Vonix support agent

## When to Use

Use when building, wiring, provisioning, or debugging Nyx — the purpose-built
standalone replacement for the Hermes-hosted VeltSupport bot. Also load this
when porting the Vonix public trust gate into any non-Hermes host, since the
hook-contract traps below are properties of the gate itself.

Development source is `/home/pargon/vonix-mc/nyx` (the WSL workstation). That
path does **not** exist on the Hermes box — its absence is not a missing repo, so
do not go looking for a local checkout before answering a code question.
**Authority is the deployed tree**, `/opt/nyx` on the production host: it holds no
git metadata, and the GitHub repo is a mirror that can lag it. See
`references/nyx-deployment.md` → Repo currency before making any claim about what
the code does or which version is live.

**Route: read it from the live config, never from this file.** The model/chain is
an owner decision that has moved repeatedly (G0I chain, Routera/Codex-SDK,
Mercury-3 primary with a CloseRouter fallback), so a pinned model id or base URL
here goes stale and then contradicts the running service. The two authoritative
reads are `agent.model` / `agent.api_mode` / `agent.base_url` /
`agent.fallback_models` in `/opt/nyx/etc/nyx.yaml`, and the newest
`worker ready: … model=<id>` line in `/var/log/nyx/gateway.log` — the log wins,
because the config can be ahead of the running process. For the route's own
traps (fallback-chain parsing, key pool, cutover procedure) load
`nyx-management` and `references/model-provider-cutover.md`.

The route is DATA, not code — `agent.model` / `agent.api_mode` /
`agent.base_url` / `agent.fallback_models` — plus `provider.allowed_model_ids`.
It is **not** a set of approved-route constants in code; that pin was removed
because it was **tautological** (it compared constants against the config).
**`allowed_model_ids` is the real boundary.** Change the model and the allowlist
TOGETHER, and check the cap: `MAX_ALLOWED_MODELS` bounds the list, so a 3-link
chain needs 3 entries and a 4th model needs the cap raised deliberately.

An earlier route was `openai/gpt-5.6-luna` through Routera via the OpenAI **Codex
SDK**, abandoned for latency: every turn spawned the Codex CLI (Node boot + a
294 MB `codex` binary + a websocket handshake that failed and was retried),
costing **~113 s for a one-word greeting**. `bin/codex-bridge.mjs` is dead code on
the production path — do not "restore" it, and never set `api_mode: codex_sdk`.

**Changing the protocol is not a config toggle — it is a client change.** See
`references/model-provider-cutover.md` for the four wire-shape differences of
`/v1/messages`, its default-ON extended thinking, its split cache token fields,
and the fallback-chain rules. Read that file before any cutover.

### The test fixture is a MIRROR — never hand-maintain it

`tests/build_fixture.py` copies the `agent`/`provider`/`discord`/`session`/
`rate_limit` blocks out of `etc/nyx.yaml` and the `trust_gate_public` block out of
`docs/hermes-config.yaml`. Hand-maintaining a copy of the deployed policy is a trap
that has already fired once: the hardcoded blocks kept the **abandoned
Routera/Codex-SDK route** and **`scope: channel`** long after production moved on,
so regenerating the fixture would have silently restored a ~113 s-per-turn route
and re-broken per-user session isolation — while every test still passed.

Two rules follow, and both have bitten:

- **Never emit a key twice in the generated YAML.** A repeated top-level block is
  a last-wins duplicate, so a hardcoded copy silently OVERRIDES the mirror. Adding
  the mirror while leaving the old literals in place looks correct and changes
  nothing. After regenerating, assert each mirrored block appears exactly once.
- **A mirror cannot drift, so fixture-vs-deployed comparison is not a guard.** It
  is tautologically true. Put the assertions on the DEPLOYED values instead, and
  fail generation when one is wrong: `session.scope == "user"`, a valid
  `agent.api_mode`, the pinned provider name and key env, `discord.ignore_bots is
  True`, exactly one allowed channel, and no ticket/knowledge-write/`browser_*`
  entry in `allowed_tools`.
- **Make a deployed-config invariant assert a PROPERTY, never one blessed value.**
  The guard once required `agent.api_mode == "chat_completions"` — correct while
  that was the only HTTP protocol implemented, then it BLOCKED a legitimate switch
  to `anthropic_messages`. Require the property instead ("a protocol this client
  implements, derived from the code's own known-modes tuple, and never
  `codex_sdk`"), so adding a supported protocol does not mean editing an
  invariant. This is the same mistake as pinning a vendor model NAME: a value
  where the requirement was a property. When an invariant fails on a deliberate
  change, ask whether it pinned a value or a property before editing the change.
- **`tests/fixtures/SOUL.md` is a separate hand-kept COPY of `docs/SOUL.md`,** so
  it does not follow the generator and it drifts. It has already carried a retired
  channel id and stale capability wording that the bot itself had stopped using —
  the matrix then tests a policy the bot does not run. Copy `docs/SOUL.md` over it
  in the same change, and treat any policy edit as two files.

**Prove that guard with negative controls.** Simulate each revert in
`etc/nyx.yaml`, run the generator, and require a non-zero exit: scope, api_mode,
provider, `ignore_bots`, and granting `vonix_open_ticket` / `browser_navigate`.
A guard that has never been shown to fire is indistinguishable from one that
cannot fire — the first version of this check passed a deliberately reverted
config.

The **build host is not the production host**. `nyx` is developed in WSL
(`/home/pargon/vonix-mc/nyx`); production for the standalone service is the new
box (`ssh vonix`, 162.35.98.134) at `/opt/nyx`. The older
`root@65.75.200.189` still runs the **legacy Hermes-hosted** bot as
`veltsupport.service` with `/opt/veltsupport/wiki`; that is the corpus source,
not the new service. The candidate's `etc/nyx.yaml` and `systemd/nyx.service`
name production paths, so on the dev host `WikiRecall` loads 0 articles —
expected, not a defect. To smoke a route locally, copy `etc/nyx.yaml` and
rewrite those paths.

### Which tree is authoritative — establish it before answering a code question

Asked "is this Rust or Python" / "do you have the latest code", the answer comes
from the deployed tree and the RUNNING PROCESS, never from memory, a README, or
the GitHub repo. Three cheap reads settle it in one pass:

```bash
ssh root@<prod> 'systemctl cat nyx.service | grep -E "^ExecStart|^User="'   # stack
ssh root@<prod> 'cd /opt/nyx; find . -path ./node_modules -prune -o \
  \( -name "Cargo.toml" -o -name "*.rs" \) -print | head'                  # negative proof
ssh root@<prod> 'grep -a "worker ready" /var/log/nyx/gateway.log | tail -1'  # live model
```

- **Name the stack from the unit, not from the file list.** `ExecStart=node ...`
  plus `python3 -m nyx.worker` as a CHILD is the real shape: a two-language
  service. Answering with one language is wrong in both directions, and the
  `node_modules/.../codex` binary in the tree is a dormant provider mode, not the
  brain.
- **Prove a language is absent with a `find`, not with silence.** "No Rust" is an
  evidence claim: zero `Cargo.toml`/`*.rs` hits under the deployed tree, plus no
  compiled binary on the exec path.
- **Do not let a repo path in the skill decide where to look.** The box was
  reimaged; the old developer home is gone. Resolve the host from the unit, and
  fall back to the hostname/IP in `references/nyx-deployment.md` rather than
  assuming a bare `ssh <name>` alias exists on this machine.

### Pinning the deployed baseline as evidence, not memory

The deployed tree has no `.git`, so "is the repo the same as what runs" cannot be
answered by a diff against history. Freeze the live bytes with a manifest and
compare the tree against the RUNNING PROCESS:

```bash
rsync -a --exclude node_modules --exclude __pycache__ --exclude '*.pyc' \
  -e ssh root@<host>:/opt/nyx/ ./baseline/
find baseline -type f -print0 | sort -z | xargs -0 sha256sum > BASELINE-MANIFEST.sha256
ssh root@<host> 'stat -c "%y %n" /opt/nyx/nyx/*.py | sort -r | head -1'
ssh root@<host> 'ps -o lstart= -p $(systemctl show nyx -p ExecMainPID --value)'
```

**The newest source file must be OLDER than the process start.** That single
comparison is what distinguishes "the deployed state" from "a stale copy of it":
if a file is newer than the running process, the tree on disk is ahead of what is
running and neither is authoritative on its own. Record both timestamps in the
manifest file so a later session can re-check without re-deriving the reasoning.

Also record what the tree CANNOT give you: no history, no branch, no per-change
rollback. Every change to the deployed tree is unrecoverable except from whatever
tarball the change made — which is a fact worth telling the owner, not a detail.

## The Rust port (now the LIVE service)

A full Rust port lives at `/home/vibegonex/DEV/nyx-rs` — a Cargo workspace
(`nyx-core`, `nyx-llm`, `nyx-mcp`, `nyx-agent`, `nyx-discord`, `nyx-http`,
`nyx-knowledge`, `nyx-cli`) producing one `nyx` binary with
`serve` / `check` / `bench` / `tools` / `control` subcommands.

**As of the owner-authorized cutover it is what runs on production**, installed at
`/opt/nyx/bin/nyx-rs`. Confirm with the unit, not this paragraph:
`systemctl cat nyx | grep ExecStart`. The Node+Python tree remains on disk as the
rollback and as the MCP/knowledge backend's neighbour; it is no longer the engine.

- **The Python and Rust services must never both hold the Discord socket.**
  `nyx.service` is a single set of units — the swap is a unit rewrite plus a
  restart, not a second service. Stopping the old pair first is what makes the
  token usable by the new one.
- **`nyx check` is the readiness gate and the deploy interlock.** It reports every
  blocker at once, cross-checks the tool allowlist against the tool catalogue the
  model is offered, reports the indexed-corpus count, and exits 78 (EX_CONFIG) so
  systemd fails instead of restarting into the same wall. Wire it as
  `ExecStartPre` — that is what turns a bad cutover into a refused start rather
  than a silently degraded bot.
- **A subcommand list in a README goes stale in both directions.** The port's
  README said the web control plane was "not ported" while `nyx control` existed
  and bound the same loopback port the Python service used. Read `nyx --help` and
  `systemctl cat`, never the status table.
- Porting rules — regex translation, check ORDER, proving a redaction test is not
  inert — live in `hermes-rust-port-maintenance`,
  topic `porting-python-safety-layers`.
- The cutover procedure itself, the defects that only appeared at cutover, and the
  measured before/after: `references/rust-cutover.md`.

For Discord credential/secret handling rules, load `vonix-network`.

## Architecture

```
bin/gateway.mjs             Node ENTRY POINT (the unit's ExecStart). Discord
                            adapter, request queue, worker env allowlist, child
                            lifecycle. Real code, not dead code.
bin/nyx-control.py          loopback HMAC /chat control plane (website surface)
nyx/worker.py               the Python brain the gateway spawns; builds pipeline
nyx/guard/trust_gate.py     VERBATIM copy of the live Hermes gate. NEVER EDIT.
nyx/guard/scope.py          out-of-scope classifier: authoring verb x artifact
nyx/keypool.py              ordered provider key pool + rotation/retirement
nyx/paste.py                paste.rs upload for long-answer delivery
nyx/compress.py            history summarisation on a cheap lane
nyx/guard/hermes_cli/       shim supplying load_config/cfg_get + YAML parser
nyx/config.py               typed config, fails closed via blockers()
nyx/llm.py                  provider client; model allowlist enforced
nyx/mcp.py                  signed loopback client + Vonix tool schemas
nyx/web.py                  public web search/extract behind an SSRF guard
nyx/style.py                deterministic output hygiene (see reply-hygiene)
nyx/unicode_guard.py        NFKC fold + zero-width strip before any matching
nyx/discord_fmt.py          markdown table -> Discord-renderable list
nyx/ratelimit.py            per-user bucket + daily cap + global semaphore
nyx/session.py              rolling window / stateless
nyx/pipeline.py             guard → ratelimit → session → LLM⇄tools → guard
```

`nyx/style.py`, `nyx/unicode_guard.py` and `nyx/discord_fmt.py` all run inside
the pipeline's output stage, AFTER the security gate so that the gate still sees
the raw model output. Keep them there: they are style layers, not safety layers,
and reordering would weaken the gate's view. Every one of them is a deterministic
backstop for a policy instruction the model does not reliably obey — when you add
a policy rule about reply shape, ask what it looks like when the model ignores
it, and put the answer in code.

**Fold untrusted text with NFKC before matching it, every time.** A fullwidth `｜`
(U+FF5C) renders as a vertical bar in Discord and is byte-identical to `|` in
`repr()`, but defeats every ASCII pattern. The model emits these by accident and
an attacker types them deliberately. Fold, then match, and never rewrite what the
user sees — folding is for detection only.

**Long output is capped in several independent places at once.** A "reply gets cut
off" report is not one bug: the provider `max_output_tokens`, a worker character
cap, and a `slice(0, N)` in the send path each truncate separately, and fixing one
leaves the answer truncated. Grep for all of them, and reproduce with a real long
answer rather than a fixture short enough to never trigger the limit. Full
treatment in `reply-hygiene.md`.

The gate is byte-identical to production (verify with `sha256sum` against
`/opt/veltsupport/hermes_home/plugins/trust-gate-public/__init__.py`). Do not
"clean it up": the 563-line verification matrix was written against it, so any
divergence is an unverifiable safety regression.

## Hook contracts — the traps that cost a full debug cycle

Read these from the source before wiring the gate. Each caused a SILENT failure:
the bot looked alive while a filter was disabled.

1. **Event must be an OBJECT, not a dict.** The gate reads
   `getattr(event, "text", None)`. Pass a dict and every attribute read returns
   `None` — the gate sees an EMPTY message, wraps nothing, and the injection
   detector never runs. Clean messages still "pass", so it looks like success.
   Use an attribute dataclass (`_GateEvent` in `pipeline.py`).

2. **`transform_llm_output` returns `None` to mean CLEAN.** `None` is
   pass-through, not failure. Treating `None` as an error replaces EVERY clean
   answer with a deflection — the bot answers "open a ticket" to everything.

3. **`pre_gateway_dispatch` has three actions that are not interchangeable:**
   - `skip`    — gate already sent the canned reply itself. DROP silently;
                 replying again double-posts.
   - `rewrite` — two opposite shapes. Spotlighting wrapper
                 (`<user_message …>payload</user_message>`) = allow through.
                 `[SYSTEM DIRECTIVE …]` = REFUSED; extract the canned text after
                 "Reply with EXACTLY this text and nothing else:" and send it
                 verbatim (no model call).
   - `block`   — feed `message` to the model as a refusal instruction.

4. **Never store the gate's wrapper in session history.** Record the ORIGINAL
   user text, or every later turn carries tag bloat and inflated context.

5. **`_on_pre_llm_call` returns `{"context": ...}`, not a system prompt.**

6. **A verbatim gate must not be edited to move its old host paths.** The copied
   `trust_gate.py` keeps `_GUARD_LOG_PATH` and `_SOUL_PATHS` aimed at
   `/opt/veltsupport/hermes_home/...`. Rebind them **at load time** in the
   loader, right after `exec_module`, from env vars with safe defaults
   (`NYX_GUARD_LOG_PATH`, `NYX_SOUL_PATH=` empty = no scrub corpus), and re-check
   the byte-identity hash. Editing the copy breaks the one invariant that makes
   the 563-line matrix meaningful.

## Config parsing

The shim's YAML parser must handle **block sequences** (`- item`). The live
`allowed_tools` is a 36-entry block list; a parser returning `{}` leaves the
allowlist EMPTY, turning a gated bot into an unrestricted one with no error.

It must also strip **trailing `# comments`**, including inside block-list items.
`mode: rolling  # rolling | stateless` must yield `rolling`; leaving the comment
attached fails validation with a confusing message and can silently mismatch a
string comparison. Quote-aware: a `#` inside quotes is data (URL fragments).

The shim must resolve `NYX_CONFIG` **at call time**, with a repo-relative
default, never as an import-time constant pointed at a production path. An
import-time path that does not exist in the candidate tree makes the gate fall
back to `_DEFAULTS` silently: the only symptom is a `config not found` warning
line in a suite that still reports `N passed / 0 failed`. With the path wired,
add one assertion that the fixture's `trust_gate_public` block actually loaded
(is a dict, `allowed_tools` non-empty plan) — that is what turns "tests pass"
into "tests exercised production policy".

## Setup and test (one command)

```bash
bash bin/setup.sh                      # both gates + readiness report
NYX_LIVE_SSH=root@65.75.200.189 bash bin/setup.sh   # also diff vs production
```

Individual gates (both must be green before any deploy):

```bash
python3 tests/run_guard_port.py    # original Hermes matrix vs ported gate
python3 tests/test_pipeline.py     # pipeline behaviour, offline
python3 tests/build_fixture.py     # regenerate fixture from live config
```

`run_guard_port.py` redirects the matrix's hardcoded `/opt/veltsupport` paths
into a temp sandbox and points `VELT_PLUGIN_PATH` at the port. The matrix itself
is never edited — it is the evidence.

The setup script's readiness section is the deploy checklist: it reports missing
env vars and an empty `discord.allowed_channels` rather than starting a
half-configured public bot.

If a timing-sensitive assertion fails while the functional tests pass, rerun that exact test in isolation and then rerun the full suite before changing code or thresholds. Preserve the first failure as evidence and report the final rerun separately; one green retry does not prove that a latency bound is stable.

## Discord provisioning (the half that is not the gate)

Do this before writing any gateway code, so credentials and routing are proven
independently of the bot logic.

1. **Establish bot identity from the token, not from config.** Call
   `GET /users/@me` with the token and record the returned `username`/`id`.
   A bot token that authenticates is not proof it is the bot you think.
2. **`GET /users/@me/guilds` can return an EMPTY list for a bot that is in the
   guild.** Do not conclude the bot is absent. Confirm membership with
   `GET /guilds/{guild}/members/{bot_user_id}` -> 200 means present. Record the
   guild's managed role named after the bot as a third corroborating signal.
3. **Provision the channel under the intended category**, resolving the parent
   from a live channel listing rather than assuming an id:
   `POST /guilds/{guild}/channels` with `parent_id` = the category id.
4. **Verify by read-back**, not by the create response: `GET /channels/{id}` and
   assert `parent_id` equals the intended category and the type is text. Post a
   message and read it back to prove write access, then pin it.
5. **Wire routing and re-run the gates.** Put the new channel id in
   `discord.allowed_channels`, then re-run both gates. Expect the pipeline
   tests to fail with `channel_not_allowed` if they still post to a placeholder
   channel id — that is the allowlist working. Point the tests at the channel
   the fixture allowlists so the allowlist is genuinely exercised.

**Discover where a live bot's token actually lives before asking the owner.**
Check the service's systemd unit first: `systemctl show <unit> -p Environment`
and `-p EnvironmentFiles` for env-var NAMES, and `systemctl cat` for the unit's
paths. If the unit carries only paths (`HERMES_HOME`, `WIKI_PATH`), the token is
in a `.env` inside that home. Print field names only, never values.

An interactive setup TUI is worth building for owner-run credential steps: it
walks app creation, reads the token hidden, verifies it against Discord, and
lists real guilds/channels so the owner picks by number. It must never echo a
secret and must be safe to re-run.

See the `discord-management` skill, topic file `bot-api-operations.md`, for the
bot-identity check, the effective-permission algorithm, and which read-backs
count as proof.

### Process lifecycle the gateway must implement

Both of these cost a full debug cycle each, and both are silent in production:

- **A close must always mean reconnect.** Only fatal close codes (4004, 4013,
  4014) may exit. Setting a "closed by us" flag before a heartbeat-ACK timeout
  or a Discord op-9 invalid-session close makes the close handler look
  intentional, `main()` returns instead of retrying, and the process stays alive
  and *disconnected* while systemd reports it running. Ask: can this process end
  up connected to nothing but still `active`? Also probe `error`/`exit` events
  with `.fatal` absent — those throw a `TypeError` in the catch and must be
  classified as availability, not exit.
- **Gate the worker with an explicit readiness handshake.** The worker prints
  one `{"ready": true, "wiki_count": N, "model": "…"}` line after building the
  pipeline; the gateway awaits it before opening the Discord socket, and a fatal
  line before readiness is fatal for the process. A worker death while ready must
  resolve the socket so the process exits and `Restart=always` rebuilds the whole
  pair — a dead worker under a live socket is an orphan that answers nothing.
- **Narrow the environment deliberately.** The gateway passes an allowlist of
  env names to the worker, and `llm.py` builds its own dict for the bridge
  instead of `os.environ.copy()`. Removing an inherited variable is a claim that
  it was unnecessary — re-prove the route still answers after narrowing.
- **Isolate Codex SDK persistence per request.** `@openai/codex-sdk` records
  threads under `CODEX_HOME`; `thread_persisted: false` in an SDK response is not
  proof persistence is off. Create a fresh temp `CODEX_HOME` per request and
  delete it after (verify no `nyx-codex-home-*` directory survives), or separate
  public turns can be correlated on disk.
- **Grep the copied gate for host paths, not just imports.** Old absolute paths
  survive in constants even when no runtime import of the old service remains.

## Self-review repair loop (when review is wanted)

**First check whether independent review is wanted at all.** The owner has
standing-rejected multi-round review on this project as a cost decision (phrasing
like "no reviewer, keep testing with me"). An explicit owner instruction outranks
the default loop below. When it applies: do not dispatch a reviewer, do not run
one "quietly for safety", and do not leave a background verifier running. Instead
carry the whole evidence burden yourself with owner-run interactive testing, and
say plainly in the report that **acceptance is missing** — the artifact is
verified by execution but not accepted under the gate. Never present self-testing
as equivalent to independent review, and never imply a verdict exists.

When review *is* wanted, Nyx is R3 public-facing work: every material change needs
a fresh read-only review of the *exact* byte set, and the first verdicts will be
REJECTs. Expect three to four rounds. The loop that converges:

1. **Freeze a hash set, not a tree.** The repo is not a git repository, so
   identity is a parent-computed `path -> sha256` list injected into the brief.
   Recompute it after every repair; a new byte set is a new round with a new
   verdict path (`verdict-roundN.json`), never an edit to a prior verdict.
2. **Give the reviewer the predecessor-finding ledger, not the predecessor
   verdict.** For a successor round, state each prior finding and how it was
   fixed, and ask explicitly "is that actually fixed?". Ask for a fresh
   judgement, and tell it not to seek an earlier report. The reviewer is there
   to falsify your repair, so hand it the thing it must attack.
3. **Ask the reviewer to name what the tests cannot detect.** This is where the
   high-value findings come from while every gate is green: the pre-fix suite
   passing is exactly the condition under which an inert test hides.
4. **Fixes arrive in clusters, not one at a time.** Three consecutive rounds each
   surfaced a fresh batch in one area (lifecycle, then readiness policy, then
   the pipeline). Fix the whole class in the round you are in, and require an
   explicit "is everything of this class repaired" answer — patching only the
   named instance guarantees the next round's findings.
5. **Route stays the same:** drive the pinned verifier CLI read-only over the
   frozen snapshot (`<verifier> <snapshot-root> <out.json> <brief.md>`), capturing
   stdout to a transcript. Use the current approved verifier from live routing
   config, not a remembered model id — this section previously pinned an
   `openai/gpt-5.6-luna` Codex-SDK invocation that is now abandoned. Read the
   verdict out of the transcript; a non-zero exit or an empty transcript is NOT a
   verdict, and reporting one as "in flight" or as a pass is a false claim. If the
   reviewer is the same model family the orchestrator runs on, say `same-lineage`
   in the report rather than calling it independent.
6. **Stage every repair to production and re-run the gates there.** A green
   suite on the dev host does not cover the paths that only exist on prod
   (`/opt/nyx`, `/opt/veltsupport/wiki`), so the prod run is its own evidence.

### A fix can be a regression in a path the last review did not cover

The round after you close an ungated-path finding is the highest-risk round, and
it is the one where a green suite proves the least. Closing a bypass by making
the *guard* strict adds a new failure mode to the *normal* path:

- **The strict check must accept the ordinary case, not just reject the bad
  one.** A bridge that throws unless `allow_live_search === true` takes the bot
down for every turn that legitimately has no search. Require the full legal
  domain (`true` **or** `false`), throw only on a missing/non-boolean value, and
  assert the ordinary path in a test — a reviewer will find this if you do not,
  and this one is a production outage rather than a nit.
- **Validate the new flag before the checks that already existed.** Validation
  ordered after the API-key check means the flag's own tests fail for an
  unrelated reason and read as route trouble; put argument-shape validation
  first so each test reports on its own concern.
- **A capability you disabled must be disabled, not merely unrequested.**
  Passing `false` and leaving the SDK mode at `live` is a documentation change.
  Map the authorisation onto the real setting (`webSearchMode: allow ? "live" :
  "disabled"`) and report the resolved value back so the caller can prove which
  turn ran with what.
- **A newly extracted helper has no negative control, so its tests prove
  nothing.** `redact_text()` and friends are pure additions: their tests pass in
  the pre-fix tree too, because the reverted tree still contains the function.
  Either wire the control to the *call site* (revert the call, watch the leak
  assertion fail) or state plainly in the report that this fix has no control
  and that its coverage is unproven — and hand the reviewer the adversarial job
  (segmentation, partial matches, JSON-escaped, non-key-shaped secrets) instead
  of accepting a green redaction test.

### Findings that this bot class actually produces

These recur; check them before dispatching, not after:

- **A timeout that is never armed on the startup path.** A socket that opens and
  never reaches READY leaves systemd reporting `active` with Discord
  disconnected. Arm the timeout when the ready-promise is created, and clear it
  on READY, on close, **and** in the `finally` block — a timer cleared on two of
  three paths still fires.
- **Readiness that checks a value is *set* rather than *approved*.** Verifying
  the model id is non-empty while `api_mode`, the base URL, or the provider name
  can drift leaves the pinned string looking correct on a different route.
  Pin all four as exact constants and let readiness refuse anything else.
- **A policy block that silently degrades to built-in defaults.** Missing
  config is not the same as empty config: an absent block falls back to the
  library's `_DEFAULTS` while an explicitly empty `allowed_tools` may disable a
  filter outright. Readiness must reject both, and one test must assert the
  production policy block actually loaded.
- **Readiness that accepts an empty corpus.** Zero indexed wiki articles means
  every answer comes from model memory. Extract that check into a named
  function (`require_wiki_corpus`) so a test can drive it directly instead of
  having to assemble the whole pipeline.
- **A sandbox-hostile temp path.** `ProtectHome=true` plus a `TMPDIR` fallback
  under `/home/...` makes the child process unable to create its scratch dir.
  Use `tmpdir()` / `/tmp`, and set the default workdir to a service path
  (`/var/lib/nyx/codex-empty`), not a developer home.
- **A directory the unit appends to but never creates.** A fresh install fails
  before `ExecStart`. Put `mkdir -p` + `chown` in `ExecStartPre` so the unit is
  self-sufficient. Verify with `systemd-analyze verify <unit>` — unrelated host
  warnings (e.g. from other units) are noise, not unit errors.
- **Ungated work that happens inside a subprocess.** The Codex SDK's live search
  cannot pass the Python trust gate, so treat it as a privileged capability:
  deny by default, require an explicit per-turn `allow_live_search: true` in the
  bridge request, and have the bridge **refuse** the call without it. Have the
  pipeline set that flag from the gate's own directive, never from a config
  default. An ungated path that is merely *documented* is still ungated.
- **A hook that never receives the data it classifies.** The gate finds the user
  turn inside the `messages` kwarg it is handed. Passing only a system message
  means the classifier sees nothing, the directive never fires, and the bot
  answers from memory with no error anywhere. Assemble the turn first, then ask
  the gate for its directive, then insert the system message.
- **A refund that covers only the exception types you expected.** Token debit on
  a public bot must be returned on *every* failure path after `consume()`, so the
  handler needs a catch-all that refunds exactly once — not just timeouts and
  provider errors. Test it by asserting the snapshot went back to full **and**
  that the next message is served rather than rate-limited.

### Proving a repair test is real

Every test written alongside a fix is an instrument that can be inert. Revert
just those fix sites in a throwaway copy of the tree (leave `node_modules`
behind a symlink so the copy stays cheap), run the suite there, and require the
expected failures with the expected *reasons*. Two shapes are worth knowing: a
weak control fails an assertion with a plausible-looking value, a strong control
crashes the pre-fix code outright (which is the defect: the exception escaping
the public entry point). Then delete the copy — a lingering control tree makes
later local/prod confusion worse.

### Pitfalls that cost real time here

- **A test that calls the composition root is not a test of the rule.** An
  empty-wiki test that went through `build_pipeline()` failed on the deploy-only
  bridge path (`/opt/nyx/...`) long before reaching the check. Drive the named
  function directly when the rule lives below the composition root.
- **A local `cd` failing with exit 126 poisons every later command.** A stale
  `cd <deleted-dir>` in the shell session makes unrelated commands report the
  old error, which reads exactly like the real task failing. Prefer the
  `workdir` parameter over `cd`, and when output repeats a path you already
  deleted, suspect the shell before the task.
- **Filter helper output to the real signal.** `journalctl -u <unit>`
  interleaves Docker/CRI lines; grep the unit's own markers. Likewise classify by
  `is-active` / `is-enabled`, never by `is-active || echo inactive`, which
  reports "inactive" for a unit that does not exist at all.

## Fresh-host deploy: the six defects that stopped the service

Staging and `npm ci` are not deployment. Every one of these was invisible on the
dev host and only appeared when the unit was actually started on a fresh box.
Check them in this order.

### Python sidecars and resident ports

- **Run Python sidecars with the service's environment, not Hermes's shell environment.** Invoke the absolute venv interpreter and clear `PYTHONPATH`, `PYTHONHOME`, and `VIRTUAL_ENV` for both installation and probes, for example `env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV /path/to/.venv/bin/python -m pip check`. Hermes-injected site-packages can make imports and dependency checks pass interactively while the clean systemd service fails at startup.
- **Attribute a listener before replacing it.** Inspect the PID, parent/cgroup, unit ownership, and health; preserve an active unmanaged helper without explicit stop authority. To exercise a tracked unit without taking its production port, use a runtime-only systemd drop-in on a temporary loopback port, verify health and a real payload, remove the drop-in, reload, and prove the temporary state is gone before any port handoff. After explicit authority is granted, stop only the identified helper and launcher PIDs with bounded TERM/KILL escalation, then verify the intended unit owns the port; never kill a broad process-name pattern.
- **Treat split-host voice as transport-first deployment.** Prove the WireGuard handshake and bidirectional ping, plus protected key/config modes, before changing application URLs; bind the laptop sidecar to its WireGuard address and point the VPS gateway at that address only after taking a remote config pre-image and reading back the live route, `is-active`, and `NRestarts=0`. A loopback listener or a running process alone is not voice-path proof.
- **Gate voice activation on fresh credentials.** Never copy or reuse exposed shared secrets or provider keys; install fresh `NYX_VOICE_SECRET`, `NYX_CONTROL_KEY`, and STT-provider credentials through mode-0600 protected files, and leave `nyx-voice` disabled when any required name is missing. Test that startup fails closed, then start only after the exact env names, bind, and authenticated handoff are verified.

1. **A readiness rule the component cannot satisfy.** `blockers()` demanded
   `NYX_DISCORD_TOKEN`, but `workerEnvironment()` deliberately does not forward
   it to the worker — so the worker's own fail-closed check rejected the config
   and every start exited **78** while all token-supplied tests passed. Give
   `blockers()`/`load()` a `require_discord_token` flag and have the worker pass
   `False`. Assert BOTH directions in a test (worker path accepts a missing
   token; gateway path still refuses one), and prove the test fails with the fix
   reverted — this is the highest-value negative control in the suite.
2. **A file the unit requires but the service user cannot read.** The tree was
   staged `chmod 644` for files, but `docs/SOUL.md` arrived mode **640** and
   `ExecStartPre=/usr/bin/test -r` failed as `nyx`. After unpacking, normalise
   the whole tree: directories `755`, files `644`, then loosen only the vendored
   binaries (below). Verify as the service user, not as root:
   `sudo -u nyx test -r <path>`.
3. **The vendored Codex binary is not executable.** npm/tar left
   `node_modules/@openai/codex-linux-x64/vendor/*/bin/codex` at **0644**. The
   bridge spawns it, so the failure surfaces only at the first request as a
   generic `provider: 0`. Fix in the **deploy step**
   (`find node_modules -type f -path '*/vendor/*/bin/*' -exec chmod 0755 {} +`)
   — **not** in `ExecStartPre`, which runs as `User=nyx` and therefore cannot
   chmod root-owned files; a `find -exec chmod` there fails the unit with status
   1. Add `ExecStartPre` that only *asserts* executability and names the fix in
   its error message. `bin/setup.sh` does the chmod and reports it.
4. **`MemoryDenyWriteExecute=true` kills Node.** V8's JIT must map
   writable-then-executable pages, so the process aborts before logging
   anything: `# Fatal error in , line 0 / # Check failed: 12 ==
   (*__errno_location ())` with a `MemoryAllocator::SetPermissions` stack. Do
   **not** re-add it. Keep the rest of the sandbox; also note a `node --version`
   smoke test *passes* under this directive — only the real gateway crashes, so
   `node --version` is not a sufficient preflight.
5. **A stale secret name in an env allowlist.** After changing provider, the
   worker exited `ConfigError: env G0I_API_KEY is not set` because
   `workerEnvironment()` still forwarded `ROUTERA_CODEX_API_KEY`. See the
   three-place list in the Secrets section.
6. **`ExecStartPre` quoting.** Nested single quotes inside `ssh '...'` produce
   `unexpected EOF while looking for matching '`. Ship a script with `scp` and
   run `bash /root/script.sh` instead of inlining a multi-line remote shell.

A unit that installs but restarts is not deployed. The evidence for a real
deploy is: `is-active`, `is-enabled`, `NRestarts=0`, and the gateway log
showing `worker ready: ... model=<pinned model>` followed by `READY as <bot>`.

## A tool that says "backend error" is telling you to read the DATABASE's log

`db error: db error` — a wrapper around a driver error whose own message is empty —
is not diagnosable from the application. The real cause exists in exactly one
place, so go there FIRST instead of reasoning about the query:

```bash
grep -iE "error|fatal|permission denied|does not exist" \
  /var/log/postgresql/postgresql-*-main.log | tail -20
```

What that log showed, for a tool the bot had answered with successfully minutes
earlier:

```
nyx_reader@venary_prod ERROR: permission denied for materialized view velt_item_card
```

A **missing GRANT**, not a bad query. The reader role had SELECT on the base tables
but never on the materialized view, so every lookup that fell through to the view
failed while the simpler paths worked — which is why the failure looked
intermittent and input-dependent. "Works for some inputs, not others, with no code
difference between them" is the signature of a privilege or schema gap, not logic.

```sql
SELECT has_table_privilege('nyx_reader','velt_item_card','SELECT');  -- f
GRANT SELECT ON velt_item_card TO nyx_reader;
```

Check privileges on **every** object a tool reaches: a materialized view carries
its OWN grant and does not inherit the underlying table's, so a grant script that
enumerates tables silently misses all of them.

**The wrapper hid it, which is the part worth fixing.** `db_error()` logged
`error = %e` on a `KnowledgeError::Db` whose Display collapsed to a bare string, so
the journal held no cause, and the JSON returned to the model said only "the
knowledge database did not answer". A wrapper that discards the source chain turns
a one-line grant into an investigation. Log the full chain (`{:?}` / `e.source()`)
and put the driver's own text in the model-facing payload, or every future
backend fault costs the same.

**Then audit parameter COUNTS across call sites.** A neighbouring tool failed with
`expected 4 parameters but got 3` because one call site bound three values to a
four-parameter statement — the pack filter was simply never passed. Postgres names
this precisely, so it is cheap to catch: for every `query(sql, &[...])`, count the
placeholders in the statement. Copy-pasting a statement between call sites is how
the count drifts.

## Diagnosing a behaviour complaint: check the gate before the model

When the owner reports a reply defect and offers a cause — "responses seem off,
maybe set reasoning to low" — treat the cause as a hypothesis to test, not an
instruction to execute. Twice this bot produced symptoms that looked like model
weakness and were deterministic code:

- "It forgot what we were talking about" → the grounding gate judged each message
  in isolation and blocked the follow-up. The session store was fine.
- "The formatting is bad" → the model emitted bullets on one line; the output
  stage formatted tables but never plain bullets.

Before touching `enable_thinking`, temperature, max_tokens, or the model id, spend
two minutes proving the defect is in the model:

```bash
# 1. reproduce one turn and read the REASON, not just the reply
#    reason: ok / abstained:* / refused:* / rate_limited:* says who decided
# 2. if a reason is set, the model never saw the question — fix the gate
# 3. if reason is ok, diff the reply against what the prompt permitted
#    (inline bullets, missing newlines) before blaming generation quality
```

The reasoning knobs are a one-line config change and are tempting, but lowering
thinking has already made this route objectively worse once (documented in
`etc/nyx.yaml`). A cause that is cheap to change is not therefore the cause.

## Latency: how Nyx got from 113 s to 2 s

Latency on a support bot is an average-case problem, not a tail problem — the
greeting is the common request, so fixed per-turn overhead dominates. Measure it
by running a real worker turn and reading `elapsed_s` from the JSON response,
not by timing a raw model call.

The Codex SDK route paid, per turn: Node process boot + spawning a **294 MB**
`codex` binary + a websocket handshake to the provider that **failed and was
retried**, emitting `item_types: ["error", "error", "agent_message"]` and a
`Reconnecting...` notice even on a successful answer. That signature — errors in
`item_types` plus retry warnings, yet `ok: true` — is the tell that you are
paying for a broken transport on every request. A direct `chat_completions`
call against the same provider removed all of it.

**A slow bot reads as a dead bot.** 113 s of silence with no indicator is
indistinguishable from an outage, which is exactly how the owner read it. Discord
clears the typing indicator after ~10 s, so a single POST is not enough: re-arm
it every 8 s for the duration of the turn, make failures non-fatal (it is
cosmetic and must never block a reply), and clear the timer on **every** exit
path including queue-full and error (`finally`).

**A declared interval that nothing calls is not an implementation.** This rule was
already written here, and the Rust port still shipped a single `rest.typing()`
before the turn while defining `TYPING_INTERVAL` and a test asserting it was under
Discord's clear timeout. The constant and its test both passed; production never
invoked either. When a constant exists alongside a test, check that the PRODUCTION
path reads it — `grep` for the constant outside the test module. A test on a value
proves the value, never the wiring.

Implement it as its own task that re-arms on an interval and is aborted when the
turn ends (before delivery, so it does not flicker after the message lands):

```rust
let typing = tokio::spawn(async move {
    loop { let _ = rest.typing(&channel).await; tokio::time::sleep(TYPING_INTERVAL).await; }
});
let reply = handler.on_message(inbound).await;
typing.abort();          // stop BEFORE delivering
```

Test the LOOP, not the constant: drive a turn of 3.5 intervals and require at
least 3 re-arms. That assertion fails on the single-POST shape, which the
constant-level test could not.

## Reference files
Load these when the task touches their topic; they carry the depth that would
otherwise bloat this body.

- `references/security-baseline.md` — the layered posture (gate, allowlist,
sanitiser, sandbox, limits, isolation), the Discord Administrator trap, and how to
verify each layer against the live service.
- `references/reply-hygiene.md` — the two reply-surface defects (capability
narration and tool-call protocol shipped as text), why prompt instructions cannot
fix them, and the guardrails on the deterministic stripper.
- `references/parity-ledger.md` — comparing against the old Velt Hermes agent:
where its config lived, the measured gap table, and why a deliberately omitted
tool must not be mistaken for an oversight.
- `references/nyx-deployment.md` — this bot's identity table (hosts, IDs, model, unit) and deploy procedure, including the known pitfalls and two-bot confusion (`VenixAgent` vs `NyxChan`).
- `references/jailbreak-testing.md` — the battery method (blocked / neutralised / leaked), coverage beyond the obvious, and the retired-channel trap where a stale ID lived in a production FAQ table rather than in code.
- `references/reply-review-and-optimization.md` — reviewing the bot's REAL traffic: the fix-vs-live timestamp trap, cap-vs-split, and why a hygiene rule must be checked against what it would DELETE. Includes the suppression-without-recovery defect.
- `references/model-provider-cutover.md` — changing model/provider safely: the YAML colon-list trap that blocks readiness, the supervisor env allowlist that must be updated, the reasoning/max_tokens budget interaction, **the four wire-shape differences of the Anthropic `/v1/messages` endpoint and its default-ON extended thinking**, the split cache token fields that make `input_tokens` under-report a prompt ~350x, and the fallback-chain rules. **Read this before any cutover.**
- `references/independent-review-with-luna.md` — running an independent read-only review (GPT-5.6 Luna via Codex CLI → Routera): freezing a candidate and making the reviewer verify its own identity, what a brief must demand to get a useful FAIL, verifying findings before acting, and probing a route's reasoning WIRE FORMAT (a top-level `reasoning_effort` is silently ignored; the nested `chat_template_kwargs` form is what works).
- `references/diagnosing-reply-failures.md` — **start here when a player reports "Nyx failed a message" or a reply is the deflect line.** Reading the log from the last `READY` line, checking the wiki actually holds the content before assuming a knowledge gap, and four measured pitfalls: a socket read timeout is a bare `TimeoutError` (not `URLError`) and must not be mistaken for the rate-limit queue timeout; high reasoning effort can push the model off structured tool calls into text markup; there is no total-turn time bound (485s observed); and over-searching fan-out (26 calls for a 2-lookup question).
- `references/tool-output-integrity.md` — **read before bounding any tool payload.** Slicing serialized JSON (`text[:N]`) hands the model unparseable output, which it reports to players as "no readable results" — a self-inflicted dead end that looks like a knowledge gap. Covers the two-layer version of the bug (runner AND pipeline), the structural fix, what the envelope must disclose, and how to localise it by diffing a capped runner against an uncapped one.
- `references/rust-cutover.md` — swapping the live engine under a running Discord token: the ordered procedure, the two-unit shape (bot + control plane), the env scaffolding to preserve verbatim, and the defects that only appear against the live config (invalid YAML tolerated by a shim parser, an allowlist check comparing a composite `model|mode|url|env` string, a persona-echo guard that refuses real answers, abstention that asks a question already answered). Read before any engine replacement.

**General procedure does NOT live here.** Keep it in the general skill so it loads
for every project, not just this one:

- GitHub workflow -> the `github-repo-management` skill, topic file `repo-sync-and-currency.md`.
- Discord API operations -> the `discord-management` skill, topic file `bot-api-operations.md`.

**Narrowing by omission silently fails open.** `NYX_GUILD_ID` is a single value
but the filter must be a collection: a hardcoded single-guild comparison means an
invited-elsewhere bot answers nothing at all, forever, with no error. Keep one
`GUILDS` set built from the authoritative id plus an explicit optional
`NYX_EXTRA_GUILDS`, and gate on `GUILDS.has(guild_id)` — widening must never mean
removing the check, because the allowlist IS the safety property. Run any such
change past the deployed config: does the bot answer, and does it still refuse a
non-allowlisted guild/channel?

## Moving a secret between hosts

A secret on the old host is often still live — **test it before declaring a
capability impossible.** One provider key assumed unusable returned `200` with
real results when probed, which turned "no web search exists" into a restored
feature. Probe with a minimal real call, never assume expiry from age or from the
service being dead.

The old host will not necessarily accept an inbound `ssh` from the new box
(`Permission denied (publickey)`). Route the value through the workstation: write
a mode-600 temp file, `scp` it, `shred` it, and assemble the destination file on
the far side. Print only names, line counts, and modes — never a value.

## Status: live on the new box

`nyx.service` runs on the production box (162.35.98.134) at `/opt/nyx`,
answering in `#🤖┃ask-nyx`. **The engine is the Rust binary**
(`/opt/nyx/bin/nyx-rs serve` plus `nyx-rs control` on 3198); the Node+Python tree
remains as rollback. Verify with `systemctl cat nyx | grep ExecStart` and the
newest `READY as <bot>` line — never from this paragraph, which will age.

The live model is whatever the newest route line says. Read that, not the config
file. The legacy `veltsupport.service` on the old host is untouched but
**effectively dead** (revoked token, see Secrets).

**Not a git checkout.** `/opt/nyx` holds no `.git`: there is no commit log, no
branch, and no per-change rollback on the deployed tree — only whatever tarball a
change took. Answer "is this up to date" with the drift measurement in
`references/nyx-deployment.md` → Repo currency, never with an assumption that the
mirror matches.

**A deploy is not finished until the model id in the LOG matches the config.**
After a model switch, `systemctl restart` + `is-active` proves nothing about which
model is live: a half-failed scp leaves a MIXED tree that starts and serves from
the old model. Read the log line back and compare it to the intended id. Before any
further route or behaviour change:

1. run the guard matrix and the pipeline suite;
2. recompute the candidate manifest + archive and have the exact bytes reviewed
   read-only (see the repair-loop section below);
3. ship the archive, verify the hash on the far side, re-run the permission
   normalisation, reinstall the unit, restart;
4. read back `is-active`/`is-enabled`/`NRestarts`, the `worker ready` model line,
   `READY as <bot>`, and a real reply in the allowlisted channel.

Staging and `npm ci` are not deployment, and a green suite on the dev host does
not cover paths that only exist on prod (`/opt/nyx`, `/opt/veltsupport/wiki`).

**One token cannot hold two gateway sessions.** Before promising the owner that
both bots can run, establish *whose* token the old bot is actually using — the
shim host and the production host are different machines, and the answer decides
whether a canary is even possible. Read it from the service's own environment
file by NAME only (`grep -oE '^[A-Z_]*TOKEN[A-Z_]*=' /opt/veltsupport/hermes_home/.env`):
the old bot carries `DISCORD_BOT_TOKEN`, and a second process presenting the same
token will invalidate the first session rather than run alongside it. So
"both bots live" is only true if new Nyx is pointed at its own Discord app/token;
the shared token means cutover, not coexistence. Say which of the two the plan
actually delivers instead of reporting `active` on both units as coexistence.

## Secrets

Config holds only env-var NAMES. Values come from `/etc/nyx.env` (mode 600) via
systemd: `G0I_API_KEY`, `NYX_DISCORD_TOKEN`. Never paste a key into
`etc/nyx.yaml` — it is meant to be committable.

**The Discord token is owned by the Node gateway only.** `nyx/config.py`'s
`blockers()` takes `require_discord_token` (default True); `nyx/worker.py` passes
`False`. The worker hosts the trust gate, so it must not hold a credential it
has no use for, and the gateway validates the token itself before opening a
socket. `bin/gateway.mjs`'s `workerEnvironment()` allowlist is the enforcement
point — if you rename a secret env var, you must update **three** places or the
service dies at start with `ConfigError: env X is not set`:

1. `etc/nyx.yaml` `provider.api_key_env`
2. `bin/gateway.mjs` `workerEnvironment()` allowlist
3. `nyx/llm.py` `_SECRET_ENV_NAMES` (redaction — not fatal if missed, but the
   live key then escapes redaction in provider diagnostics)

Read a secret by NAME only when inspecting: `grep -oE '^[A-Za-z0-9_]+' /etc/nyx.env`.

**Two tokens exist and they are NOT interchangeable.** `DISCORD_BOT_TOKEN` in
`/opt/veltsupport/hermes_home/.env` on the old host is **revoked** (Discord
returns `401 Improper token has been passed`; the legacy service has been
`active` but disconnected since 2026-10-13 and never answers). The working
`NyxChan` token lives in `/etc/nyx.env` on the **old** host as
`NYX_DISCORD_TOKEN`. Verify identity after moving a token, never by reading it:
calling `GET /users/@me` returned `NyxChan id=1517994451694260428` for the good
one and `401` for the dead one.

### Owner-run write for a machine that has no key yet

When a secret exists on one host but not the target, do not ask for the value in
chat. Ship everything else, then pipe the values in so they are never printed
and never land in shell history. Use a **script on the far side** — an inline
`ssh '...'` with nested quotes and `$(wc -l < file)` fails with
`unexpected EOF while looking for matching '`:

```bash
# local: collect into vars without echoing them
G0I=$(grep -m1 '^HERMES_CUSTOM_API_G0I_AI_API_KEY=' ~/.hermes/.env | cut -d= -f2-)
TOK=$(ssh vonix 'grep -oP "(?<=^NYX_DISCORD_TOKEN=).*" /etc/nyx.env')
printf '%s\n%s\n' "$G0I" "$TOK" | ssh vonix 'bash /root/nyx-write-env.sh'
unset G0I TOK
```

where `nyx-write-env.sh` does `read -r` twice, writes the file with `umask 077`,
`chmod 600`, `chown root:root`, and prints only names/line-count/mode. Then
confirm with a non-secret phrase and proceed.

## Staging to production (the migration is the same package)

Stage before you ask for secrets, so the only thing left is starting the service.

```bash
# dev host: pack the frozen candidate (no node_modules, no __pycache__, no logs)
tar --exclude='./node_modules' --exclude='__pycache__' --exclude='*.pyc' \
    -czf /tmp/nyx-candidate.tgz . && sha256sum /tmp/nyx-candidate.tgz

# ship, verify the same hash on the far side, then unpack
scp /tmp/nyx-candidate.tgz root@65.75.200.189:/root/
ssh root@65.75.200.189 'useradd --system --home /var/lib/nyx --shell /usr/sbin/nologin nyx;
  mkdir -p /opt/nyx /var/lib/nyx/codex-empty /var/log/nyx;
  tar -xzf /root/nyx-candidate.tgz -C /opt/nyx;
  chown -R nyx:nyx /var/lib/nyx /var/log/nyx; chown -R root:root /opt/nyx;
  cd /opt/nyx && npm ci --omit=dev'
```

Then run the gates ON PRODUCTION and read back the numbers: pipeline count,
`ALL CHECKS PASSED`, `config not found` warning count must be 0, `npm audit`, and
`sha256sum /opt/nyx/nyx/guard/trust_gate.py` against
`/opt/veltsupport/hermes_home/plugins/trust-gate-public/__init__.py`. Staging,
Staging, npm install, and hashes are not deployment, and the old service stays
`active`/`enabled` and untouched.

**A multi-file transfer can half-fail and still leave a restartable service.** A
stalled `scp` sequence ships some files and not others; the unit then restarts on
a MIXED tree and reports `active` with the old *and* new behaviour at once. Ship
files one at a time with a short per-file timeout, and after the transfer grep
READ BACK a distinguishing string from every changed file before restarting —
counts of the new symbol, absence of the old value. Never infer a landed deploy
from a zero exit on the batch.

The same `/opt/nyx` + `/etc/nyx.env` + unit moves to the new box unchanged later
— keep `/opt/veltsupport/wiki` wherever the veltsupport migration puts it, and
the paths line up on both hosts.
