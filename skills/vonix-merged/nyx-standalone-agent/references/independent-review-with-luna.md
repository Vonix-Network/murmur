# Running an independent review with Luna via Codex CLI

`openai/gpt-5.6-luna` on Routera, read-only, against a FROZEN candidate.
Launcher: `~/.local/bin/luna-verify <candidate-root> <out.json> <brief> [model]`
(same shape as `gpt61sol-verify`).

An independent review is only meaningful against exact bytes. A reviewer reading a
moving tree can pass while the code changes underneath, and the verdict then says
nothing about what ships. So freeze first, print the digests, and put them IN the
brief so the reviewer verifies identity itself.

## Freeze, then hand over the identity

Freeze the reviewed subset (exclude `.git`, `node_modules`, caches, and the
evidence directory itself), emit a canonical manifest, and require the reviewer to
recompute it before reading any code:

```
canonical manifest digest = sorted path + NUL + lowercase sha256 + NUL + decimal bytes + LF
```

Ask for `identity_verified` in the response and treat `false` as BLOCKED. A
verdict reached without checking identity is not a verdict about your candidate.

Keep the brief's prohibitions explicit: read only the snapshot, never inspect env
or auth stores, never mutate, never print credentials, and report
`files_edited_by_verifier=NONE`. Use `codex -s read-only` as the technical
backstop, not the only one.

## Ask for what you actually want

A brief that says "review this" gets back an architecture recap. What produced a
genuinely useful FAIL here:

- state the **threat model** (public, hostile users, holds API keys, read-only)
- list **hard constraints** whose violation is a finding (including "this file is
  frozen — propose a layer BESIDE it, not an edit")
- ask explicitly which **guards are tautological** (compare a value the code also
  supplies) and which **tests cannot fail** — both surfaced real problems
- require a **single JSON verdict** with a closed severity set, per-finding
  evidence/impact/fix/confidence, and a stated rule for when to return FAIL vs
  PASS_WITH_FINDINGS
- say "do not restate the architecture; spend effort on what is wrong"

Luna's `FAIL` was worth far more than a `PASS`. Expect it to find things your own
testing missed — here it found a prompt-injection bypass that had survived every
in-house test.

## Verify every finding before acting

Treat a finding as a CLAIM. Two of Luna's four were exactly right; reproducing
them took minutes and made the fix unambiguous.

Reproduce by driving the REAL pipeline with a spy LLM that records the messages
it receives, then assert on what the model actually saw. For the F1 bypass that
produced the decisive evidence: the forged header arrived neutralised on turn 1
and RAW on turn 2.

Then pin the fix with a **negative control**: revert the fix and confirm the test
FAILS. A regression test that passes on the broken code is decoration.

## Fixing a finding must not create a new candidate silently

Any edit makes the reviewed bytes stale. Say so plainly: the verdict covers the
pinned candidate, and post-review fixes are unreviewed until a fresh run. Do not
let a green test suite imply the review still applies.

## When you need a NEW route, probe the wire format

Adding a setting that the provider ignores is the failure mode to watch:

```
  reasoning_effort (top level)              -> 200 OK, reasoning_tokens=0   (ignored)
  chat_template_kwargs.reasoning_effort     -> 200 OK, reasoning_tokens=2000 (works)
```

The first looks configured and does nothing — a "successful" request is not
proof the parameter was honoured. Force an error to learn the accepted value set
(a rejection told us the route accepts only low|high|xhigh|max, with no
"medium"), then confirm effect by measuring reasoning tokens or latency on a hard
question.
