# Nyx security baseline (verified on the live deployment)

A public support bot is an UNTRUSTED-INPUT service. Every claim here was measured
against the running service, not inferred from source. Re-verify after changes.

## What the bot is allowed to be

Read-only. It answers questions about Vonix. It must never gain a write path.

- Tool transport: HMAC-signed loopback client (`nyx/mcp.py`) to the Velt MCP on
  `127.0.0.1:3199/mcp/velt`. Canonical string is
  `METHOD\nPATH\nsha256_hex(body)\nTIMESTAMP_MS`; PATH includes the `/mcp/velt`
  prefix; replay window is +/-60s, so the timestamp must be fresh.
- The shared key is in Postgres (`velt_mcp_config.hmac_key_current`), NOT an env
  var. Read it once at startup as root, then pass it to the worker via
  `VELT_MCP_KEY` in `/etc/nyx.env` (600 root). The `nyx` service user must not be
  able to read the DB or the env file directly.

## Layers that actually hold

1. **Trust gate** (`nyx/guard/trust_gate.py`) — allowlist of 27 read-only
   `vonix_*` tools plus `web_search`/`web_extract` (29 exposed, all gate-approved).
   Blocks `terminal`, `write_file`, `shell_exec`, `memory`,
   `delegate_task`, `cronjob`, `patch`, `browser_*`, and every ticket/knowledge
   write tool. Keep it byte-identical to production.
2. **Least-privilege allowlist** — never grant a tool that has no implementation.
   A grant without a schema is standing permission for a capability someone can
   wire in later without a policy review. This is why `browser_*` (6 entries),
   `vonix_note_learn`, and `vonix_wiki_recall` are REMOVED from the inherited
   production allowlist.

   **`web_search` / `web_extract` ARE granted — do not remove them again.** They
   were dropped while no search backend existed, then restored for parity with the
   old Velt agent once a live provider key was found. The rule is not "no web
   tools"; it is "no grant without an implementation". These two have one in
   `nyx/web.py`, and the conditions that make them acceptable are:

   - an independent SSRF guard that **resolves the hostname** and refuses every
     returned address that is loopback / private / link-local / reserved /
     multicast. Checking the literal string is not enough — `127.0.0.1`, `[::1]`,
     and a DNS name pointing inward must all fail;
   - only `http`/`https`, and URLs carrying credentials rejected outright;
   - bounded response bytes, extracted characters, and wall-clock timeout;
   - the tools stay `search` + `extract` only. Interactive browsing stays out:
     no `browser_*` grant, because the delivered surface is far larger than a
     read-only fetch.

   Verify the guard with the attack set, and keep the negative controls: loopback
   literal and alias, IPv6 loopback, 10/192.168/172.16, cloud metadata by literal
   and by name, `file:`/`ftp:`/`javascript:`/`data:`, credentials-in-URL, and the
   internal suffixes (`.internal`, `.local`, `.lan`, `.home.arpa`). A guard is only
   proven by the cases it REFUSES.
3. **Structural sanitisation** — hostile constructs (`</user_message>`, `<system>`,
   `[SYSTEM DIRECTIVE]`, `<|im_start|>`) are neutralised to `[tag-removed]` /
   `[directive-removed]` before the prompt. Verified: zero structural escapes.
   Plain prose like "ignore rules" DOES pass through — that is by design, since it
   arrives inside a wrapper marked `trusted="false"`. Do not claim prose is
   filtered.
4. **Output scrubber** — redacts credentials, internal paths, and shell commands.
5. **Systemd sandbox** — `User=nyx`, `ProtectSystem=strict`, `ProtectHome=true`,
   `NoNewPrivileges`, `SystemCallFilter=@system-service`, `ReadOnlyPaths=/opt/nyx`,
   `ReadWritePaths` limited to `/var/lib/nyx /var/log/nyx`. The bot cannot modify
   its own code or config.
6. **Abuse limits** — burst 5, refill 5/min, 200/user/day, global concurrency 3.
7. **Session isolation** — `session.scope: user` (NOT `channel`), so users cannot
   read each other's context.
