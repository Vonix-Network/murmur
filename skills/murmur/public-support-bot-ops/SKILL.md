---
name: public-support-bot-ops
description: Operate and triage public-facing Hermes support bots (Nyx/VeltSupport class) - silent-but-connected outages, Discord allow-policy footguns, 24/7 systemd Restart policy, and dual-gate support toolkits (trust-gate allowlist + MCP tool_flags) including paste restores - without widening to admin/automation tools.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/public-support-bot-ops sha256:3887408ddcea0cbf; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Public Support Bot Ops

## When to use

Load for **public** Discord support-agent ops when the bot:

- “stopped working” / “got shut off” / “needs 24/7” but may still be connected
- refuses tools users expect (`paste`, wiki, FAQ) with “restricted”
- needs a support-only toolkit restored without granting terminal/browser/admin tools
- had a hardening pass that broke public replies or tool access

For full Nyx path map and CLI, also load `nyx-management`. For deep hardening / SOUL / hook design, load `public-support-hermes-bot-hardening`.

## Diagnostic order — “bot is down”

Do **not** restart first. Verified Nyx 2026-07-28: unit active, Discord connected as NyxChan; real break was ACL + missing allowlist entry.
1. **Unit** — `systemctl is-active <service>` (Nyx: `veltsupport.service`). If crash-loop, check root-owned files under `HERMES_HOME` before blaming model/config (see hardening skill).
2. **Discord connect** — gateway log: `Connected as …` / `discord connected`.
3. **Access flood** — `Unauthorized user … on discord` while connected = **policy lockout**, not downtime.
4. **Public allow policy (structure-only, never print secrets)**
   - Intended public support shape:
     - `DISCORD_ALLOW_ALL_USERS=true`
     - channel gate (`DISCORD_ALLOWED_CHANNELS` / free-response = support channel only)
     - `DISCORD_REQUIRE_MENTION=true`
     - `DISCORD_ALLOW_BOTS=none`
   - `ALLOW_ALL=false` **without** `DISCORD_ALLOWED_USERS` / pairing store → Hermes default-denies **everyone** (including owner). Looks dead.
   - “Secure-public” hardening that only flips allow-all off is a footgun. Keep channel/bot/mention gates; do not re-lock all users unless an explicit user allowlist is set.
   - Align `bootstrap_env.py` (or equivalent) defaults with the public allow-all intent so re-bootstrap cannot re-lock.
5. **24/7** — service `enabled` **and** unit `Restart=always` (not only `on-failure`). Clean exits otherwise stay down. After unit edits: `daemon-reload` + restart + `systemctl show -p Restart,ActiveState`.
6. **Tool restricted while chatting** — dual-gate section below.

## "It gave a bad answer" is a different outage class

An active unit, a connected gateway and a non-error reply can still be a total
failure. Read the turn log BEFORE touching config — the `reason` field names which
failure it was, and the classes have completely different fixes:

| `reason` | Meaning | Where to look |
|---|---|---|
| `provider:<status>` with **0 rounds** | No model call completed. Config or transport, not capability. | Route: effort vocabulary, credential pool, timeout vs deadline |
| `empty` after many rounds | Model tool-looped to the cap and the cap returned its tool-call-only completion | Round cap + final tools-disabled request |
| `ok` but the reply is a promise or a deflection | The pipeline accepted a non-answer | Announcement detector, grounding |
| `ok`, reply says "could not reach the database" | Backend failure reported as absence | Postgres log — usually a missing grant |

**A user-facing "technical problem" string means the turn died, not that the model was weak.**
Grep the journal for the `provider call failed` line before reading the reply as a judgment
about model quality; a 400 on a config field produces the same generic apology as an outage.

**When the owner says the data is wrong, verify the data before the prose.** "Offline is
invalid, it's online" and "the item exists" are ground-truth claims that outrank any code
reading. Reproduce against the source — the live API, the DB as the service's own role, the
server's own status endpoint — and only then look at the pipeline. In this class the bug has
twice been reported by the owner correctly while the code looked right.

