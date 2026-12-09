# Tool-call efficiency and the fleet toolkit

The single most expensive pattern in agent work is **N independent MCP calls to do one logical operation across N servers.** The fix is one shell call to a script that does the same logical operation against N servers using parallel REST.

This reference documents what shipped, when to use it vs the raw MCP tools, and when to build new subcommands.

## What shipped

| Subcommand | Purpose | Replaces | Status |
|---|---|---|---|
| `fleet survey` | Filter and tabulate mod jars across the fleet | N× `list_files` + manual regex on persisted output | shipped 2026-06-30 |
| `fleet deploy` | Atomic multi-server jar swap (upload/delete/verify) with optional announced restart | ~5× `list_files` + `upload`/`delete` + `power` + `read_file` PER server | shipped 2026-06-30 |
| `fleet broadcast` | One console command verbatim to N matching servers | N× `send_console_command` | shipped 2026-06-30 |
| `fleet verify-boot` | Post-restart PASS/FAIL across the fleet — single line per server | N× `read_file` of 200-500KB logs that hit context cap | shipped 2026-06-30 |
| `fleet log-grep` | Cross-server regex search with context windows | N× `read_file` + per-server grep | shipped 2026-06-30 |

All five share `scripts/pterolib.py` (panel discovery from `~/.hermes/config.yaml`, REST helpers, server enumeration, parallel-map, table formatting, `EXCLUDED_SERVER_IDS`).

All five share `scripts/fleet` — the bash wrapper that sources `~/.hermes/.env` into a subshell before exec'ing python. Secrets never enter the agent's shell environment.

## Decision rule — when to use what

```
SINGLE-SERVER reads / writes:    mcp_pterodactyl_*    (live, interactive)
MULTI-SERVER reads / writes:     fleet ...            (parallel REST, scriptable)
ONE-OFF debugging on one server: mcp_pterodactyl_*    (cheap, no script needed)
ANY repeated cross-server pattern: build a new fleet subcommand
```

The threshold to write a new subcommand is **roughly 5+ MCP calls saved per use** AND **the pattern recurs at least 3 times across sessions**. Below that bar, the build cost dominates and you should just batch the MCP calls.

## The persisted-output regex trap (why naive parsing of `/tmp/hermes-results/*.txt` fails)

When an MCP tool result exceeds the inline budget, Hermes saves the full payload to `/tmp/hermes-results/<tool-call-id>.txt` and gives the agent a small preview. The persisted file is JSON with **escaped** quotes: `\"name\":\"foo.jar\"`.

A naive regex like `r'"name":\s*"([^"]+)"'` matches **zero** entries — the literal `"` doesn't appear, only `\"`. The agent sees an empty result and concludes "no mods installed", when reality is 600+ jars per server.

Three correct paths:
1. **Use `fleet survey`** — it goes to the live REST API and uses `json.loads`. Never touches the persisted file. Recommended for any "what mods are on which server" question.
2. **Use `json.loads` on the persisted file** after `re.sub(r'\\\\"', '"', content)` to unescape — viable but error-prone.
3. **Use a tolerant regex**: `r'\\\?"name\\\?":\s*\\\?"([^"\\\\]+\\.jar[^"\\\\]*)\\\?"'` — matches both escaped and unescaped variants.

Memory recorded this on 2026-06-30 after burning ~6 turns on a misleading "fleet has no VSU installed" diagnosis.

## `fleet log-grep --tail-bytes` semantic

`--tail-bytes` (default 512 KB) inspects the LAST N bytes of the log file. For a 7 MB `latest.log` after hours of runtime, that's only recent activity — **boot phase is invisible** unless you raise the cap.

**Boot-time forensics**:
- `fleet verify-boot` is the right tool. It pulls `latest.log` differently (via `api_get_text` which respects server-side 256KB cap) and has explicit "boot completed" semantics with `--expect 'Done \('` defaults.
- Or pass `--also-log /logs/2026-06-30-1.log.gz` to `fleet log-grep` once the boot has rolled into the dated logs.

**Recent activity** (last few minutes of runtime):
- `fleet log-grep` with default `--tail-bytes` is correct.

This is a real footgun — the tool silently returns 0 hits for a pattern that IS in the file but lives outside the tail window. Documented here because the pattern is common ("did VSU 1.6.0 boot?") and the workaround is non-obvious.

## Adding a new subcommand

If you find yourself building the same `for server in fleet: ...` loop in a script for the third time, promote it to a subcommand:

1. Write `scripts/fleet_<verb>.py`. Import everything from `pterolib`.
2. Add a case to `scripts/fleet` (the bash wrapper):
   ```bash
   <verb>) exec python3 "$DIR/fleet_<verb>.py" "$@" ;;
   ```
3. Add a row to the table at the top of this reference and to the SKILL.md fleet toolkit section.
4. Smoke-test against the live fleet with `--dry-run` first if the subcommand mutates state.

The 5-tool consistency to maintain:
- `--servers all|<panel>|<csv-of-ids>` selector
- `--filter <substr>` on server name
- `--max-workers N` (default 8)
- `--json` for machine output
- `--dry-run` for any mutating subcommand

## Anti-pattern: don't rebuild the MCP tools as REST scripts

The temptation: "if MCP is slow, I'll skip it entirely and curl Pterodactyl directly." Don't.

- Single-server interactive work via `mcp_pterodactyl_*` is fast (one HTTP under the hood, no subprocess overhead) and the result lands inline in the conversation.
- The fleet tools win because they fan out, not because REST is faster than MCP.
- The MCP path has discovery (`mcp_pterodactyl_list_servers`) and consistent error formatting. Don't re-implement what's already there for one-shot calls.

The right division of labour:
- **MCP tools**: interactive, single-server, "what's happening right now on Berk?"
- **Fleet scripts**: batch, multi-server, "what's the VSU version on every server?"
- **Reach-for-MCP-from-scripts**: never. Scripts use REST directly; MCP is for the agent.

## Cleanup decisions made (2026-06-30)

The subagent cleanup wave touched the legacy `/root/.hermes/scripts/` directory:
- `ptero-fleet.py` (hyphenated) deleted as a duplicate of skill's `ptero_fleet.py` (underscored).
- `vg_restart_all.sh`, `vg_countdown_tellraw.sh`, `tc_shanks_*.sh`, `tc_shankz_pardon.sh` — deprecated-in-place with a top-of-file header pointing at the new replacement (`fleet deploy`, `fleet broadcast`, or VSU v1.6.0's `/ban`/`/tempban`/`/pardon`). Files KEPT so any old reference still resolves, but operator behaviour is to ignore them.
- `safe_restart.py` kept (still useful for empty-server immediate restarts; `announce_restart.py` covers player-present windows).
- `upstream_geckolib_mention_check.sh` kept (referenced by an active cron job `6ef8bca41fd1`).

If the legacy `vg_restart_all.sh` etc. are touched again in a future cleanup, the rule is: KEEP unless every active cron job + skill reference has been re-pointed.
