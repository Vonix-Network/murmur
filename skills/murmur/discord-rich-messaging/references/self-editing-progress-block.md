# Self-editing progress block

One Discord message that shows an assistant's work, then becomes its answer. Depth for
the "Show the work in ONE self-editing message" section of `discord-rich-messaging`.

## Why per-round and not token streaming

Measured on a live tool-using bot (turn log, `ok` turns only):

| Turn shape | p50 | p90 |
|---|---|---|
| 1 round (answer only) | 0.05 s | 2.4 s |
| 2+ rounds (tool loops) | 5.3 s | 42 s |
| 3+ tools | 11.9 s | 57 s |

Generation on the same route, measured directly: first token 150–450 ms, a 200-token
answer 1.5 s total, a ~520-word answer 4.1 s total.

So on the turns that feel slow, **the answer is the last 15% of the wait**. Streaming
tokens means watching text appear during the final few seconds of a 40-second turn. Per-
round progress covers the part the reader is actually waiting on, and it keeps working
when the model route changes speed.

## Edit budget

Discord allows roughly 5 edits per 5 seconds per channel. A tool round that fires six
integrations at once produces six near-simultaneous updates, so an unthrottled placer
hits the limit and the message stalls at whatever the API last accepted.

- Interval: ~1.2 s between edits.
- Updates arriving inside the interval are **coalesced to the latest text**, not queued.
  Keeping a queue means the block replays "searching the wiki…" *after* the search
  already finished, which is worse than being quiet.
- The first update is never throttled — there is no message yet, and the reader needs to
  see something immediately.

## State machine

Three actions are enough:

| Action | When | Effect |
|---|---|---|
| `Create(text)` | no message id yet | POST, remember the returned id |
| `Edit{id, text}` | message exists and interval elapsed | PATCH that id |
| `Skip` | message exists, interval not elapsed | remember text, do nothing |

Plus one terminal transition:

- `finish(answer)` → `Edit{id, answer}` when a message exists, else `Create(answer)`.
  Deliberately **not** throttled and **not** coalesced: the answer must appear the
  moment it exists.

## The two bugs that are easy to introduce

**`finish` must report whether the edit landed.** If it returns "handled" after a failed
PATCH, the caller skips its normal delivery path and the reply is lost entirely. Return
`true` only on a successful edit, and on `false` let the caller post normally. A
`Result` you ignore here is a dropped message, not a cosmetic glitch — this is why the
must-use warning on the edit call matters.

**Scope the progress sink per turn, not per process.** A service that handles concurrent
turns and holds `progress: Option<Fn>` on itself will cross streams: the status for one
channel lands in another's message. Each turn typically runs in its own spawned task, so
a task-local (or an explicit request-scoped handle) is the correct home. Set it before
dispatch, not inside the pipeline constructor.

## Placement: text vs message identity

Split the two halves, because they have different dependency constraints:

- **Player-facing text** (tool id → verb, status line, bounding) is pure. Put it in the
  crate both the pipeline and the transport already depend on. Putting it in the pipeline
  crate makes the transport unable to import it; putting it in the transport crate forces
  a backwards dependency. A shared core crate is the only ordering that works.
- **Message identity and throttling** (message id, last-edit instant, coalescing) needs
  the REST client, so it belongs with the transport.

When the handler does not own the REST client, do not hand it the whole REST surface to
report progress. Pass a small per-message handle exposing only `report(line)` and
`finish(answer)`, constructed by the gateway for each inbound message.

## Verifying it without posting to a live channel

The progress path only fires on a real inbound message, so a unit test of the placer
alone does not show the sequence a turn produces. Drive a **simulation** that applies a
realistic round sequence against a fake channel:

```
report "searching the wiki (+1 more)…"  -> posts=1 edits=0
report "reading pages…"                 -> posts=1 edits=0   (throttled, coalesced)
report "finding where to get it…"       -> posts=1 edits=1
finish "- **Flame Dragon** / - Dragon: …" -> posts=1 edits=2  (edited_in_place=true)
```

Assert exactly three properties: `posts.len() == 1`, the final edit carries the answer,
and `finish` reported the edit landed. That catches both bugs above (a second POST, or a
silently dropped answer) without needing a live message.

Advance the clock through an injectable offset rather than sleeping, so the simulation
runs in microseconds instead of seconds.

## What NOT to do

- Do not open a new message per round. That is status spam, not a progress block.
- Do not leave the block in place after the answer — replace it, or the channel keeps a
  stale "searching…" line above the reply.
- Do not drive it from a detached notifier process; that pattern (see
  `detached-discord-progress-notifier`) is for owner-facing long-running jobs, not for a
  turn the user is waiting on.
- Do not add a typing indicator as the progress mechanism and stop there: Discord clears
  it after ~10 s, so a 40 s turn shows a frozen indicator. If you use typing at all,
  re-arm it on an interval shorter than 10 s for the whole turn.
