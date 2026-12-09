# Nyx wiki retrieval — the constraints that decide KB authoring

Everything here was measured against the live engine, not inferred from the Python pipeline.
Read this before authoring a large corpus for `vonix_wiki_search` / `vonix_wiki_get`.

## Which store actually answers

| store | reachable by the model? | used by |
|---|---|---|
| `$NYX_WIKI_PATH/**/*.md` (a.k.a. `/opt/veltsupport/wiki`) | **YES** | Rust `WikiRecall` + `FastIndex` |
| `venary_prod.velt_wiki_articles` | **NO** on the live engine | only the Python `pipeline.py` path / eval timers |

`crates/nyx-agent/src/tools.rs` matches `"vonix_wiki_search"` / `"vonix_wiki_get"` to the local
methods *before* consulting `KNOWLEDGE_TOOLS`, and `KNOWLEDGE_TOOLS` does not include the wiki.
`WIKI_SEARCH` / `WIKI_GET` in `crates/nyx-knowledge/src/lib.rs` are therefore dead code on the
Rust path. Writing 25 articles into `velt_wiki_articles` changed nothing for players; the same
content in the markdown tree is served immediately after a restart.

Verify with the boot line, never with a script exit code:

```bash
journalctl -u nyx --no-pager | grep 'local corpus loaded'   # pages= must increase
systemctl restart nyx && systemctl restart nyx-control       # BOTH read the tree
```

## The four constants

From `crates/nyx-agent/src/fastindex.rs` and `AgentConfig`:

| constant | value | consequence |
|---|---|---|
| `tokenize` | split on `[^A-Za-z0-9_-]`, drop len<2 | camelCase is ONE token |
| excerpt `W` | 1800 chars returned | per-hit payload is small |
| excerpt `SCAN` | 8000 chars considered | a fact past 8 KB is unreachable |
| `max_tool_result_chars` | 10000 deployed | `wiki_get` on a big page is truncated |
| `WikiRecall::load` cap | 6000 files, silent | overflow is dropped by sorted path |

### Why camelCase breaks retrieval

Measured on a generated page whose heading was `## AspectualMagicConfig › HealingRain` and row
`| magiculeCost | 5000 |`:

```
query   : what is the magicule cost and cast time of healing rain
heading : aspectualmagicconfig, healingrain
row     : magiculecost, 5000
overlap : NONE — on every content word
```

The fix is authorship, not code: put the player's words in the heading and add an explicit
alias line. `*Also called: rimefang drake, rime fang drake, rimefangdrake*` restores overlap
immediately. Confirmed live: the same question went from "couldn't pull a confident answer
together" (8 tool calls) to a correct answer in 0.5 s with zero tool calls.

### Why whole-file size matters even though the index is complete

`fastindex::load` tokenises the entire document — a 200 KB page IS fully searchable, so
consolidation costs nothing in search coverage. What breaks is the return path:

- past 8 KB, the value can never be inside a returned excerpt;
- over 10 KB, `wiki_get` returns only the head.

Chunk size sweep (7 reference docs), reachability = does SOME chunk's excerpt contain the
answer value:

| target chars | files | largest page | >8 KB | reachable |
|---|---|---|---|---|
| 1800 | 563 | 1948 | 0 | 8/8 |
| **4000** | **242** | **4135** | **0** | **8/8** |
| 8000 | 118 | 8113 | 18 | 8/8 |
| 9500 | 101 | 9633 | 82 | 7/8 |

**Target ~4000 chars per page** when the filer count matters: every page is fully scannable
and fully readable, and 242 pages fit the 6000 cap alongside a 3,700-page corpus. Pushing to
9,500 both leaves unscannable tails and starts losing values.

### Chunking trap: a section can be bigger than the target

Heading-only chunking of a markdown table can leave a single 26 KB page because one table is
one indivisible block (measured: a 51,791-char evolution table). Split on LINE boundaries when
a section exceeds the target, and repeat the heading in each fragment so the fragment still
names its subject.

## Authoring rules that make content retrievable

1. **Heading = the words a player types**, not the internal identifier. `Healing Rain`, not
   `AspectualMagicConfig › HealingRain`.
2. **Add `*Also called: …*`** with every form a player might type: spaced, hyphenated, joined,
   and the lowercase identifier.
3. **Split camelCase in prose** — write `magiculeCost` and also `magicule cost`.
4. **Spell units both ways**: `100 ticks (5 seconds)`.
5. **One fact per line** so the 1800-char window cannot separate a label from its value.
6. **Keep pages ≤8000 chars**, ideally ~4000.
7. **Do not put anchor scaffolding in a retrieval page.** `<a id="...">` tokenises into real
   content terms; measured at 1,041 anchors that was 5.5% of every token in the file, and it
   inflated the document length that BM25 penalises. Anchor-rich reference docs belong outside
   the indexed tree and are linked from a human-facing index instead.
8. **Do not shadow a typed Postgres tool.** Item/recipe questions are answered from
   `vonix_item_search` / `vonix_recipe_search` with real columns; a prose page competing with
   them makes the model answer from text instead of data.

## Verifying a corpus change

Probe the real engine without touching production:

```bash
# /root/probe_control.sh — sources the service env, own port, own turn log
set -a; . /etc/nyx.env; . /etc/nyx-pg.env; . /etc/nyx-control.env; set +a
export NYX_WIKI_PATH=/path/to/scratch/corpus
export NYX_TURN_LOG=/tmp/probe-turns.jsonl
exec /opt/nyx/bin/nyx-rs control --addr 127.0.0.1:3197 --config /opt/nyx/etc/nyx.yaml
```

`systemd-run --unit=... --collect --quiet bash /root/probe_control.sh`, then sign `/chat`
requests with `NYX_CONTROL_KEY` from `/etc/nyx-control.env` and read the replies. This uses the
deployed binary and the real tool lane while leaving the production corpus, port 3198 and turn
log untouched.

Gates that must pass:

- every page ≤8000 chars (assert on the generated set, not a sample);
- for a set of real player phrasings, ≥1 content-token overlap with the intended page;
- top-1 hit is the intended page for 30 real questions, measured through the tool;
- `wiki_get` returns the whole page;
- boot log page count moved by exactly the number of files added;
- the pre-existing corpus still answers its own questions (same sample before/after).

## Pitfalls

- **Port collision on a probe port reads as a dead service.** A leftover `nyx-rs control` from
  an earlier probe holds the port; the new unit exits `78/CONFIG` with `Address already in use`
  while `ss -ltn` still shows the port LISTENING. Kill the old process (`pkill -f 'control --addr
  127.0.0.1:3197'`), confirm the port is free, then start the unit.
- **`systemd-run` returning immediately is not readiness.** Poll `ss -ltn` for the port AND read
  `local corpus loaded pages=` from the unit's journal; startup takes ~20 s on this host.
- **A probe with only a few pages produces confident false negatives** about everything else.
  Judge recall against a corpus that contains the answer.
- **The restart is on the boot path, not the read path.** New markdown is invisible to a running
  service, and both `nyx` and `nyx-control` load the tree independently.
