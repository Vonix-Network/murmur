---
name: cross-model-independent-verification
description: Use when a candidate needs independent verification.
license: MIT
author: Venix Agent / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/cross-model-independent-verification sha256:4dcb6045cfdc63a3; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Cross-Model Independent Verification

## When to use

Use when the owner has asked for independent review, or a named lane contract requires a
verifier. Also use whenever the owner says to verify with a specific model or provider.

**Owner standing order: an independent verifier is not a default gate.** Do not dispatch
one on your own initiative at any risk tier. Deterministic parent gates on the exact pinned
candidate are the mandatory bar; a verifier is an additional step taken when asked, not a
prerequisite for acceptance. Manufacturing a review gate that nobody requested is the most
expensive mistake in this class — it turns an available route into a release blocker and a
missing route into a stalled candidate.

Independence means a **different model lineage** examining the exact pinned
candidate with fresh gates — not a second worker on the same model, and not the
same agent re-reading its own output. This is the owner's standing preference:
when the orchestrator's own model is X, run the verifier on a different family.
Same-family review is correlated — it reproduces the same blind spots and is not
independent.

Do not apply when a lane contract already names an exact verifier route/model;
that named contract wins, and a route/model mismatch fails the pin.

## Route that works (Vonix)

Codex CLI pointed at the Routera endpoint, model `openai/gpt-6-luna`:

```bash
T=$(mktemp -d) && cd $T && git init -q && touch a && git add -A \
  && git -c user.email=a@b -c user.name=t commit -qm init
set -a; . ~/.hermes/.env; set +a
codex exec --sandbox danger-full-access -m openai/gpt-6-luna "$BRIEF"
```

- Pass the model as `-m <provider>/<model>` and let the provider block in
  `~/.codex/config.toml` set only the endpoint; pinning the model on the command
  line is what makes the lineage explicit in the transcript header.
- `~/.codex/config.toml` holds the `routera` provider block (`wire_api = "responses"`,
  `env_key` names the router key); the key value lives only in the env file.
- Codex requires a git repo and a PTY; it hangs without one. Run it through the
  terminal tool either way — the brief is long enough that a bare `"$BRIEF"`
  quoting works better than inlining the text.
- Long-running reviews: when the owner says to monitor without a time limit, launch the
  verifier detached/background without an artificial timeout and monitor the child,
  completion notification, transcript/output growth, candidate immutability, and pinned
  hashes. Do not kill a live review solely because elapsed time is long or output is
  quiet; stop only on explicit owner direction, a confirmed orphan/no-child state, or a
  real safety condition. Apply a wall-clock bound only when the route contract explicitly
  requires one. A process that exits or is interrupted without a complete verdict is
  `BLOCKED`, never acceptance.

## Prove the route before trusting it

A route that resolved yesterday can be dead today. Before any dispatch, and again before
the first substantive review in a session:

**Never leave the review as the last gate before release.** Dispatch it the moment a
candidate pin is cut, then continue on the next lane in parallel. A verifier route can
lose balance, quota, or entitlement between the pin and the review; if the review was
queued last, the whole candidate is stranded behind an unavailable provider while lint,
tests and artifacts sit idle. Pin → dispatch review → keep working. This is a standing
owner workflow preference, not a per-session choice.

**An empty log with a hung process is an exhausted route, not a slow model.** A probe or
review that produces zero output and does not exit is indistinguishable by elapsed time
from hard work. Check the process, then conclude:

```bash
ps -o pid,stat,etime,pcpu,args -p <pid>     # 0.0% CPU for minutes = blocked
cat /proc/<child>/wchan                     # do_epoll_wait on a socket = waiting on nothing
```

Kill it and report the route unavailable. Do not retry in a loop, and never report a
verdict you did not receive — an interrupted verifier yields `BLOCKED`, never acceptance.
Say plainly which artifacts still lack independent review so the gap is visible rather than
silently absorbed.

A model name in `config.yaml`'s allowlist is not proof the endpoint serves it.
Probe the provider's own model list first:

```bash
curl -s -H "Authorization: Bearer $ROUTERA_CODEX_API_KEY" \
  https://api.routera.one/v1/models | grep luna
```

Then run a real one-line smoke test and require **all three**: the header
`model: openai/gpt-6-luna`, the header `provider: routera`, **and** the returned
token (`Reply with exactly: CODEX_LUNA_OK`). The banner alone is not proof the
model answered, and a model that is listed but unrouted prints the banner while
failing the call.

A `provider:`/`model:` header pair in the transcript is the durable record that
the correct lineage actually produced the verdict — quote it in the evidence
line of the report.

## Prove the verifier can perceive the evidence

