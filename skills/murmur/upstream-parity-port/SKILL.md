---
name: upstream-parity-port
description: Use when porting an upstream project at 1:1 parity.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/upstream-parity-port sha256:f82ff9b774f0603b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
## A port is not a redesign

When the owner says a legacy service "worked perfectly fine" and the point of the
port is performance, **the reference implementation's behaviour is the spec**. Any
place the port differs is a defect, including differences that look like
improvements.

Measured, porting discord.js TempVoice to Rust:

- The port replaced the original's `channel.members.size === 0` check with a REST
  call to `GET /guilds/{id}/voice-states`. **That endpoint does not exist** — Discord
  answers `404 {"message":"404: Not Found","code":0}`. Wrapped in
  `.ok()...unwrap_or_default()`, the 404 became `occupants = 0`, so every leave event
  deleted a room that still had people in it.
- The original gated on `hasKnownMemberCollection(channel) && size === 0`: an
  **unknown** count blocked the delete. Encode that in the signature (`Option<usize>`,
  `None => RetryLater`), not in a comment.
- The port also cut a 17-button panel to 4, and separately invented a new behaviour
  (`private` = deny VIEW_CHANNEL, plus a `hidden` column). The original's `private`
  denies CONNECT and shares a handler with `lock`/`public`; `waiting` denies SPEAK,
  not CONNECT. All three were wrong in "improved" form.

Rules:

- **Read the original before writing anything.** Extract its handler table, its
  exact custom-id vocabulary, its defaults and its error strings. Diff your proposed
  behaviour against it line by line.
- **Do not invent state.** A new column, a new flag, a new enum variant that the
  original lacks is a redesign wearing a bugfix costume. If a feature "needs" one,
  say so and ask.
- **Match the ordering, not just the outcome.** Row-then-channel vs channel-then-row
  decides whether a failure is retryable or silently orphaned.
- **When a "found but not fixed" item is yours, ask which bucket it is.** A porting
  defect must match the original; a reporting nicety invented during the port should
  be reverted, not shipped alongside.
- **Verify against the endpoint, not the docs.** A 404 with `code: 0` means the route
  is absent; a 404 with a real code means the resource is. Distinguish them before
  concluding anything about your data.

### A destructive action must require positive evidence, never absence of evidence

The most dangerous port defect turns "I could not find out" into "nothing is there",
because the consequence is not a wrong display — it is deleting something live. Encode
the answer in the type: a count feeding a delete is `Option<usize>`, and `None`
resolves to *retry later*, with no path from `None` to the destructive arm. Audit every
`.ok()` / `unwrap_or_default()` / `?? []` that reaches a delete; prefer state the
process already maintains over a fresh query; and remember that a debounce protects
nothing if its re-check calls the same broken source.

See `references/destructive-default-safety.md` for the full pattern, the audit greps,
the recoverable ordering rule, and the end-to-end regression test.

## Upstream parity work

Reimplementing someone else's project in another language, with a claim that the result is
indistinguishable on a defined surface. The whole value of the work is that the claim is
true, so **parity is proven by diff against a capture taken from the real upstream, never
asserted from your own regeneration.**

## When to use

- "Port X to Rust/Go/whatever, 1:1", "match this package exactly", "drop-in replacement".
- Any task where the deliverable is *the same surface* in a different implementation:
  protocol servers, CLI suites, SDKs, tool catalogs, plugin APIs.
- Also use when reviewing such a port — the checklist below is what a reviewer should demand.

Not for forks that keep the original language (see `historical-baseline-mod-fork`), and not
for a clean-room redesign where behavioural differences are the point.

## Definition of parity comes first, and it is mechanical

Before writing code, write down the surface and the witness for each part of it. A parity
claim with no witness is a wish.

| Surface | Witness |
|---|---|
| Item count and names | exact ordered list diff |
| Per-item schema | field-by-field equality |
| Serialized listing | byte equality against upstream's own wire output |
| Error semantics | same codes, same shapes, same failure mode |
| Operational CLI | same subcommands that matter, exclusions named |
| Behaviour | invariant tests tying the contract to the handler (below) |

Get the owner to agree on the surface and on any authorized deviation **before** building.
A single sentence like "the only difference is performance" is a contract: it licenses
performance work and forbids everything else. Record it in the candidate packet so a later
reader cannot mistake improvement for drift.

## Step 1 — pin, then capture from the running upstream

