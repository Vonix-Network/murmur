# Reviewing a live support bot's real replies

The highest-value optimization input is the bot's ACTUAL traffic, not more unit
tests. Pull the channel, separate defects that are already fixed from ones that
are live, and fix only what the evidence supports.

## Pull real traffic before designing anything

Page backwards through the channel (Discord returns newest-first; use `before=`),
de-dupe by id, sort chronologically, and save the raw JSON to disk so analysis
survives across steps and can be re-examined after a fix.

```python
q = f"/channels/{CH}/messages?limit=100" + (f"&before={before}" if before else "")
```

An index of `question -> reply` plus a length histogram finds most problems
without reading every message.

## The timestamp trap that produced a false finding

Classifying a defect as "live" needs the FIX time in the same timezone as the
MESSAGE time. Measured failure: fix times were written as naive UTC while message
timestamps were compared in local time, which mislabelled two already-fixed
replies as ongoing bugs and nearly caused a re-fix of working code.

The authoritative boundary is the service start time read FROM THE HOST:

```bash
systemctl show nyx.service -p ActiveEnterTimestamp --value
```

Compare Discord's `timestamp` (which is UTC, with `Z`) against that, explicitly.
Classify every finding BEFORE changing code, and report fixed vs live separately —
reporting a fixed issue as current is as wrong as missing a real one.

## A reply at the character cap: truncated, or just long?

Check the ENDING, not just the length. A cut reply ends mid-word; a complete one
ends in punctuation. Then check whether the NEXT message continues it (a splitter
produces a consecutive same-author message with no reply reference). Two replies
sitting at exactly the old cap value is the signal worth chasing.

## Before adding a hygiene rule, check what it would DELETE

The expensive mistake in this class of work is a rule that removes content a user
needs. Measured: a first attempt at stripping internal identifiers would have
deleted `tall_witch_hut` — a structure id a player can paste into `/locate` — and
`1.20.1`, a version a user may be told to install. Both are ACTIONABLE.

The rule that survived uses only unambiguous markers:

- `namespace:path` inside backticks -> drop (the prose already names the mod).
- a version carrying a build suffix (`1.20.1-1.1.0`) -> drop.
- a DOUBLE-underscore slug (`processing__automation`) -> humanise. The `__` is
  FTB Quests' chapter scheme.
- a SINGLE-underscore slug (`getting_started`) -> **leave alone**. Structurally
  identical to a structure id; there is no lexical signal that separates them, so
  the safe treatment wins. Do not solve this with a word list — it is
  pack-specific and silently wrong on the next pack.

Write the negative controls FIRST, using strings copied from real replies. A rule
is only as good as what it declines to touch. Protect fenced code blocks before
applying any identifier rule.

## Suppression without recovery serves a non-answer

If a detector suppresses a bad reply and substitutes a canned line, the user is
refused help the bot can actually provide. Measured live: a model emitted its tool
call as text; the guard correctly suppressed it, and the player got "couldn't find
a solid answer" for a question the bot had the data to answer.

The fix is RECOVERY, not a better refusal: retry once with no tools offered and an
instruction to answer in plain prose, dropping the assistant turn that contains
the markup (it anchors the model to its own mistake). Keep the retry's output gated
the same way — reject empty text, markup again, or a forged role header — and fall
back to the canned line. Then it can only improve the outcome.

Prove it with a scripted LLM: markup-then-good (recovers), markup-then-markup,
markup-then-empty, markup-then-forgery (all deflect), markup-then-honest-decline
(passed through), and a clean control that must NOT retry (a retry on every reply
wastes a call per turn).

## Log the marker, never the reply

A suppression is invisible after the fact unless it is logged, and the reply is
untrusted model output that may echo user content — so log the marker NAMES and
the character count, never the text. That single line is what distinguished a
correct suppression from a detector false positive here.

## Test files must run where the code runs

A test using a hardcoded checkout path (`/home/you/project`) passes locally and
fails on the box (`ModuleNotFoundError`), proving nothing about the deployment.
Derive the root from `Path(__file__).resolve().parent.parent`. Add a checker that
refuses machine-local absolute paths in `tests/`.

When a path checker is written, distinguish two different things or it cries
wolf: an absolute checkout path is a FAIL, while `sys.path.insert(0, ".")` is a
WARN (CWD-dependent but correct from the repo root, and usually pre-existing).
Prove the checker with a negative control — re-inject the defect and confirm it
reports FAIL.

## A checker laxer than the thing it checks reports CLEAN on a leak

The worst failure mode here is a verifier that passes a leaking artifact. Measured:
the live-review harness carried its OWN regexes, weaker than the shipped filter,
and printed "VERDICT: CLEAN" for a reply containing `relics-1.20.1-0.8.0.13` — a jar
filename that DID reach players. The bot looked verified. Nothing compared the two.

Two rules, both needed:

1. **One detection source of truth.** Export a `machine_identifiers_present(text)`
   from the module that owns the filter, and let every test and harness judge a
   reply with THAT. A duplicate regex in a test can only drift laxer.
2. **Assert the invariant, not your expectations.** For every real string in the
   corpus: `strip(x)` then `detect(result)` must be EMPTY. That catches a filter
   with a gap, where hand-written `expect_present` lists silently miss the case you
   never thought of. Add a negation control (feed the raw leaking string) so the
   test cannot be vacuous.

## Narrowing a rule can silently break the case it already handled

Fixing the jar leak, the widened regex began stripping a bare `1.20.1` — an
actionable instruction. Counting dotted parts cannot distinguish `1.20.1` from
`1.20.1-0.8.0.13`; both are three parts. The only stable discriminator is the
`-`/`+` BUILD SUFFIX.

After ANY change to a hygiene rule, re-run the full corpus INCLUDING the clean
controls. This regression was caught by the consistency test, not the targeted one.

## A harness that re-implements production wiring tests the harness

Driving a live turn must call the production factory (`build_pipeline()`), not
hand-build the LLM, gate, limiter, and tool runners. Measured: a first draft
reconstructed `NyxLLM` by hand and got the signature wrong, so it exercised
different wiring than the deployed service.

A bot CANNOT be tested by a bot token if the bot sets `ignore_bots=true` —
correct behaviour, and it blocks the obvious test route. Drive the deployed
pipeline directly with a synthetic human user id instead: same config, same model,
same tools, same code path the channel uses.
