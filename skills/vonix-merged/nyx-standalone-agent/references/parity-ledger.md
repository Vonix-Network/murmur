# Parity ledger: old Velt Hermes agent vs standalone Nyx

When the owner says "the old agent worked very well, make sure everything is set
up properly", this is the surface to compare. The old agent was a full Hermes
install at `/opt/veltsupport/hermes_home`; the new one is a standalone build, so
parity has to be re-established deliberately rather than inherited.

## Where the old config lived (the audit source)

Old host `root@65.75.200.189`, home `/opt/veltsupport/hermes_home`:
- `config.yaml` — `model`, `fallback_providers`, `toolsets`, `agent`, `web`,
  `browser`, `discord`, `gateway`, `security`, `approvals`, `plugins`,
  `trust_gate_public`
- `plugins/` — `trust-gate-public`, `vonix-minecraft`, `vonix-wiki-recall`
- `channel_directory.json` — the authoritative record of WHICH CHANNELS it served
- `.env` — key NAMES only, never read the values into a transcript

`channel_directory.json` is the most valuable file in the whole audit. It is what
revealed that the old agent served a second community the new one did not.

## Gap table (measured)

| Capability | Old Velt | New Nyx | Action |
|---|---|---|---|
| Web search + extract | `toolsets: [web]`, Tavily | absent | RESTORED (`nyx/web.py`, Tavily) |
| `vonix_mc_uptime` | yes | missing | restored |
| `vonix_mc_peak_times` | yes | missing | restored |
| `vonix_wiki_recall` | yes (own plugin) | absent | fine — `vonix_wiki_search`/`_get` + the local wiki index cover it |
| `vonix_note_learn` | yes | omitted | **deliberately dropped** — it WRITES to the KB; a public user must not mutate curated data |
| `vonix_open_ticket` / `_status` | not used | available upstream | **deliberately not granted** — ticket creation is a real external effect |
| Second community | served | NOT served | generalized (`NYX_EXTRA_GUILDS`) |
| browser toolset | configured | absent | intentionally absent — no implementation, and a public bot should not browse interactively |

## Transferable lessons

- **A key that looks dead may be alive.** The Tavily key was assumed unusable;
it answered HTTP 200 with real results. Always test a credential before
declaring a capability impossible — one curl turned "no web search exists"
into a restored feature.
- **The old host will not accept SSH from the new box.** Move secrets through the
workstation: write to a mode-600 temp file, `scp`, then `shred`. Never echo a key
into stdout, a log, or the transcript.
- **Discord 404 on a guild is ambiguous** (deleted vs. bot-not-a-member) and
cannot be resolved with the bot token. Do not claim a community is gone on a 404;
say the two possibilities and ask, or cross-check with another bot's token.
- **Audit for hardcoded single-guild assumptions.** The single-`GUILD_ID` filter
is a silent-failure trap: invite the bot anywhere else and it answers nothing.
Widen with an explicit optional list, never by removing the filter — the allowlist
is the whole safety property.

## Verification discipline for this kind of work

Re-audit with the live backend, not the source: call `list_tools()` on the MCP and
diff it against the tool schemas the build actually exposes, the trust-gate
allowlist, and the old plugin's tool list. Report three sets — in-old-not-new,
advertised-but-unexposed, and new-not-old — so a deliberate omission can never be
mistaken for an oversight.