Pin an exact version AND commit, and install that exact artifact. Then drive the real
upstream process and save what it emits.

- Capture the **raw response line**, not a parsed-then-reserialized copy. The raw text is
the only artifact that preserves field order, which byte parity depends on.
- Record the package integrity hash, the resolved dependency count, and the runtime version
  in the capture metadata so the baseline is reproducible months later.
- Install with lifecycle scripts disabled (`npm install --ignore-scripts` or equivalent) and
  inspect anything that *would* have run. Note it as a posture finding; a port to a native
  binary is a security improvement, not a parity deviation.

### The configuration-variant trap

**A serialized surface is often a function of configuration, not a constant.** Capturing it
under one set of flags produces a baseline that is correct in that configuration and wrong
in every other.

Measured shape: upstream's tool listing relaxed a required field on **96 of 222 entries**
when one optional config value was set, because the server then supplied that value itself.
A single-config capture would have passed a naive diff and shipped a port that broke for
half its users.

- Enumerate every env var / flag / mode that can change the surface, and capture a baseline
  for **each distinct combination**. Diff the variants to learn exactly what moves.
- Embed all variants in the port and select at boot from the same inputs upstream reads.
  Keep the fast path returning the captured bytes for the active variant.
- Write a test that pins the variant count and the nature of the difference ("96 entries
  differ, and each difference is exactly this one field moving out of `required`"). That
  test is what stops a future refactor from quietly flattening the variants.
- Resource/listing counts that differ per variant are correct, not a bug. State both numbers
  with their trigger ("7 entries, or 8 when a default scope is configured") so nobody
  "fixes" the discrepancy.

## Step 2 — extract specs mechanically, do not hand-transcribe

**The C text is the oracle only when it is self-contained; check for payload includes first.**
Before planning any data-file family as "pure literal tables, mechanically portable", grep for
`#include "<assets>/..."` and count. A tree can carry thousands of `.c` files of which the majority
include a generated payload (disc-extracted texture/keyframe data) that is **not in the repository
at all** — those are not tables to translate, they are binary assets with a thin C wrapper. Measured
on one port: 2,076 files in a data directory, only 188 of them free of payload includes. Report the
real convertible count, never the file count, or the plan and the estimate are both fiction.

The split is cheap and belongs in the parent before any lane is written:

```bash
find src/data/<family> -name '*.c' | wc -l
grep -rl '#include "assets/' src/data/<family> --include='*.c' | wc -l
```

Subtract; the difference is the mechanically portable set. Files with payload includes stay C until
the asset pipeline itself is ported, and saying so is honest in a way a per-file conversion count
is not.

**A generated oracle is a transcription, not an oracle.** When a lane hands you a C driver that
"includes the real upstream source", read the driver. A driver calling the API with the wrong
signature (`qrand(&seed)` where the shipped function is `qrand(void)` with a separate `sqrand`) could
never have compiled against the real translation unit, so it proves nothing — it was written from a
recollection of the API rather than from the header. Same for a driver whose include path hides the
real header behind a shim that silently changes struct widths.

Conversely, a shim that pins target ABI widths (`u32` as 32-bit when the shipped header maps it to
64-bit `unsigned long` on the host) is **necessary**, not a cheat: without it the C reference computes
different arithmetic from the console and the differential fails for a reason that has nothing to do
with your port. Put the shim first on the include path, comment why, and keep the shipped header
untouched.

**Do not "fix" a port to match a wrong expectation baked into a unit test.** When a hand-written
constant in the lane's own test disagrees with both the arithmetic and the real-C differential, the
differential is the authority: correct the literal, and confirm the derived value independently
(compute it in a scratch expression) rather than editing the port until the test goes green.

Prefer: run the upstream's own source (or its own route/enum library) under a probe that
recovers the mapping mechanically, and emit a data file the port executes.

- Resolve route/endpoint templates by calling the upstream's **own** helper functions with
  sentinel placeholders in place of arguments, then substituting the sentinels back into
  `{field}` form. The template then comes from the same library upstream calls at runtime.
- Use an argument proxy (a dynamic object that records every property read and returns a
  unique sentinel) to learn which fields feed the template.
- Record how optional-with-default fields are computed (`args.x ?? literal`) as data:
  `when: "default", default: <value>` instead of dropping them. A dropped default changes
  the request body, which is a silent behavioural difference.
- Classify every item into **declarative** (one call, fully described by the extracted spec)
  and **bespoke** (multi-call, stateful, composed). Publish both counts.
- **Extract the HTTP method as data, and never default a mutation to `POST`.** A name-derived
  method is wrong for every `PATCH`, `PUT` and `DELETE` in the surface: measured on one port,
  inferring the verb from the tool name sent **21 of 73** mutations to the wrong method, and a
  `DELETE` arriving as a `POST` is the worst kind of defect because it often succeeds. Carry
  `(method, path, query, body)` in the same row as the schema so a tool cannot be listed
  without a route, and have the dispatcher own no fallback. Pin it with a test that asserts
  reads are `GET`, writes are not, and every marker/query name in a route is a declared
  argument of that tool's own schema.
- **Find every shape the upstream uses to build a request body, not just the one you first
  parsed.** An extractor that handles only the inline literal (`body: { a: args.a }`) and the
  direct assignment (`body.b = args.b`) silently misses the most common third form — a
  declarative list the handler loops over:

  ```ts
  const body: Record<string, unknown> = { name: args.name };
  const passthrough = ['type', 'topic', 'position', /* …14 more */] as const;
  for (const key of passthrough) {
    const v = (args as Record<string, unknown>)[key];
    if (v !== undefined) body[key] = v;
  }
  ```

  Measured damage: **16 of 222 tools** shipped bodies containing one field where the source
  sends up to twenty. `channels_create_guild_channel` forwarded only `name`, so `type: 4`
  produced a text channel on every call — Discord answered **200**, and the tool reported
  success while ignoring the argument that decided what it built. A silently-thin body is
  worse than a refusal, because no gate, no diff and no error surfaces it.

  The detection is mechanical and belongs in the extractor, not in review: after building the
  body spec, **diff it against the tool's own published schema.** Every schema property that is
  neither a path argument, nor a query argument, nor a routing key such as a panel slug, and
  that the body spec does not send, is either a deliberate omission or this defect. On the
  real port that diff flagged 29 candidates and 16 were genuine. Then read each upstream
  handler that remains suspect and recover the list literally — grep for
  `const passthrough`, `for (const key of [`, and `if (args.
  <key> !== undefined) body.<key> =` and treat every hit as a body field.
- **Test the body a call actually emits, not the schema it advertises.** A schema test passes
  happily while the executor drops a field. Assert per tool: every argument a caller supplies
  that is not a routing key appears in the emitted body, and no routing key or header value
  (`audit_reason` and friends) ever does.

## Port into the platform's existing implementation, not beside it

When the target platform **already owns** the protocol surface you are porting into — its own
MCP/JSON-RPC transport, tool catalog, auth scopes, app state — the port adds tools to that
implementation. It does not add the upstream's SDK or a parallel framework to get there.

An owner request that names a third-party SDK ("use `rmcp` for this") describes *a* route to the
capability, not a requirement to introduce a second abstraction over machinery you already
ship. Before taking the dependency, answer three questions from the live tree:

1. **Does the platform already implement this protocol?** If a working catalog + dispatch +
   transport exists, a second one means two registration paths, two auth models, and two places
   a future change must land.
2. **What does the SDK buy that the house implementation lacks?** Typed handlers and schema
   derives are real, but they can be hand-rolled over the existing dispatch for less surface
   than a new framework adds.
3. **Would the dependency create a competing source of truth?** A new router that the existing
   console, scopes and safety layer do not know about is a divergent executor, which is exactly
   the defect class the platform was built to avoid.

State the substitution to the owner plainly — "ported into the existing MCP rather than adding
`rmcp`, because the app already has a catalog/transport/auth implementation" — rather than
silently dropping a named requirement.

See `references/parity-tooling.md` for the extraction and comparison recipes,
`references/body-forwarding-extraction.md` for recovering request-body field lists (the
three shapes upstream uses, the schema-vs-body diff that finds what a first pass missed,
and the emitted-body gate), and `references/destructive-default-safety.md` for keeping a
delete path from treating an unknown value as an empty one.

## Step 3 — compare bytes correctly

**A parity gate that compares counts passes while every value is wrong.** The most
seductive false gate is a structural one: assert the same number of tables, the same
number of entries, the same symbol names — then ship. Measured: a generated-table
port shipped a gate that checked only entry counts against the C source, and a
single tampered value in the generated Rust passed cleanly. The only reason it was
caught is that a mutation was planted deliberately.

So the gate itself needs a negative control, and it must be run before the gate is
cited as evidence:

1. Plant a one-value change in the generated artifact (not the source).
2. Run the parity gate. It must **fail**, and the failure message must name the
   first differing index and both values.
3. Restore, re-run, require green, and confirm the file is byte-identical to before
   (`cmp -s`) rather than assuming the edit was reverted.

A gate that passes step 2 is theatre. Rewrite it to compare values element by
element, re-plant, and require the red before trusting it. Do this on the final
formatted tree too — a `cargo fmt` pass can rewrite the very literals the mutation
was anchored to.

Three ways a "byte-identical" test lies:

1. **Comparing against your own generated asset.** If the test reads the port's embedded
   asset and compares it to what the port serves, it proves self-consistency and nothing
   about upstream. Compare the served text to the **captured upstream raw line**.
2. **Round-tripping through a map type.** Many JSON libraries sort object keys when
   deserializing into a generic object (Rust's `serde_json::Value` is a `BTreeMap`). A test
   that parses both sides and re-serializes therefore *hides* key-order differences, and can
   also manufacture a false mismatch against your own ordered output. Compare raw text.
3. **Copying the wrong envelope.** The wrapper around the payload is part of the wire
   contract, including field order. Match it exactly; it costs nothing, and a client-side
   diff will otherwise flag every response.

Re-serialize captured entries in **upstream's own key order** when building the asset, and
pin that order with a test. A generic serializer emits alphabetical order and breaks parity
on the first rebuild.

## Step 4 — behavioural parity: the contract must be honoured by the handler

This is the class of defect a schema diff provably cannot catch, and the one most likely to
ship.

**If you relax a requirement because configuration supplies the value, the executor must
actually supply it.** Measured: upstream's schema said a field was optional in one
configuration, the port's schema matched exactly, every structural test passed, and the
executor still rejected the call for the missing field. 80 working operations failed for
callers who did exactly what the contract said.

- Write invariant tests that tie the contract to the handler: *for every item whose contract
  makes field F optional, prove the path that consumes F can run without it.*
- Add the negative test too: with no configured default, the field is still required and the
  error names it. Otherwise a later "fix" makes a genuinely required field silently empty.
- Prove it end to end against a mock of the remote service. A validation-layer refusal looks
  identical to a network failure in a unit test; only the wire log distinguishes them.

For any port of a remote-API client, build a **local mock** of that API and an override for
its base URL, so the whole call path is exercisable without real credentials. Make the mock
strict (wrong auth to 401, unknown route to 404) and have it record every request so the test
can assert what was actually sent, including that no credential appears in a body.

### A `Special`/bespoke marker must REFUSE, never be approximated

A contract that models request bodies as a tagged enum will have a catch-all variant —
`Body::Special("power")`, `Bespoke(name)`, `Custom` — meaning "this tool needs a hand-built
request". The dangerous move is to fill that variant with a plausible generic behaviour
("dump the caller's arguments as JSON, minus routing keys"). It compiles, every count and
schema test passes, the tool appears in `tools/list`, and **the request is wrong** for every
tool behind the marker.

Measured, porting a 73-tool Pterodactyl contract: 26 of 73 specs used `Body::Special`. A
generic argument-dump fallback meant all four power tools sent every argument and **no
`signal` field at all**, `write_file` sent JSON where the panel wants a raw text body, and
read/download tools returned raw panel JSON instead of extracting the field the call promised.
The report "73 tools shipped" was true about the catalog and false about the executable count.

Rules:

- **The catch-all arm returns an explicit refusal** (`UNROUTED_BODY`, `TOOL_NOT_PORTED`) until
  a real handler exists. A refusal is diagnosable; a plausible wrong request is not.
- **Count the marker variants before you start**, not after: `grep -c 'Body::Special'` on the
  contract tells you exactly how much bespoke work the "complete" list implies. Publish that
  number as the real estimate.
- **Port each bespoke handler from the reference, in full.** These usually carry behaviour the
  declarative rows cannot express and that is easy to drop silently: the tool *name* deciding
  a signal rather than a caller argument; NUL-stripping and length caps on a console command;
  a tail-N-lines projection; a fallback route when the primary 404s.
- **A bespoke handler is where redaction lives — check for it explicitly.** The same contract
  had `node_config` returning a node configuration document carrying the panel's daemon
  `token`/`token_id`/`uuid`; the reference masked them via `redact_config`. A generic pass-through
  would have handed cluster credentials to any tenant key. Any tool whose output is a config,
  secret-bearing, or infrastructure document must be diffed against the reference for a
  redaction step before it ships.
- **Say "listed" and "executable" as two numbers.** A catalog count is never evidence of a
  working call path; see Step 5.

## Step 5 — disclose coverage honestly

- Treat the catalog and the executor as separate contracts. A tool appearing in `tools/list`, having a matching schema, or passing a catalog diff proves only discovery parity; it does **not** prove execution. Before claiming completion, enumerate every catalog item and join it to a real handler, then run at least one exercised success or intentional negative-path test per handler family. The acceptance count is the number of executable catalog items, not the number listed.
- Unimplemented items must **refuse with an explicit code** (`TOOL_NOT_PORTED`, `UNSUPPORTED`),
  never return a silent no-op or an empty success. A caller must be able to tell
  "not implemented" from "nothing to report".
- Publish the split: how many items execute, how many refuse, and why the refusals need
  bespoke work. Group the reasons; do not list dozens of names without a pattern.
- List every deliberate exclusion with its justification and a recommended follow-up, and mark
  them **pending owner approval**. An exclusion the owner never saw is a missing feature
  dressed as a design decision.
- Never describe an item as present when it is absent upstream. Verify each claimed item
  exists in the captured catalog before naming it in docs; a doc that cites a non-existent
  entry is worse than no doc, because it survives review as reassurance.
- Where a per-item output projection cannot be reproduced without a hand-written handler, say
  so and state the concession precisely (which fields are preserved, which shape differs).
  "Field-level superset" is acceptable if written down; "identical" is not.

### A ported surface with no operator entry point is not delivered

A catalog entry is a *served* capability, not a *usable* one. When the ported tools need
operator-supplied credentials — panel keys, bot tokens, OAuth grants — the credential-entry
surface and its status read must ship in the same change as the tools. Ship the tools alone and
the owner reports the feature as missing, because from their seat it is: the endpoint answers,
the tools list correctly, and every call refuses `NotConfigured` with no way to fix it.

Observed shape: 73 ported tools were live and reachable in the MCP catalog for hours while the
operator-facing page had no credential card at all; the only install path was a different admin
page, so the correct owner report was "I see no settings." Wiring the card and reusing the
existing permission + CSRF handlers was minutes of work that should have preceded the deploy.

Before claiming a credential-gated surface is delivered:

- **Reach it the way the operator does.** Sign in, open the page, and confirm you can install a
  credential and see it reflected — not that the route exists in the router table.
- **Reuse the existing authorization path** rather than adding a second one. Mounting the port's
  credential routes on the same session/permission/CSRF handlers the admin surface already uses
  keeps one credential path; a parallel one is a second thing to get wrong.
- **Hide a privileged card until its endpoint answers.** A non-admin should not be shown a form
  whose only outcome is a refusal, and the client must not guess at permissions.

### One status boolean cannot describe two independent credentials

When a surface is gated by **per-tree** credentials (a client key and an application key, a read
key and a write key), collapsing them into a single `readable`/`ok` boolean lies in the
operator's favour: the panel reports healthy while half the toolset refuses. Report each
gate separately, with the reason attached to each absent one, and keep any legacy field's
original meaning so existing readers do not silently change behaviour.

```text
client_readable: false   client_reason: "no application_key (needs a ptla_ key for the application API)"
application_readable: true
readable: false          # legacy field keeps its original client-tree meaning
```

## Step 6 — licensing and attribution are part of the deliverable

For an Apache-2.0 (or similar) upstream:

- Copy `LICENSE` **and** `NOTICE` verbatim into the port, including the NOTICE's own
  upstream-fork attributions. Those are transitive obligations, not boilerplate.
- Install both next to the deployed binary. A license file left only in the source tree does
  not travel with the artifact.
- State plainly in the README that the port is a derivative work and not an official
  distribution. Never publish under the upstream's name.

## Step 7 — performance, if and only if it was authorized

Measure against the **real upstream process** on an identical input sequence, median of
several runs, and read peak RSS from the high-water mark (`/proc/<pid>/status` `VmHWM`), not
a sample. Report payload-size equality beside the speed numbers, or the reader cannot tell
whether the win came from sending less.

For the ranking-of-fixes discipline and the traps of "it is in the wrong language", use
`service-performance-optimization`. Two things are specific to a port:

- The startup-time win is real but narrow: it removes runtime boot, not work the protocol
  does. Do not extend a benchmark of the catalog/serialization path into a claim about
  remote-call latency.
- Say which path each number measures. "Faster to initialize" and "faster per request" are
  different claims.

## Verification checklist

```text
[ ] exact version AND commit pinned; artifact integrity hash recorded
[ ] baseline captured from the running upstream, raw wire text preserved
[ ] every configuration variant that changes the surface captured separately
[ ] variants embedded in the port and selected at boot from the same inputs
[ ] variant difference pinned by a test (count + nature of the change)
[ ] specs extracted mechanically, with optional-with-default fields recorded as data
[ ] declarative vs bespoke split published with reasons
[ ] served payload compared to the UPSTREAM raw line, not to your own asset
[ ] byte comparison done on raw text (no map-type round trip that sorts keys)
[ ] envelope field order matched
[ ] invariant test: every contractually-optional field is actually fillable by the handler
[ ] negative test: with no default configured, the requirement is still enforced
[ ] body spec diffed against each tool's own schema; every unsent non-routing field explained
[ ] emitted-body gate: a supplied argument reaches the request body, routing keys never do
[ ] emitted-body gate negative control run (revert one thin spec, watch it fail by name)
[ ] local mock of the remote API + base-URL override, with request capture
[ ] catalog items are joined to executable handlers; listing/schema parity is not execution evidence
[ ] every handler family has an exercised success or intentional negative-path test
[ ] unimplemented items refuse with an explicit code, never a silent no-op
[ ] executable count equals the required catalog count before claiming completion
[ ] credential-gated tools have a reachable operator install path, exercised as the operator
[ ] each independent credential reports its own status, not one collapsed boolean
[ ] every named tool/entry verified to exist in the captured catalog before documenting it
[ ] exclusions listed with justification and marked pending owner approval
[ ] LICENSE + NOTICE (incl. transitive fork attributions) shipped beside the binary
[ ] performance measured against the real upstream, peak RSS from VmHWM, payload size quoted
[ ] authorized deviation stated once, in the candidate record, as a contract
```

## Pitfalls

- **A documented count drifts the moment an item moves between declarative and bespoke.** After
  any change to the classification, grep the docs, comments and scripts for the old number and
  fix it in the same commit. Stale counts are the finding a reviewer leads with, and they
  undermine the numbers that are correct.
- **A systemd unit with a key in the wrong section is silently ignored.** `StartLimit*` are
  `[Unit]` keys, not `[Service]`. Run `systemd-analyze verify <unit>` before committing; a unit
  that "loads fine" can be enforcing nothing.
- **A parity gate that only compares counts is not a parity gate.** Structural assertions (same
  table count, same entry count, same symbols) pass while every value is wrong. Compare values
  element by element, and prove the gate can fail by planting a one-value mutation before citing
  it. See Step 3.
- **A self-referential `assert!(x || true)` is not a test.** When tightening an invariant, make
  sure the assertion can fail. A tautology left in to satisfy the compiler passes forever.
- **Do not let a probe's own harness error masquerade as a product defect.** A syntax error in
  a bundled test page, a broken stub, a mis-typed assertion — each renders as "the feature is
  empty/missing". Read the console/log output before interpreting the absence.
- **A panel's button count is a contract, and a test must pin it.** A UI surface reduced from
  seventeen controls to four is not a scope decision anyone made; it is loss. Assert the full
  action set by id *and* the container limits (max 5 rows × 5 components) so both a dropped
  button and an over-full row fail the suite.
- **Match the identifier vocabulary exactly, including what is *absent* from it.** If the
  original emits bare `prefix:action` custom ids and resolves the target from the interaction
  context, appending the channel id "for safety" is a protocol change that breaks every
  existing control. Same for label text, button styles, and emoji — they are the surface.
- **Read the original's permission model as a handler, not as a set of flags.** A control that
  looks like one bit (`private`) is often a shared handler over three actions with a specific
  precedence (`private || (lock && !locked)`), and a "waiting room" may gate SPEAK rather than
  CONNECT. Getting the bit wrong produces a feature that appears to work and does the wrong
  thing.
