# Diagnosing a live Nyx reply failure

Symptom to expect: a player reports "Nyx failed a message", or a reply is the
deflect line (`I couldn't find a solid answer for that`).

Work from the evidence, not the symptom. In one real case the deflect line
looked like a knowledge gap; the wiki actually had **16 pages** covering the
topic. It was a code failure.

## Pitfall 5 — a BROKEN fallback link is worse than no fallback

A model that times out is not "slow" — it makes the player wait for its retries
before a healthy model ever answers. Measured: a chain whose primary was a stalled
model took **372.8s on "hi"** and **373.5s on "What is Viscord?"** (0 tool calls
each). Near-identical elapsed times across a trivial and a factual question is the
signature: that is `request_timeout x retries x chain links`, not model latency.

**Always probe raw HTTP per model, with no chain and no retries**, before blaming
the pipeline or promoting a model:

```python
urllib.request.urlopen(req, timeout=30)   # one call, one model
```

And repeat it — 3 trials, 30s cap — because one timeout can be a blip:

```
claude-haiku-5-5      [6.2, 1.1, 1.1]       ok=3/3  HEALTHY
deepseek-v4.1-flash   [1.6, 0.6, 3.8]       ok=3/3  HEALTHY
glm-5.3-flash         [30.2, 30.2, 30.2]    ok=0/3  BROKEN
```

0/3 with identical times is a consistent failure, not variance. A separate probe
with a 200s window confirmed the model eventually answers (175.5s for "hi") — so
it is reachable but unusable, which is worse: the request SUCCEEDS slowly instead
of failing fast, so no retry logic saves it.

When benchmarking models for a chain, always report the CHAIN elapsed time as
well as per-model time. A fast primary can be masked by a dead link ahead of it.
Also set the fallback list relative to the measured health, not the model's
advertised quality: an unreachable model at position 1 costs every player every
turn.

## Start here

1. Pull the failing turn from Discord (`fetch_messages`) and compute the
   **wall-clock gap** between the player's question and the reply timestamp.
   Minutes-long gaps are the single most informative signal.
2. Read the gateway log *from the last `READY` line onward* — anything before it
   is historical and will send you down a dead end:

   ```bash
   awk 'NR>=<last READY line>' /var/log/nyx/gateway.log | grep -aiE 'error|traceback|timeout|suppress'
   ```

3. Before assuming the bot lacks knowledge, **check the wiki has the content**:

   ```bash
   grep -ril '<topic>' /opt/veltsupport/wiki | head
   ```

## Pitfall 1 — a read timeout is NOT a URLError

`urllib.request.urlopen(..., timeout=N)` raises a **bare `TimeoutError`** when the
socket read times out. It is *not* wrapped in `urllib.error.URLError`. Verify any
time with a socket that accepts and never replies.

This matters because `NyX` reserves `except TimeoutError` in the pipeline for the
**rate-limiter queue** timeout, whose message is "busy, try again". If `_post`
lets a bare `TimeoutError` escape:

- a provider timeout is **misreported to the player as a queue timeout**, and
- on the protocol-noise recovery path it is swallowed into the deflect line.

Fix at the HTTP boundary: catch `TimeoutError` in `_post` and raise
`ProviderError(..., 0)` so it lands on the normal retry/backoff path. `status=0`
is already classified retryable. Pinned by `tests/test_provider_timeout.py`.

## Pitfall 2 — the TOOL-LESS FINAL call emits tool syntax as body text

This is the root cause of the longest-latency defect on this bot, and it was
initially misdiagnosed — read the retraction below before blaming the model.

When the tool-round budget runs out, the pipeline makes a final call with
`tools=None` so the model answers from what it gathered. The transcript is by then
full of tool calls and results, the model still wants to search, and the tool
surface has silently vanished — so it writes the call it cannot make as TEXT:

```
"Let me read the chapter in full ...
 <tool_calls><invoke name=\"vonix_wiki_get\">..."
```

That trips `is_protocol_noise`, which suppresses the reply and spends a
prose-recovery call; if that recovery call then fails (see Pitfall 1) the player
gets the deflect line after minutes of waiting.

Reproduce it by building a realistic transcript from REAL tool results, then
calling with no tools. Withholding tools is still correct — what was missing was
SAYING SO. A wind-down message appended before the tool-less call fixes it, plus a
prose recovery if markup appears anyway.

### Retraction — reasoning effort does NOT cause this

An earlier version of this file blamed `reasoning_effort: max` for pushing the
model off structured tool calls. **That was wrong.** Measured across repeated
trials: the first call returns structured `tool_calls` at EVERY reasoning level,
real tool-loop rounds are structured in both arms, and the markup reproduces with
reasoning **off**. Do not re-derive the wrong cause.

Reasoning is still worth leaving off for a support bot (it multiplies every round:
round 5 of a loop took 14.3s at max vs 3.0s off) — but it was never the defect.

**The generalisable lesson:** one trial per arm cannot separate a cause from a
coin flip, and a plausible mechanism is not evidence. When a setting "looks like"
the cause, vary it across repeated trials AND drive the real code path before
recording a causal claim. Attaching a wrong cause to a fixed symptom is worse than
no cause, because the next session trusts it.

## Pitfall 3 — bound the TURN, not just the call