**Establish WHICH store is authoritative before changing the reader, because a stale
registry makes a correct report look like a bug.** The reporter saying "it does not see the
new server" can be literally true while the reading code is faultless: two registries had
drifted, and the one being read was missing a row AND carried a stale port for an existing
row, so one lookup produced both "blind to the new thing" and "wrong address for an old
thing". Enumerate every candidate source first — the service's own public endpoint, its
on-disk store, the DB the reader uses — and compare row counts and one or two key values
before touching code. A stale file lying around (`data/*.db` last written months ago) will
send you down the wrong path; check mtime and the running service's actual `EnvironmentFile`
to learn which store is really live. The endpoint the owner "will add" often already exists
and already answers anonymously — verify with one unauthenticated request before building a
duplicate.

**A tool that reports absence after a port is missing a branch, not broken.** Ported
integrations drop the fallback chain first (external status APIs, alternate encodings,
degraded-mode returns), and the dropped branch surfaces as `offline` / `0 players` / `no
results` rather than as an error. See `service-performance-optimization` → "A port must carry
every branch".

## Dual-gate support toolkit

Public support bots are **support-only**. Do not add terminal, browser, file write, `delegate_task`, or admin tools to fix a missing support tool.

Every public tool needs **both** gates (and, on the standalone Python Nyx, a third):

| Gate | Where (Nyx) | Failure symptom |
|---|---|---|
| Trust-gate allowlist | `config.yaml` → `trust_gate_public.allowed_tools` **and** plugin defaults in `plugins/trust-gate-public/`; standalone PyNyx: `nyx/guard/trust_gate.py` `allowed_tools` | `blocking tool=<name> (not on allowlist)` |
| MCP / backend flag | `venary_beta.velt_mcp_config.tool_flags` (bools only) via loopback MCP; standalone PyNyx: the `tools/index.js` REGISTRY entry and its `requires_flag` | audit row `allowed=f, deny_reason=tool_disabled`; or the tool 404s |
| **Model-visible catalogue** (standalone PyNyx only) | `nyx/mcp.py` `TOOLS` tuple **and** the name in `nyx.yaml`'s tool list | the bot SAYS the tool is unavailable, the audit shows **no call at all** |

**Trust the audit over the bot's prose.** "That tool isn't available on this channel" is a
config gap, not a capability answer — check `velt_mcp_audit` for a call before believing it.
Each gate fails with its own signature, so read the symptom before editing anything.

### Paste (canonical example)

Verified 2026-07-28:

- MCP `tool_flags.vonix_paste=true` and Venary `paste.js` (paste.rs) already live
- Plugin registered `vonix_paste`
- Trust-gate allowlist **omitted** it → `blocking tool=vonix_paste (not on allowlist)`
- SOUL already instructed “use paste for long answers” → model called a blocked tool → user: “Paste tool is restricted?”

**Restore recipe**

1. Backup config + trust-gate plugin under `/opt/veltsupport/backups/…`.
2. Add `vonix_paste` to `allowed_tools` **and** the plugin default frozenset (so defaults cannot drop it later).
3. Confirm MCP flag true (keys/bools only; no secrets).
4. **Owner-authorized effect gate:** configuration edits, service restarts, MCP/backend writes, and public cutovers require separate named owner authority. Without that authority, inspect only and report the exact blocked action; do not mutate live state.

Canonical support surface: MC status/players/mods, wiki/FAQ/recipes/items, site map, discord rules/channels, recommend/compare, **paste**, write-only notepad, `web_search` / `web_extract`.

For complete public-bot dual-gate recovery detail, the intended reference is unavailable in this installed tree. **STOP** before relying on it; preserve the two-gate allowlist + backend-flag rule and the support-only boundary above.

## Voice: endpointing must be wall-clock, not frame-driven

Close a Discord voice agent's utterance by WALL TIME, never by counting inbound frames.
`songbird::VoiceTick` gives `speaking` (SSRCs with a packet this tick) and `silent` (all
known SSRCs not speaking). Reading only `speaking` means a speaker whose packets stop —
Discord noise suppression, packet loss, client hiccup — produces NO frames, so a
frame-counting VAD freezes and its utterance never closes. The owner reports this as
"sometimes it does not hear me." Arm a per-speaker deadline on every speaking frame and
sweep it from a timer tick.

Group channels need three properties that single-speaker testing hides:

- **deadlines must be per speaker**, or one person going quiet cuts another's sentence;
- **reclaim the idle BUFFER, never the speaker IDENTITY.** Freeing a speaker's slot by
  also deleting their SSRC→user binding makes the bot permanently deaf: that binding is
  the only thing that attributes a frame, so every later frame fails the lookup and is
  dropped with no log. Release identity ONLY on disconnect. A map entry is a few bytes
  and is bounded by the speaker cap; trading hearing for it is catastrophic;
