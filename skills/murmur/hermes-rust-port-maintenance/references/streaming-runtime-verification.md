# Verifying streaming, reconnect, and crash recovery

A unit suite can be fully green while the shipped path is broken, because these
defects live in the seam between the runtime and the transport. Each item below
was found by an end-to-end probe against the release binary, not by a type test.

## Prove it against the real binary

```bash
cargo build --release
./scripts/probe/<wave>-probe.sh      # binds loopback, throwaway home, no credential
```

The probe must observe, not assert:

| Claim | How it is observed |
|---|---|
| Two adapters, one session world | Adapter A starts a turn; adapter B attaches to the same session and sees A's `turn_id` and event 1 |
| Crash recovery | `kill -9` mid-turn, restart the same home, assert transcript survived + turn `interrupted` + sequence continued |
| Lossless resume | Resume after cursor N, assert event N is not replayed and event N+1 arrives |
| Bounded memory | Ring and queue bounds asserted exactly in the hub; the end-to-end claim is that an abandoned stream leaves the turn live |
| Projection, not live map | The status endpoint round-trips through JSON and carries no pointer-like values |

## Defects that only an end-to-end probe finds

### 1. Replay queued from inside a spawned task

`tokio::spawn` is not guaranteed to have run by the time the transport starts
polling the body, so the first poll is empty. A client reading with a short
deadline then sees **no events at all** and reports a lost stream.

Queue the replay synchronously with `try_send` before the response is returned,
and size the channel for `capacity + replay.len()` so queueing cannot fail. Add a
regression test that polls exactly once, with no yield, and asserts the replay is
already there.

### 2. Recovery that updates durable state but never emits it

The durable record says `interrupted` but the stream never said so, so a
reconnecting client waits forever for an event that was never coming. If recovery
changes a turn's outcome, it must also publish that outcome onto the stream.

This shifts event numbering: the interruption becomes the next event id. Any test
asserting the old high-water mark must be updated to the new value — that is the
fix working, not a regression.

### 3. A typed error code that is defined but never delivered

`client_too_slow` existed, was unit-tested at the type level, and was still never
sent: a slow client's stream simply ended, indistinguishable from a completed
turn. The client would believe it had the whole response.

Mark the subscriber at drop time (an `AtomicBool` alongside the sender), then have
the forwarding task send an `event: error` frame with the code and **no `id:`** —
an error is not an event, and a client storing it as a cursor would skip real
events.

## Probe-shape pitfalls

- **A live stream returns 200 and then blocks.** Capture the status with
  `curl -w '%{http_code}' -o /dev/null --max-time N`. Reading the body turns a
  passing attach into an apparent hang.
- **Assert on the whole response, not a substring of it.** "The error frame
  carries no id" fails if real events arrived before it; split on the error frame
  marker and assert on that segment.
- **`query_param`-style helpers may expect the whole path-and-query.** One that
  splits on `?` returns `None` when handed only `uri().query()`, so the parameter
  silently never parses and the route reports it as missing.
- **`kill -9` is the only honest crash test.** A graceful shutdown can flush state
  the crash path would lose.

## Make a probe's precondition actually true

A probe asserting a mid-flight property — a concurrent-turn 409, "status while
live", a cancellation — fails for an *environmental* reason when the first
operation finishes in milliseconds. With no provider configured the very first
turn dies instantly on the missing credential, so there is no live turn to
collide with and the assertion fails while the product is correct.

- **Hold the first operation open with a synthetic endpoint.** Start a loopback
  OpenAI-compatible double that answers after a delay and point the server at it
  (`ZION_BASE_URL`, `ZION_MODEL`). The repo carries one at
  `scripts/probe/mock-provider.py`. It is a test double: loopback only, no
  credential, never a shipped artifact.
- **A synthetic endpoint still needs `ZION_API_KEY` set** to any non-empty value.
  The provider client validates `api_key_env` *before* issuing the request and
  refuses with a configuration error, so the delay is never reached and the turn
  fails instantly — indistinguishable from the defect you are trying to rule out.
  Use an obvious non-secret placeholder.
- **Read any mid-turn status before reading the stream.** `/api/runtime` lists
  `sessions_mid_turn` only while the turn is live; checking it after a bounded
  stream read returns an empty list and reads as a failure. Order the assertions:
  admit → collide → read live status → attach.
- **Pick the delay from the assertion's window, not from tidiness.** A delay
  shorter than the gap to the crash-injection step closes the window early, the
  `kill -9` lands on an already-terminal turn, and recovery honestly reports zero
  interrupted turns — which looks like a recovery defect.
- **Assert the refusal names the live turn**, not just its status code. A 409 with
  an empty or wrong `turn_id` does not prove the guard identified the right turn.

## When the fix lands, invert the probe that documented the defect

A probe written to expose a live defect often asserts the defect's *symptom* as
an acceptable pass — "the connector refuses to claim a terminal turn", with a
comment explaining that no route calls `stop_turn`. Once the defect is fixed that
assertion fails, and the failure reads exactly like a regression.

- When you close a defect, grep the probe and test trees for prose and assertions
  that name it (`no route calls`, `never emits`, `stays running forever`) and
  invert them to the positive requirement in the same change set.
- Keep the original honesty check as a *second* assertion, not a replacement: a
  live turn must still never be reported as terminal. Two separate checks —
  "the finished turn is observable" and "an unfinished turn is not reported as
  done" — cannot be satisfied vacuously by a silent stream.

## Lint policy for the new crates

- A crate-level `deny(clippy::unwrap_used / expect_used / panic)` also applies to
  `mod tests`, where a panic IS the assertion. Put
  `#[allow(clippy::unwrap_used, clippy::expect_used, clippy::panic)]` on each test
  module rather than weakening the crate lint.
- Fix `expect()` in library code by making the path total: where a lookup provably
  cannot fail, return a typed error with an `unreachable` comment. Same readability,
  lint stays on, and a future refactor yields an error instead of a production panic.
- `#![deny(missing_docs)]` is not this repo's convention; it fails on every public
  field. Match the neighbouring crates.
- `io::Error::new(ErrorKind::Other, ..)` is deprecated in favour of
  `io::Error::other(..)` under current clippy and fails `-D warnings`.