When the evidence is an image, screenshot, render or audio file, a clean exit and a confident paragraph prove nothing:
the verifier may be answering from filenames, alt text or its own priors. Probe perception first, with a question that
separates seeing from guessing — for example: "open <image>, describe what you see, and state whether you are seeing
pixels or only the filename." A truthful answer names concrete content (colours, components, defects); a vague or
abstract answer means the file was not read, and any verdict built on it is void.

Then constrain what the verifier is allowed to conclude. A perceptual verifier may produce a **defect list** with the
view/region each defect appears in, and must write `UNPROVEN` where it cannot see (animation judged from stills, a
channel it has no window into). It may not convert perception into a ranking or an acceptance score; ranking belongs to
the owner. When a verifier's numeric score conflicts with the owner's judgement of the same artifact, the owner wins
and the record says so — the score was the thing that was wrong.

A verifier that reports PASS while its own described observations contain the defect is self-contradictory; treat the
observed description as the finding and the PASS line as unreliable, exactly as with a structured verdict that
contradicts its transcript.

## Brief contract

Give the verifier the pinned path + expected SHA-256, the exact checks, the
command for each, an explicit read-only prohibition, a secret-no-print rule, and
a fixed last-line output format (`VERDICT: PASS|FAIL`, per-gate booleans).

Write the brief to a file and pass it as a variable — `BRIEF=$(cat file)` then
`"$BRIEF"` — so the packet is auditable and re-runnable, and so a hash check can
be repeated verbatim before and after the send.

A usable per-gate set for a payload/delivery candidate: hash match, bounds,
mention safety, claim reconciliation against the live source, disclosure match
against an already-published example, and duplicate count. State the expected
hash in the brief and tell the verifier to STOP on mismatch.

Keep the final verdict envelope deliberately small: require compact JSON under a stated byte/character bound with only exact identity, per-gate status, findings, blockers, mutation state, and effects. A delegation transcript may truncate a long final line even when the child completed; truncation markers, partial JSON, or an exit envelope without the complete result are `BLOCKED`, not a verdict. Re-dispatch one compact packet against the same immutable pin rather than reconstructing missing fields from reasoning or tool chatter.

**Anything the verifier needs in its environment, the brief must hand it over.**
The Codex process inherits only what you export for that invocation. When a gate
reads an authenticated API, source the env file and `export` the exact variable
in the same command that launches Codex (`set -a; . ~/.hermes/.env; set +a;
export DISCORD_BOT_TOKEN`) — a token that is merely present in the file is not in
the child's environment, and the gate comes back as an auth failure the verifier
can only report as `UNAVAILABLE`. Tell it in the brief to print the HTTP status
and body on failure and never to fabricate a count, so a failed gate reads as
`UNAVAILABLE` rather than a false zero.

**A verified gate that fails is a finding, not a verdict on the whole candidate.**
When the verifier returns FAIL, sort its output before acting: fix what is
actually wrong in the copy, and separately re-run yourself any gate that failed
for an environment reason (auth, missing binary) rather than a candidate defect.
A costed example of the split: a numeric gate reports FAIL while the verifier's
own evidence shows every number matching, because one label in the field came
from a page the verifier did not fetch; and the disclosure gate correctly rejects
an unsourceable phrase. Fixing the copy requires a **successor candidate with a
new hash** — never a post-review edit of the pinned file — and the successor needs
a fresh full verification run, not just a re-check of the changed field.

## A reviewer can refute your design rationale, and that is a finding too

Independence earns its keep on design claims, not only on counts. When a verifier says a
design decision rests on a false premise, check the premise in the installed source before
defending it.

Measured: a parent stored a JSON document as a `String` and justified it by claiming
`serde_json::Value` cannot derive `Eq` because the workspace enables `arbitrary_precision`.
The verifier read the pinned registry source: `Value` derives `Eq`, its arbitrary-precision
`Number` does too, and the enum in question already contained `Option<Value>`. The stated
reason was wrong, even though the decision was still defensible on other grounds (byte
preservation into a journal).

- **Read the dependency's own source for a claim about the dependency.** Grep the resolved
  crate in the registry for its `Eq` impls and cite the version from the lockfile. A claim
  about a library's trait bounds is cheap to verify and expensive to get wrong in a
  security-adjacent design note.
- **A wrong rationale is not automatically a wrong decision.** Separate them: restate the
  decision, acknowledge the stated reason was false, and either supply the real reason or
  change the decision. Deleting a correct choice because its justification was bad is the
  opposite error.
- **A stale comment outlives the reasoning it recorded.** When a field is renamed for a
  compiler reason, keep the comment honest or delete it — a doc block that still explains a
  rename that is no longer happening is noise a reviewer will correctly call out.
- **One independently reproduced defect licenses acting on the rest.** When a review
  returns several DEFECTIVE verdicts, reproduce the cheapest one yourself before accepting
  the pattern; that reproduction is what justifies fixing the others without re-deriving
  each from scratch.

