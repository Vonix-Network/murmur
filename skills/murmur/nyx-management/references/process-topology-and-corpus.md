# Nyx process topology, corpus loading, and MCP ownership

Use when asked why Nyx runs more than one process, whether the MCP should be ported into the
Rust binary, what the corpus costs, or how to make Nyx lighter. Measured on the live box.

## The units and what each is for

| Unit | `ExecStart` | `NYX_TURN_SOURCE` | Turn log | Purpose |
|---|---|---|---|---|
| `nyx` | `nyx-rs serve` | `discord` | `turns.jsonl` | the public Discord bot |
| `nyx-control` | `nyx-rs control` | `admin` | `turns-admin.jsonl` | loopback HMAC control API for the Venary admin UI |

Both are the **same binary**; the two processes the owner sees are two subcommands, not two
artifacts. Check `/opt/nyx/bin/` for a stale second binary before explaining process counts —
a retired staging artifact can sit there unreferenced by any unit or script. Diagnose by
grepping the unit files rather than assuming:

```bash
grep -rln '<name>' /opt/nyx /etc/systemd 2>/dev/null
```

No hits means it is dead weight. Move it to `/opt/nyx-backups/` rather than deleting, so
rollback stays possible, then confirm `/opt/nyx/bin/` holds exactly one runtime binary.

## Corpus cost and the deferred/warm pattern

`WikiRecall::load()` rebuilds the whole index in every process that constructs a pipeline.
Measured: **5,766 pages**, 7.9 MB of text, ~5.0 MB of postings, **24.9 MB RSS of a 37.1 MB
process (67%)**, base process 12.2 MB. Two units therefore held two copies of one corpus.

The control plane almost never needs it — it serves readiness and config edits, and only
`/chat` reads the wiki. So it constructs a **deferred** corpus: nothing is built at startup,
a background thread warms it at boot, and the first `/chat` after a restart answers at warm
speed.

**Deferring alone is a regression:** the first request then pays the build inside its own
turn — measured **21.4 s** against `turn_deadline_s: 90`, a player-visible stall after every
restart. Background warming brought it to **0.45 s**. Always re-measure
first-request-after-restart latency, not just boot RSS.

Keep `count()` returning 0 for an unloaded corpus but add an `is_loaded()` predicate — a
readiness check must not read "not loaded yet" as "the corpus is empty", which this module
treats as a fatal degradation.

Full method for this class of work: `service-performance-optimization`.

## MCP ownership: Venary (Node) owns 19 tools, and that is deliberate

`:3199` is `node server/index.js` in `/var/www/VenaryService` (`venary.service`).

| Lane | Tools | Served by |
|---|---|---|
| local markdown | 5 — `wiki_search`, `wiki_get`, `paste`, `paste_article`, `format` | in-process |
| Postgres knowledge | 6 — `item_search`, `recipe_search`, `where_find`, `quests`, `modpack_mods`, `faq_search` | in-process |
| MCP | 19 — servers/status/players, mod search+info, site map, Discord channels/rules, tickets, paste service, changelog, compare/recommend | Venary |

**Do not port the MCP into the Rust binary on a latency premise.** Measured p90s put the
seconds in the backends, not the transport: `player_averages` 8,404 ms (Pterodactyl pings),
`recipe_search` 2,379 ms, `item_search` 1,734 ms (Postgres FTS), `wiki_search` 65 ms
(in-process BM25). Replacing a loopback HMAC call with an in-process call removes
microseconds, keeps every backend round-trip, and adds a second runtime's memory. The honest
framing: a loopback dependency is cheap, and a Venary outage degrades 19 tools while 13 keep
working — the right failure mode for a public bot.

The real gap is that the 19 MCP tools have **no per-tool readiness coverage** (`check` reports
a count, not reachability). If asked to improve this, propose a probe that calls each tool
once and reports which resolve, rather than a port.

## Where the latency actually is

Across 581 Discord turns: **tool time 44.1%, model time 55.9%**; elapsed p50 3.84 s, p90
35.1 s. Rounds are bimodal — **335 turns (58%) take exactly 1 round**, 100 take 6–12, two are
pathological. `nyx-rs bench` puts the in-process hot paths at **0.2–10.5 µs**, so nothing in
the Rust hot path is worth optimizing.

Ranked levers, measured:

1. **Cut rounds.** Every extra round re-sends the transcript: ~2–3 s and tens of thousands of tokens.
2. **Make formatting cost zero rounds.** `vonix_format` as a *tool* adds a round to every list
   answer — the opposite of fast. A deterministic in-process renderer costs µs.
3. Cache `player_averages` (already 30 s-cached for status).
4. One `EXPLAIN` pass on `item_search`'s pack filter.

## Merging the two units

Merging is the correct answer to duplicated corpus memory (~35 MB, versus ~25 MB for a
custom shared-format cache that costs far more code), but check three things first:

- `Cargo.toml` sets **`panic = "abort"`**. Merged, one panic drops the bot and the admin API
  together. Put the control HTTP server behind its own error boundary, or accept it explicitly.
- Sessions and the rate limiter already namespace per surface (`web:<id>` vs the platform id),
  so a web visitor cannot collide with or exhaust a player's quota. Confirm before merging.
- `Pipeline::record()` hardcodes `into_record("discord")`; a merged process must take the
  source from `Incoming.surface`, or every admin turn is logged as a Discord turn.

Retire the old unit by **disabling**, not deleting, so rollback is one command.

## A self-editing message: one block, coalesced, and the answer lands in it

A per-round progress indicator for a slow turn is ONE message created on the first report,
edited thereafter, and finally **replaced by the answer** — not one message per round. This
is the right answer for a p50 ~12 s / p90 ~57 s turn whose generation is only 1-4 s (see
`turn-loop-budgets.md`); token streaming decorates the fastest part.

- **Throttle to the platform's edit budget, and coalesce to the LATEST text.** Discord allows
  roughly 5 edits per 5 s per channel; tools finishing together would be rate limited and
  freeze the block. Keep only the newest pending line — a QUEUE replays stale statuses after
  the work has already moved on.
- **Never throttle or coalesce the finish.** The answer appears the moment it exists.
- **`finish` returning "written" must mean the edit SUCCEEDED.** Returning true after a failed
  edit makes the caller skip delivery and the reply is silently DROPPED. A must-use lint on the
  ignored `Result` is what caught this.
- **If no block was ever created, POST the answer** rather than dropping it — losing a reply
  to a cosmetic failure is far worse than a missing progress line.
- **Carry the per-turn sink in a task-local, not a struct field.** The pipeline is shared
  across concurrent turns, so a field races: turn A's "checking who is online" can land in
  turn B's message. Each turn already runs in its own spawned task — exactly a task-local's
  scope.
- **The transport owns message identity; the pipeline owns the text.** The handler holds no
  REST client, so pass a per-message handle carrying only report/finish rather than exposing
  the whole REST surface to the pipeline.
- **Map tool ids to player language.** `vonix_mc_player_averages` means nothing to a player;
  "checking player counts" does. Unknown ids get a generic verb, never a raw id.

## Reporting resource usage to the owner

Report per-unit `MemoryCurrent`/`CPUUsageNSec`/`NRestarts`, per-process RSS, corpus and log
sizes, and turn/token aggregates by day. Do not present Postgres RSS *sums* as unique memory
— 134 backends each count the 256 MB `shared_buffers` segment. Check `free -m` before calling
a saving a rescue; on this box Nyx's 75 MB is not what fills memory, and both units are idle
(~1 s CPU since boot).