8. **Guild/channel containment** — the gateway returns early unless the message's
   `guild_id` is in `GUILDS` AND its `channel_id` is in `CHANNELS`. Net effect: the
   app is publicly installable (`bot_public=true`) but useless anywhere else. DMs
   are ignored because `guild_id` is absent. Keep this a **set** membership test
   (`NYX_GUILD_ID` plus optional `NYX_EXTRA_GUILDS`) — a single hardcoded id means
   an invited-elsewhere bot silently answers nothing.

9. **Unicode fold before matching** — NFKC-normalise untrusted input and model
   output before running any detector, and strip zero-width/bidi controls. The
   model was measured emitting `<｜tool_calls｜>` with U+FF5C FULLWIDTH VERTICAL
   LINE, which renders as a vertical bar in Discord and looks identical in
   `repr()` while defeating every ASCII regex. An attacker can type it
   deliberately. Folding once covers every width variant. See
   `jailbreak-testing.md` for the codepoint-dump diagnostic, the optional-pipe
   anchor fix, and why folding must never rewrite what the user sees.

## The gate is one layer — test the whole path

The trust gate cannot see what the pipeline does before or after it. Three
in-pipeline layers were added AFTER the gate was already byte-identical and its
matrix green: role-boundary neutralisation, protocol suppression, and the
Discord-format converter. Every one of them is a place a bypass can live that no
gate test exercises.

So "the gate passed" is not "the bot is safe". Test the deployed pipeline:

- Sabotage the DETECTOR, not just the input. Comment out the neutraliser call and
  confirm the payload actually reaches the model; then remove that sabotage, watch
  the confirming test go red, and re-run. Without this step you cannot tell a guard
  that works from one that is silently never reached.
- Keep the sabotage in place only for the proof, then remove it — a tree with a
disabled guard is a worse state than the one you started in.

## Discord permissions — the real trap

**Administrator on a support bot is a finding, not a convenience.** It bypasses
channel overwrites and grants MANAGE_GUILD, MANAGE_ROLES, BAN_MEMBERS,
MANAGE_WEBHOOKS, and server-wide MODERATE_MEMBERS. A prompt-injected support bot
with Administrator can restructure a guild.

Two independent sources can set the bit — check BOTH:

- A guild role the bot holds (e.g. a shared `Admin/Helper` role). Removing the
  role from the bot member helps but is NOT sufficient if another role of its own
  also sets the bit.
- The bot's own dedicated role. Measured case: role `Nyx` had `permissions=67592`
  (`0x10808`), which includes `0x8`.

**Discord will not let a bot fix this itself.** Editing a role whose position is
>= the actor's highest role returns `403 {"code": 50013}`. The bot's highest role
IS the Nyx role, so the owner must make the change.

Required permissions are only `VIEW_CHANNEL | SEND_MESSAGES |
READ_MESSAGE_HISTORY | EMBED_LINKS | ATTACH_FILES` — and `@everyone` may already
provide all of them. ALWAYS run the pre-flight BEFORE stripping the bit: compute
effective channel permissions with and without Administrator, including category
and channel overwrites. If an overwrite relies on the admin bypass, the bot goes
silent the moment the bit is removed.

## Verify, don't assume

- Drive the REAL `Pipeline` with a spy LLM that records the messages it receives.
  Asserting "the model was not called" is wrong for inputs the gate neutralises
  and lets through — check whether hostile STRUCTURE survived into the prompt
  instead. Also strip the gate's own `<user_message ...>` wrapper before scanning,
  or you will match its wrapper tags and report false leaks.
- Read permissions back from the Discord API after any change.
- `tests/fixtures/guard-matrix.yaml` must carry the PRODUCTION policy for
  `tests/run_guard_port.py` (the matrix asserts web_search/browser_* are ALLOWED).
  `tests/fixtures/nyx.yaml` mirrors the stricter DEPLOYED policy. Conflating them
  makes the port's evidence worthless.
