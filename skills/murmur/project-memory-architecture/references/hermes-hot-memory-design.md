# Hermes hot-memory design (verified from source)

What Hermes' built-in memory actually is, so a port or replacement is designed
against the real thing rather than an assumption about it. Read the source before
designing: `tools/memory_tool_store.py` (`MemoryStore`), `tools/memory_tool.py`,
`agent/agent_init.py` (`_init_memory`).

## It is a curated notepad, not a retrieval store

Two files, each with exactly one audience:

| File | Holds | Never holds |
|---|---|---|
| `MEMORY.md` | facts about the environment the agent operates in | who the user is |
| `USER.md` | who the user is: persona, preferences | environment facts |

The fork is enforced in the review prompts, because a profile fact written into
`MEMORY.md` reframes every later turn as if it were a machine property, and an
environment fact in `USER.md` reads as a user preference the owner never stated.

Entries are plain text separated by a `§` delimiter on its own line. Plain text
with a delimiter is deliberate: a human edit and a tool write must round-trip, and
an opaque store loses that.

## The budgets are small and character-based

Defaults: **2,200 chars for memory, 1,375 for user profile.** Not tokens —
characters, small enough that the block is cheap on every turn. Configured
per-install, so read the config rather than hardcoding.

## The block shape shows its own fullness

```
══════════════════════════════════════════════════
MEMORY (your personal notes) [42% — 924/2,200 chars]
══════════════════════════════════════════════════
entry one
§
entry two
```

Separator rule, a title, a **usage percentage and exact counts inline**, then the
entries. The agent can always see how full its own memory is, which is what makes
consolidation a decision it can make rather than a surprise.

Empty store renders as an empty string — no header, no zero-state banner. A block
that announces emptiness wastes the budget it is reporting on.

## The whole prefix has an order, and only the top of it is cache-stable

Freezing the memory block is necessary but not sufficient. Everything that sits *before*
the first cache breakpoint must be byte-identical across turns, because one changed byte
at position N invalidates the cache from N onward — you pay full price for everything
after it. Hermes assembles the system prompt as ordered parts for exactly this reason
(`system_prompt_parts()` returns `(prefix, workspace, trailing)` so assembly can place a
cache boundary before the volatile middle).

Order it deliberately, most-stable first:

```text
tool/identity prompt      never changes
core tool schemas         changes only on a config change
skill index               changes only when a skill is added
curated memory block      changes only on promote/demote
════════ cache breakpoint ════════
workspace snapshot        per session
operator instructions     on config
conversation history      append-only, then the turn
```

Three consequences that follow, and each is a real defect when missed:

- **Nothing volatile may sit above the breakpoint.** A timestamp, "current time is X",
  a session id, or a per-turn status line in the system prompt costs a full cache miss
  *every turn*. Volatile context belongs in the conversation, never the system prompt.
- **A note/vault an operator can hand-edit must never feed the prefix.** Reaching the
  model only through a tool result keeps editing free of cache cost; the single
  cache-affecting event is then promotion, which is deliberate and rare.
- **Compaction and mid-history trimming cost a re-read from the cut point.** That is why
  it must be rare and planned rather than a per-turn safety valve.

Assert the invariant instead of hoping for it: hash the text above the breakpoint each
turn and warn when it changes without a known cause. A silent prefix change is a cost
regression nobody notices for weeks.

## The prompt snapshot is frozen at load, not rebuilt per turn
`_system_prompt_snapshot` is captured once when the store loads and served from
the snapshot thereafter; live entries are separate state persisted to disk. The
stated reason is **prefix-cache stability**.

This is the highest-value invariant in the design and the easiest to lose in a
rewrite. A memory block recomputed every turn invalidates the prompt prefix every
turn, turning a cheap cached prefill into a full-price one — so a "better" memory
system that re-ranks on each request can cost more than it recovers. If a design
must re-rank per turn, measure the cache impact rather than assuming recall wins.

## Injection is scanned at write time, because the target is the system prompt

The store runs a strict-scope threat scan on content before persisting it. The
written justification is that memory enters the system prompt, so a poisoned entry
persists across sessions. Treat a memory write as a **system-prompt write**, not a
data write, and gate it accordingly.

## Over budget is a consolidation request, never a truncation

When a write would exceed the budget, the store returns an error carrying the
current entries so the *model* consolidates them. Two details matter:

- Failed consolidation attempts are capped per turn (3), after which the result
  becomes terminal so the model stops looping and answers. A failed memory side
  effect must never block the turn's reply.
- Nothing is silently dropped. Truncating oldest-first is the obvious
  implementation and it is wrong here: the budget is small precisely so that
  running out is a signal to curate, not an occasion to lose a fact invisibly.

## Unreadable and non-round-tripping files refuse the write

Two refusals that prevent silent data loss:

- **Exists but unreadable** (locked, permissions, encoding, filesystem error):
  refuse, because saving from an assumed-empty view would wipe it.
- **Would not round-trip**: content larger than the whole store limit means the
  file holds free-form text written without delimiters by another tool (a patch,
  a shell append, a manual edit). Rewriting it would discard that text — refuse,
  snapshot a `.bak`, and tell the caller to rewrite the file as a clean delimited
  list first.

Both are the same discipline as failing closed on a damaged auth file: an
unreadable input is not an empty input.

## Consequences for a port

- A retrieval-and-ranking design (embed, score, evict) is a **different system**
  from this one. They can coexist as separate layers — curated always-on block
  above, searchable store below — but conflating them yields a notepad that is
  too big to be cheap and a search index that is too small to be useful.
- Carry the cache-stability decision across explicitly. If the replacement rebuilds
  the block per turn, say why and measure it.
- Carry the write-time scan across. A memory system without it is a persistent
  prompt-injection channel that survives every session boundary.