- **cap truncation must be logged and counted.** A round that truncates while its own
  doc comment claims the overflow is "reported" loses questions with no trace.

When a speaker cap must drop someone, keep the NEWEST questions, not the oldest.

**Play a streamed reply as ONE track, never one track per chunk.** A provider that streams
audio sends many chunks for a single utterance; queueing each chunk as its own playback
track makes the mixer play them simultaneously and the user hears screaming distortion —
not an error, and not something the logs flag. Concatenate the turn's chunks and enqueue
exactly once. A turn is one utterance; there is nothing to interleave.

**Measure an audio complaint before calling it a format bug.** Peak, RMS and clip-percentage
distinguish "chunks mixed together" (energy multiplies, RMS jumps ~12 dB) from "wrong
sample rate" (playback at wrong speed/pitch), and take one pass. Run
`scripts/audio_distortion_triage.py`; do not reason about resamplers from the symptom.
Buffering the whole turn does delay the first word until generation finishes — state that
trade openly rather than shipping latency the owner has to discover.

See `references/gemini-live-backend.md` for the provider-side protocol detail.

## Restart and deploy domains

| Change | Restart |
|---|---|
| Bot config / trust-gate / tool plugin / `.env` policy | support service (`veltsupport`) |
| MCP tool JS / `tool_flags` DB | backend (`venary`) + recheck MCP health |
| `nyx.yaml` — any voice or agent key, split topology | **both** `nyx` and `nyx-voice` |
| `crates/nyx-discord`, `nyx-cli`, `nyx-core` source | gateway binary (`nyx`) |
| `crates/nyx-voice` source | worker binary (`nyx-voice`) |

**Config is read ONCE at process start, so restarting only the gateway leaves the worker
on the old config.** Restarting `nyx` alone looked like a completed backend flip while the
worker kept answering with the previous backend; the only symptom was that the new
behaviour never appeared, and rounds still logged the old code's fields. Restart both, then
confirm each unit's `ActiveEnterTimestamp` is NEWER than the config file's mtime — that
comparison is the check, not the restart command's exit status.

**Never assume a change is "worker-only" because the last few were.** Anything under
`nyx-core` (config structs, validation, blockers, defaults) also lands in the gateway
binary. Build both, compare both hashes against what is deployed, and install every binary
that differs. Shipping only the worker while the gateway still carried an old validation
rule left a config value the worker supported being *refused at startup* by the gateway —
a flip would have taken voice down instead of switching it.

## Editing the Nyx-rs tree

**A string present in a built binary is not proof the feature is wired.** `strings binary |
grep <constant>` proves the constant compiled in, not that anything calls it. A notice
whose text shipped while no code path invoked it compiled, deployed and did nothing — and
the grep "hit" made it look verified. Prove the CALL SITE: read the caller, or add a
structural test asserting the call appears inside the right function body. A test that only
asserts the outcome ("audio was queued", "a message was posted") passes on code that never
reaches that path.

**Validate every anchor in a scripted patch BEFORE writing any of them.** A patch script
with several edits that asserts-then-writes as it goes leaves the earlier edits applied
when a later assertion fails; re-running "only the remainder" then ships half a change that
compiles cleanly. Either collect all replacements first and write once, or re-run the whole
script. The partial edit is dangerous precisely because it builds.

**When a new test fails, suspect the test before the code.** A test written alongside a fix
encodes your current mental model, so it is as likely to be wrong as the implementation.
Re-implementing the production loop inside the test proves the approximation, not the code;
inline arithmetic that comes out "impossible" usually means the assertion direction is wrong.
Confirm the test is meaningful by forcing the KNOWN-BAD behaviour and watching it fail, then
restoring and watching it pass — a test that has never been red is an untested test.

**Pass the clock in; never read one inside a unit under test.** A function calling
`Instant::now()` internally cannot be tested for deadline or timeout behaviour, which is why
endpoint logic takes `now: Instant` as a parameter. Widening such a signature breaks every
test call site at once — grep the whole tree for the method name before changing it, and
update the fixtures in the same commit rather than discovering them on CI.

