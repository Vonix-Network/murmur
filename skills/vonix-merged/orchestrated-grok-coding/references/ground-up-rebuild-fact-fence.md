# Briefing an unsteered ground-up rebuild with a hard fact fence

Use when the owner commissions a from-scratch rebuild and explicitly grants design
latitude — "let it decide", "from its own knowledge", "I want to see how good it comes
out", "begin from scratch", "industry grade".

## Separate design liberty from factual liberty

"Let it decide" is latitude over **design**, not over **facts**. Those two read as one
instruction to the owner and must be split deliberately in the brief, because a capable
worker left fully unsteered will invent the product's substance to make a layout look
complete: server names, player counts, uptime, testimonials, team members, capability
claims. A page describing a network that does not exist is a defect, and on a repo whose
`AGENTS.md` forbids mock records it is also a standing-convention violation.

Split it explicitly and say so to the owner in one sentence — design unsteered, facts
fenced. The owner's actual question ("what does it produce on its own?") is answered by
the design half, so nothing is lost by fencing the other.

- **Worker owns unconditionally**: design system, tokens, typography, color, layout
  language, motion, IA, component vocabulary, iconography, the feature set of the named
  surface, and the asset/image direction.
- **Parent supplies as contract**: which endpoints exist, their real response shapes,
  and the rule that unverified telemetry renders unavailable rather than invented.

## The fact-discipline law, verbatim in the brief

State it as non-negotiable and enumerate the failure modes, because a generic "don't
fabricate" is too weak to act on:

- every factual claim comes from a listed live endpoint, or is clearly labeled
  example/preview;
- do not invent server names, player counts, statistics, uptime, ranks, events,
  testimonials, team members, or feature capabilities;
- unverifiable data renders an honest unavailable/loading/empty state — never a plausible
  number that makes a layout look full;
- do not invent a payload to fill a designed interface; design the interface to accept it
  and render unavailable.

## Hand over the verified endpoint contract

Probe the API yourself first and put the **real** shapes in the brief. Include endpoints
that do NOT exist and say so, or the worker will code against a remembered route.

```bash
for ep in /servers /leaderboard /status; do
  printf '%s -> ' "$ep"
  curl -sS -o /dev/null -w '%{http_code}\n' --max-time 12 -A 'Mozilla/5.0' "$BASE$ep"
done
```

Record per endpoint: exact path, status, and the real top-level field names. Call out any
endpoint the owner or existing code implies but which actually 404s, and name the
mechanism the existing client uses instead — otherwise the worker re-invents a replacement
for something that already works.

**Expect the worker to correct your own contract.** If your brief's summary of live state
(e.g. "two worlds") disagrees with the real array (e.g. seven), the correct worker
behavior is to build from the array and flag your error. Treat that as a positive signal
and re-verify it yourself; a worker that obeys a wrong count has fabricated data to please
you.

## Require a feature-parity floor, not a redesign claim

A rebuild that only restyles the existing structure is incomplete. State the rejection
rule in the brief: homepage-only change, one added section, or the old IA under new paint
is a failed deliverable even if the build passes. Require the new route inventory beside
the old one, with redirects for retired URLs so bookmarks do not break.

## Parent gate suite for a fact-fenced rebuild

Run these against the frozen candidate independently of the worker's report:

1. **Own typecheck and a clean build** from the pinned tree, after deleting `dist/`.
2. **Dead-link scan** over built HTML — resolve every internal `href` against the output
   tree (`index.html`, `$path`, `$path.html`) and require zero missing targets.
3. **Fabricated-content grep** for the specific artifacts you know are fictional (deleted
   placeholder winners, sample names) in `src/` and in the built output.
4. **Dead-endpoint grep** confirming the worker does not call the 404 routes you listed.
5. **Fixture-label check** — count the pages that must carry a preview banner and require
   every one of them to have it; then confirm no demo path is reachable unlabeled.
6. **Independently re-fetch the live API** and confirm the worker's reported counts and
   shapes. Do not accept its evidence trail; reproduce it.

Dispatch the independent verifier on a **different model generation** than the
implementer, and brief it to falsify the fact law specifically. State in the verifier brief
that a well-evidenced FAIL beats a clean PASS that missed a fabricated statistic, and that
parent gate results are context, not proof.

## Report the residuals the worker cannot close

An unsteered worker inspecting its own reach will name gaps that are genuinely open. Carry
these to the owner rather than letting them read as passes:

- **Undeclared units.** If the API returns a bare number with no unit, the worker must not
  silently pick one. Accept a UI that states its assumption inline and refuse a relabel
  presented as fact; surface the ambiguity to the owner as a real question.
- **No browser evidence.** A worker with no browser tool verifies layout by reading built
  HTML and CSS breakpoints. That is not a render. Record it as an open gate and close it
  separately rather than counting the static pass as visual acceptance. You can close it
  yourself — run `scripts/multiviewport-capture.py <dist>` for a real Chromium capture at
  every route x viewport with overflow and console-error detection. One caveat when you
  serve from a local origin: every live API call fails CORS because the local origin is not
  in the API allowlist. That is the security config working, not a defect — but it means
  the local gate renders only the unavailable/empty states, so re-run the same gate against
  the real preview host after deploy to see live data populate.

## A repair can pass every grep and still be dishonest

When a verifier finds fabricated content, the repair worker is told to remove specific
strings. Beware the repair that only makes the *strings* disappear while the dishonesty
stays reachable by another path: a hardcoded payment-brand list that is now gated behind
`enabled` can still fire, and a fallback array that was reordered can still synthesize perk
copy. Greps prove absence of a literal, not presence of an honest derivation.

Gate the repair on the **mechanism**, not the literal: confirm the displayed value is now
derived from the live payload, that the dishonest branch is gone rather than guarded, and
that the empty/failed state renders something honest. Then run a **fresh** independent
verifier on the repaired commit — a fix invalidates the prior verdict, and the repair
worker cannot verify its own change. Task that verifier with the regression question the
repair worker structurally cannot answer: did fixing these six things break anything that
previously passed? Also expect the repair's own TODO markers and labels to match your
`grep` patterns — read the matched lines and confirm they are the honest marker rather than
accepting a dirty count as either a pass or a leak.

## Write every brief to disk before launching the worker that reads it

The launch command interpolates the brief into the prompt (`grok -p "$(cat BRIEF.md)"`).
If the brief has not been written yet, the substitution is empty, the CLI exits immediately
with `prompt is empty`, and you have burned a launch on nothing. Author the brief, confirm
it is non-empty on disk, and only then dispatch — and when a launch fails this way, check
the log for the empty-prompt error and confirm no work was done before relaunching, rather
than assuming a transient failure.

## Tracked contamination found in the base tree

A rebuild frequently turns out to have loose non-source files already **tracked** in the
repo at the pinned base — unrelated plan documents, scratch PNGs, and multiple competing
lockfiles from different package managers. Confirm tracked-versus-untracked before calling
it worktree contamination:

```bash
git ls-files --error-unmatch <path>   # succeeds -> tracked at base, not your artifact
```

Do not delete tracked files from the owner's canonical repo unilaterally; that is the
owner's call. Keep the build isolated so it cannot spread the mess, and raise the multiple
lockfiles as a separate decision — competing lockfiles make the package manager a coin
flip for CI and future contributors, independent of the redesign.