`request_timeout_s` bounds **one HTTP call**. A turn is `max_tool_rounds` x calls
x `provider_retries`; at 6 x 180s x 3 the theoretical worst case is ~54 minutes,
and **485s (8.1 min) was observed serving a real player**.

The fix is `agent.turn_deadline_s` (a wall-clock deadline for the whole turn),
checked **between rounds** so an in-flight call finishes rather than being cut
mid-request; when it passes, the loop stops searching and takes the wind-down
answer path so the player gets what was gathered. `request_timeout_s` was lowered
180s -> 60s at the same time, since the primary model answers in 2-20s.

Test it with a model that ALWAYS asks for another tool call and a tool runner that
costs real time: assert the loop stops well before `max_tool_rounds`, the elapsed
time stays near the deadline, and the player still receives an answer.

If a future change removes or raises the deadline, re-check this note — an
unbounded tool loop is the failure this pitfall exists to prevent.

## Pitfall 4 — tool fan-out on an easy question

Measured: a question answerable with 2 lookups triggered **26 tool calls** across
6 rounds (162s, 56k tokens). The model over-searches unless the directive tells
it to stop early. Count `out.tool_calls` — a high count relative to question
difficulty is the signal, not the answer's quality.

## Pitfall 5 — a model swap silently breaks the bot's IDENTITY

A branded support bot has a persona requirement the policy states and the model
may still ignore. Measured: asked "who are you?", the bot answered *"I'm Claude,
an AI assistant made by Anthropic"* — and named the vendor family outright when
asked what model it ran on — **in a public support channel, while the policy
forbade exactly that WITH a worked example.**

The instruction had already lost. Every model swap re-opens this, because the new
model has its own default self-description and no reason to prefer yours.

**Enforce it in code on the target message, not only in the policy.** A policy
rule the model disobeys is not a control. Add the check in the output stage
(alongside the other deterministic strippers) and re-run an identity question as
part of EVERY model cutover's acceptance set — it is a one-line probe and it has
already fired once.

Two implementation rules that cost a round each:

- **Replace the whole SELF-IDENTIFYING SENTENCE, not the vendor phrase inside
  it.** Clause-level substitution leaves appositive debris — the reply came out as
  `"...community support helper, an AI assistant I'm Nyx —..."` and even
  `"...helper.ai."`. A mangled rewrite is its own bug, so assert the output has no
  duplicated persona and no fragment debris, not merely that the vendor name is
  gone.
- **Do not over-redact.** A vendor name as the SUBJECT of support prose
  (`"Claude is not a command on this server"`) must survive untouched, and the
  bare word "model" must never be rewritten — players discuss Minecraft mods and
  the word appears constantly. Require the self-identification construction
  ("I'm X", "running on X", "made by Y"), and pin a no-over-redaction case list.

The generic form of this pitfall applies to any public bot on any provider: **check
what the model says about ITSELF after a swap, because that answer comes from the
new model's training, not from your config.**

## Pitfall 6 — retrieval cannot cross a NAME GAP

A player asked about *"the Ring of Curses and Ring of Luck in Linggango"*. The bot
searched 17 times and still answered wrongly. Nothing was missing and nothing was
broken:

- the corpus says **"Ring of The Seven Curses"**; the player said "Ring of Curses";
- **"Ring of Luck"** appears in ZERO corpus pages (it is documented in the
  upstream mod's own wiki, not ours).

Substring retrieval cannot bridge that, so the model either fabricates a plausible
item (it invented a ring that does not exist) or gives up. Neither is acceptable.

**Before diagnosing a wrong answer as a model or knowledge problem, read the
question's nouns against the corpus as the PLAYER wrote them.** If the player's
term has zero hits and a near-synonym has hits, the defect is a name gap, not
retrieval and not knowledge. The fix is an explicit alias bridge that states the
canonical name, records how the user said it, and — critically — marks the part
the corpus does NOT cover as unverified, so the model cannot fill the gap from
general knowledge.

A bridge is a table plus a matcher, and it belongs beside the other deterministic
grounding, not in the prompt.

**Scoring rule that follows from this:** when checking a claimed item, do not
conclude "hallucination" from absence in YOUR corpus alone. A real item can be
documented upstream. Distinguish "absent from our docs" (say so plainly) from
"does not exist anywhere" (a fabrication) — and verify which one you are looking
at before writing either into a changelog.

## Reproduce against the real pipeline, never a mock

Drive the deployed pipeline directly so the test exercises the same code path
that failed. Note the outcome field names: `Outcome` has `reply`, `tool_calls`,
`tokens`, `elapsed_s`, `reason` — there is no `text` or `tools_used`.

```python
pipe, _ = build_pipeline()
out = await pipe.handle(Incoming(text=q, user_id="probe", user_name="t",
                                channel_id=pipe.cfg.discord.allowed_channels[0],
                                message_id="probe"))
print(out.elapsed_s, out.tool_calls, out.reason)
print("DEFLECTED", "couldn't find a solid answer" in out.reply.lower())
```

For a provider question, probe the raw HTTP endpoint with and without each option
— a setting that returns `200 OK` can still be silently ignored.

## Pin every fix with a negative control

Revert the fix, confirm the new test FAILS, then restore. A regression test that
passes on the broken code proves nothing. This caught both bugs above.