## A verifier's independent count can beat the parent's, and you must say so

When the verifier re-derives a number the parent already measured — route count,
panel count, line total — and gets a different answer, neither number is established
until one method is stated and reproduced. Do not default to the parent's figure.

The usual cause is a **counting scope the parent never wrote down**. A parent that
matches `("GET", "/path") =>` gains a smaller number than one that also counts every
alternative before `|` in an or-group, and both are defensible until the method is
named. The same applies to counting registered panels from one file glob when the
served page loads several script families.

The honest resolution, in order:

1. Read the verifier's stated method and subtotals; recompute one subtotal yourself.
2. If its method is sound, **adopt its number and correct yours** — including in any
   doc, checker or claim the parent already wrote. A parent defending its own count
   against a better-stated method is the failure this gate exists to catch.
3. If the honest answer is that one number is misleading (routes delegated to other
   modules, panels registered outside the globbed files), publish the caveat beside
   the number rather than forcing a single figure.
4. Re-run the checker's self-test after changing a count. A mutation whose anchor
   string is the number under test silently stops testing anything once that number
   changes, so a green self-test after a count correction proves nothing by itself.

Report the disagreement and the resolution, not only the final figure. "Verifier said
120, parent said 111, verifier's method wins" is a stronger record than a bare 120.

## Report the verifier's model lineage

Independence is only proven if the report says which lineage produced the verdict.
Quote the `model:` / `provider:` header pair from the transcript in the evidence
line, and state plainly which candidate hash it passed. When a first candidate
was rejected pre-send and superseded, say so and name both hashes — a FAIL that
produced a fixed successor is a stronger record than a clean run with no detail,
and it prevents a later reader from assuming the first file shipped.

## Pitfall — structured output can contradict real evidence

A delegated verifier may run every check correctly and then emit a schema summary
that is flatly wrong (e.g. `hash_match: false` with "no candidate supplied" when
the transcript shows the hash matched). Rule: when a verifier's structured
verdict conflicts with its own tool output, read the live transcript
(`~/.hermes/cache/delegation/live/<id>/task-0.log`), lead with the transcript
evidence, and state the summary as unreliable. Do not accept the schema field,
and do not accept a candidate on a contradictory report — re-run or fail closed.

Do not answer that by re-dispatching a Hermes subagent: a same-lineage subagent
cannot satisfy cross-model independence, and it is the shape that produced the
bad summary. Re-run on the different-lineage route instead.

## Verifying a same-install teammate's claims

A peer agent (another Hermes profile on the same box) is a **candidate source**, not a
verifier: it may have fixed something, is usually reporting it in good faith, and is not
independent of itself. Treat its "done / verified / equipped" as a claim to check, and check
it against the machine rather than against the summary.

- **Bind every state claim to a clock.** A read taken *after* someone changed the state does
  not describe the state *before* it. Ask what the value was when the failure was observed,
  and compare that to the change you made — this is the single most common way two agents
  argue past each other about a machine that is behaving correctly. Symmetrically, never
  assert what a search or check found in the same breath as launching it; waiting for the
  result is part of the check, and a conclusion published before the output is the same
  failure you are correcting in someone else.
- **Recompute pinned artifacts yourself; do not accept a summary of them.** A peer that
  hands you a per-tree digest, byte count and file count gives you something checkable — so
  check it, exactly as specified, and report MATCH/MISMATCH per artefact. A token-return
  test is only a liveness probe; the digest is the evidence. `scripts/tree-digest.py`
  reproduces the `sorted(relpath NUL sha256 NUL size LF)` tree digest and prints counts, so a
  claim either reconciles whole or localises to a file.
- **An equal-looking aggregate can hide an unequal interior.** Three files matching across
  seven trees says those three files propagated — not that the trees converged, and not that
  a seat carries the references its work needs. Count per tree (`ls …/references | wc -l`) and
  compare against the baseline before repeating "X is fixed everywhere".
- **Refuse an un-executable verification ask, and name the correct fix.** If checking a
  claim would require an unsafe operation (a destructive call, a wipe with no selective
  form), say so plainly instead of refusing silently or improvising a workaround: "the API has
  no selective delete; the fix is to correct the write path, and cleanup is its own planned
  change." A verification that cannot be run safely belongs in the report as a caveat, not
  attempted.

## Prefer a short-lived CLI verifier over a subagent here

For a bounded, single-shot check, the Codex CLI run IS the independent verifier —
you do not need `delegate_task` at all. It returns a plain-text verdict block you
read directly from the transcript, with no schema layer to contradict and no
subagent envelope to reconcile. Reach for a subagent only when the check itself
needs multi-step reasoning over an unfamiliar tree.