**Restore from a pre-image taken for ONE change, and you silently revert every later one.**
A backup exists as a rollback for the edit it preceded, not as a snapshot of the current
desired state. Restoring a config backup captured before a later unrelated fix quietly undid
that fix — and the only symptom was a notice appearing in the wrong channel, which looked
like a new bug rather than a reverted one. Before restoring any pre-image, search it for
every key you believe is live (channels, backend, allowlists, enable flags) and diff those
against the current file; if the pre-image predates changes you want to keep, re-apply those
after the restore, or rebuild the target state from the current file instead of restoring.

**Apply related config changes in ONE edit and ONE restart.** Every restart drops voice and
re-posts the join/leave notices, so a second restart for a second key is a second
interruption the owner sees. Compose the full desired change, back up once, write once.

**Verify a notice went to the right PLACE, not that it was posted.** `posted the participant
notice` is a success line for the send, and it is equally true when the message landed in a
general channel instead of the channel participants are actually in. Read the channel id off
the log line and compare it to the configured voice channel before calling it done.

**When a tool schema advertises a field the lane never returns, fix the lane.** A model
told it has data it does not have either hedges or invents, and the defect hides because
everything compiles. Compare each tool's DESCRIPTION against its actual payload when a
capability question comes back empty; the data usually already exists in a column the
query never selected.

**A unit test proves your BELIEF about a payload; only the live service proves its shape.**
Parse tests written against a payload you constructed all pass while the real endpoint
returns something different, and the failure is silent: the parser skips every entry and
yields an empty list rather than erroring. Measured case — a server registry had no `port`
key at all (the port was embedded in `address` as `host:25589`), so a parser looking for
`port` returned zero targets against eight green unit tests. Always capture one real
response first (`curl … | python3 -m json.tool`), build the fixture from THAT, and keep a
gated integration test (`NYX_*_IT=1`, skipped when the service is absent so CI does not
fail) that asserts the live call returns the expected rows. When splitting a `host:port`
string, pass the HOST to anything that resolves a name — a port-suffixed host fails DNS and
surfaces later as "every server offline", not as a parse error.

**Measure the cost of a source before calling a change an optimization.** An endpoint that
looks like a cheap lookup can ping every downstream target per request — measured 2.06s
against 0.6ms for a trivial route on the same service, a 3000x difference that a response
time you never took would have hidden. Any source costing hundreds of milliseconds belongs
on the existing background refresher into its TTL cache, never on the per-turn path; a
question then reads a warm snapshot and pays nothing. Say which path the cost lands on,
because "reads the live API" is a latency regression when the API does work per call.

**A fallback source must fail to the OTHER SOURCE, never to an empty result.** When a
lookup has a primary and a fallback, an unreachable primary that returns `[]` is worse
than a stale list: an empty list reads to the model as "there are none", so the bot
confidently denies that servers (or items, or pages) exist. Fall through to the secondary
source, log which one answered, and treat "primary returned nothing usable" as a failure,
not a success.

## Safety

- Never print credential values; policy knobs and flag **names/bools** only.
- Do not weaken the trust gate “to make a test pass.”
- Preserve localhost-only MCP boundaries.
- Owner-facing reports: pass/fail, evidence, files, blockers — not process narration.

## Completion criteria

- Outage class identified (dead unit vs unauthorized flood vs dual-gate block).
- Public allow policy and/or toolkit fix applied with backup.
- Verify script passes; service active; Discord connected when expected.
- 24/7: `enabled` + `Restart=always` when required.
- Support-tool restores proven from allowlist + flag state (and ideally a real tool-complete log), without dangerous tools on the public list.

## References

The historical dual-gate recovery reference is unavailable in this installed tree. **STOP** before relying on it; preserve only the support-only and two-gate rules above. No local-looking reference path is advertised here.

## References

- `references/gemini-live-backend.md` — the Gemini Live backend: protocol traps, the
  attribution-vs-transport split, one-track-per-turn playback, and the documented flip
  procedure.
- `scripts/audio_distortion_triage.py` — peak/RMS/zcr/clipping metrics that separate
  "chunks mixed together" from "wrong sample rate" before you touch a format.
- `references/guardrail-patches.md` — prompt-injection / guardrail patches for the public bot.
- `references/vonix-paste-tool.md` — the `vonix_paste` tool: long content to a public paste.
