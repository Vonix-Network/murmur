---
name: development-reporting
description: Use for reports and evidence-bound deduplication.
license: MIT
author: Oro / Vonix
version: 1.0.1
category: software-development
---

<!-- provenance: hermes-oro:software-development/development-reporting sha256:06409fc4a4d10a19; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Evidence-bound development reporting

## Use this skill when

Use this skill when the owner asks what changed recently, what should be posted to a Development Reports channel, whether work was already announced, or how to summarize multiple workstreams without overstating completion.

This skill governs report truth and deduplication. It does not authorize publication, deployment, messaging, or other external effects.

## Low-bandwidth owner mode

When the owner says they are exhausted, overloaded, or cannot follow the technical detail, switch the entire report to plain language rather than appending a translation to a machine-readable block. Lead with the human answer and keep the status vocabulary below intact in meaning, not in wording.

- Open with a direct one-sentence outcome: "Yes — it is ready" or "No — one thing is still broken."
- **When the owner asks for a short message, brevity is the deliverable.** A stated constraint
  like "short", or any sign they are ill, tired, or one-handed, caps the reply at a few lines.
  Drop tables, headers, and per-lane rosters from that reply entirely — a status table is the
  opposite of brief, however accurate it is. Give the outcome, the single blocking fact, and
  nothing they did not ask for. Detail belongs in the durable record, which they can read when
  they have the capacity for it.
- **Answer the question asked, in its own terms, before any context.** "What model?" wants one
  line naming model and provider. "What is that lane doing?" wants what it is working on now.
  "Was any real work done on the app?" wants the user-visible capability that exists — not a
  file count, a crate list, or a test total. Resuming a fleet narration in front of the answer
  reads as evasion, and the owner will ask again in fewer words.
- **"Did any real work land?" is a capability question, not an activity question.** Answer it
  with what a user can now do, or state plainly that the work was internal. Leading with
  changed paths and passing-test totals answers activity and invites the owner to conclude
  nothing product-shaped happened. When the honest answer is "mostly plumbing plus one real
  feature", say that in that order rather than burying the feature in a diff summary.
- Name components by what they do, not by artifact filenames, class paths, or task names. A feature sentence beats a JAR name.
- Explain a blocking defect as cause and effect: what was wrong, what it caused, that it is now fixed and re-verified. Never leave a raw exception class or Gradle task name as the explanation.
- Split outcomes into a plainly-headed done list and not-done list. Make the not-done list explicit; silence reads as completion.
- Close with the concrete actions the owner must choose between, plus an honest caveat naming anything that was not exercised.
- Keep pins, digests, hashes, and evidence paths in the durable records and the collapsed block, not in the prose the owner has to read.

Plain language simplifies wording, never the claim. A partial gate stays partial and an unpublished artifact stays unpublished however simply it is phrased.

## The report is in the owner's language, always

Write every owner-facing report in the language the owner is using. A provider or
model switch mid-session is not a licence to drift: if a reply comes back in another
language, that is a defect in the reply, not a stylistic choice, and the owner will
have to interrupt to correct it.

- **A correction like "why so much Chinese" means stop and answer only that.** It is
  not a request for more analysis. Verify whether the drift reached any artifact
  (source, config, commit message, UI copy) and report that check's result — the
  owner's real fear is that foreign text landed in the product, not that the chat
  was odd.
- **Distinguish chat drift from artifact contamination explicitly.** Scan the diff and
  the rendered page for the wrong script and quote the counts. "Zero non-Latin
  characters in the served page and the diff" is the sentence that resolves it; a
  vague apology is not.
- **Non-ASCII hits in binaries are noise.** A font file or PNG matching a
  character-range search is a byte coincidence, not text. Restrict contamination
  scans to text assets and rendered output.
- **Do not re-narrate the work you were doing** in the correction reply. Answer the
  complaint, give the contamination evidence, and let the owner choose whether to
  resume.

## Short status and “what is built” answers

1. Inspect current artifacts, exact job/session identity, process state, recent tool activity and returned reports; a stale `RUNNING` file or live PID does not prove productive work. Read residual blockers before summarizing a lane.
2. Lead with the user-visible result and list concrete deliverables by type: compiled developer artifacts, authored content, resources, and tested behavior. Keep launch mechanics and hashes out of the main prose unless requested.
3. Qualify each count by what was measured. Authored quest/dialogue entries are definitions, generated structure templates are geometry, and compiled framework classes are code; none establishes completed gameplay. Use “code for” or “partial framework” until registration and player-use evidence support stronger wording.
4. State what an ordinary user can actually do now, or explicitly say no playable user path has been verified. Name the next missing check without presenting it as already passed.
5. Distinguish a returned worker candidate, a parent-rechecked inventory and an independently reviewed integrated product. Preserve material open gaps even when the worker reports all of its own checks passing.
6. Lead with a newly observed safety/outage issue when relevant. Describe a generated-config correction as a config change, not as proof of the active runtime or every future launch. Report containment and any still-unverified restart separately. Check for owned orphan child processes and listeners after a worker wrapper exits; stale progress files, a killed supervisor or a green Gradle exit can coexist with an active test server or failed Minecraft boot.
7. When the owner gives terse status or continuation prompts during a long build, report the current concrete artifact and next missing user-path gate; do not substitute a new plan, a worker-start claim or repeated implementation promises for tested progress. For a beta request, define the acceptance slice explicitly (playable opening versus full campaign), label authored quests and structure hulls as source rather than gameplay, and maintain one in-project register of OPEN gates with the exact observation that closes each. A passing build or complete content count does not establish either beta scope.

For questions about models or who did the work, use `references/model-role-and-timing-reporting.md`; report actual launch evidence and requested reasoning separately from provider attestation.

## When the owner challenges the shape of a diagnosis

A challenge like "is this not the X fix, like before?" is two questions at once, and
both must be answered before any re-explanation:

1. **Did the prior incident exist?** Search the project's own records (report files,
   deploy notes, crash directories) and session history before answering. If there is
   no record, say so plainly — "there was no earlier fix; I checked `<paths>`" — rather
   than implying one was overlooked. An owner's recollection of their own system
   outranks your absence of memory, so the check is mandatory either way.
2. **Was the ranking wrong?** If the owner names a specific fix, re-rank explicitly
   and say which fix is now primary. Do not defend the original order with more detail;
   the challenge is usually about what is *actionable*, not about what is deepest.

The underlying preference: **rank fixes by what the owner can actually apply first**,
and put the theoretically-fundamental fix second. An owner-applicable one-file config
change outranks a panel/JVM change even when the infra change addresses the root cause,
because the root-cause fix is unavailable while access is blocked. State the tradeoff
of the applicable fix honestly instead of presenting it as cost-free.

When live access is blocked, the deliverable is not prose — it is a
credential-independent artifact the owner can apply without you: exact file, one-line
diff, checksum, and the deterministic gate output that proves it works. Report the
access failure as a blocker in its own line, and never let it read as evidence the
service is down or that nothing can be done.



- Hermes session history is an internal record of conversations. It is not external Discord channel history.
- A target-channel API/history read-back is required to claim that an update was posted, was not posted, or is a duplicate.
- Files, worker summaries, test exits, service-active state, and prior assistant prose are evidence inputs, not acceptance authority.
- The owner remains the authority for publication and other external effects.
- Never expose credentials, private payloads, raw environment values, or sensitive traces in a report.
- Disambiguate sibling deliverables before writing: a standalone companion mod and a source fork that inlines the same fix are separate products. Pin the exact repository, tag, release URL, artifact, and release status; never transfer changes, dates, or verification from one sibling project to the other. If the owner corrects the target, discard the prior summary and re-check the corrected target. For the mod-specific tree taxonomy, version-lineage collision, and full-patch-recall procedure, see `skill_view(name='forge-mod-maintenance-fork', file_path='references/mod-optimization-fork-vs-companion-taxonomy.md')` under the `forge-mod-maintenance-fork` skill.

## Key results go in prose, not only in code blocks

On a chat transport a fenced block can arrive truncated — cut mid-line, or shown as
an elided command with no output. When the reader says a result "isn't on the record
in readable form" or "comes through truncated", stop re-sending the same block.

- **State every load-bearing number in a sentence.** A pass/fail total, a hash, a
  commit id, an exit code, a decision — each gets one plain-prose line. Use the code
  block afterwards for context, never as the only place the value exists.
- **Announcing content is not delivering it.** "The pins are in plain text," followed
  by a block that truncates, leaves the reader with nothing and costs another round.
  Put the content in the same message, before any formatting.
- **Prefer prose for anything the reader must verify independently.** If they cannot
  copy a value out of a sentence and check it, the report failed regardless of what
  the block contained.

## "Finished" is not a result

A background-task completion notice is transport, not evidence. It may truncate the
command and carry no output at all.

- **Report the command and the numbers together.** Name what ran, whether it passed,
  and the totals. A notice saying only that something finished is not a report; the
  owner will ask again, and rightly.
- **A polling loop is not a test run.** `sleep N; read the log` exists to wait for
  another job and produces no result of its own. Do not let its completion look like
  a measurement — say what it was waiting on.
- **Never let a truncated notice stand in for an answer you owe.** If the notice does
  not carry the totals, read the log file and quote them.

## A reconcile in a local tree is not a merge

Merging has three separable steps — reconcile the branch, push it, merge the PR — and
reporting step one as step three is the easiest status lie to tell, because the work
*feels* finished once the conflicts are resolved locally.

- **Verify the merge from the remote, not from your worktree.** `gh pr view <n> --json state`
or the branch head on `origin` is the evidence; a clean local merge commit that was never
pushed leaves the PR `OPEN` and `CONFLICTING`. Confirm every PR's state in the same call
before writing the sentence that claims them.
- **Name the three states separately when describing a batch.** "Reconciled locally",
  "pushed", "merged" are distinct. A report that compresses them into "merged next" is
  unverifiable by the reader and, on the evidence above, was simply wrong.
- **Re-check state at the START of the next report, not only at the end of the last one.**
  Between turns a branch can go back to `CONFLICTING` when a sibling PR lands — a batch
  reported merged can be half-merged by the time it is next mentioned.
- **When you find you misreported a state, correct it first and plainly.** Lead the next
  report with the correction and the current verified state; do not bury it under new
  progress, and do not re-derive the whole plan around it.

## Name the mechanism, not the verdict

"Grounded", "confirmed", "verified" are verdicts. A record that carries only verdicts cannot
be re-checked later, cannot be quoted in quest text or docs, and cannot be falsified — so it
is not evidence, it is a claim about evidence.

- **State the concrete thing, then the verdict.** "Collapse-instead-of-death
  (`incapacitation` config, default on), `PartWounds` with `limit`/`groundedTicks`, states
  `need.collapsed`/`need.wounded`" — that sentence can be audited; "survivability is covered"
  cannot.
- **A prior/inherited behaviour needs the precedent quoted.** "Returns `null`, matching the
  parent's own `aconst_null; areturn`" answers the follow-up before it is asked; "returns null,
  that's fine" invites it.
- **When two settings appear to contradict, trace which flag each one gates** before writing
  either down as settled. A conflict you resolved by picking one is usually a mis-reading of
  what the other controls.
- **The same standard applies when correcting yourself.** Replace the wrong claim at its
  location with the mechanism-level replacement; do not append a correction underneath a live
  false statement, and do not leave a superseded "exactly N" count standing once enumeration
  proves otherwise.
- **A gate that cannot fail is not a gate.** Pair every positive assertion with a control that
  should fail — a bogus id, a deliberately wrong version token, a broken recipe — and record
  the control's result next to the pass. "No errors" without a proven error-detecting path is
  ambiguous silence, not evidence.

## Withdraw a wrong number explicitly
A measurement produced by a faulty parser or an unrepeatable run is not "probably
close" — it is withdrawn, and both halves of it go.

- **A total and its failure count are one claim.** A broken tally under-reports
  passes *and* can hide failures inside entries it collapsed, so a `0 failed`
  alongside a suspect total is equally unreliable. Withdraw both, not just the count.
- **If the log is gone, re-run — do not re-derive.** Reconstructing a number from
  memory of a deleted file produces a figure no one can check. A fresh run under a
  stated invocation is the evidence.
- **State the invocation's environment with the number.** Var sets, flags, and target
  selection change totals materially; a total without them is not comparable to any
  other total.
- **Fix the record where the wrong number stands.** Annotating a later document while
  the original claim stays live leaves the false figure authoritative.

## Status vocabulary

Keep these states separate:

1. **Observed** — directly seen in a source or live read-back.
2. **Candidate** — work exists locally or in staging but is not accepted.
3. **Locally verified** — deterministic checks pass for the pinned candidate.
4. **Accepted** — independent fresh verification accepted the exact candidate.
5. **Deployed/live** — a separately authorized effect occurred and was verified.
6. **Announced** — the target external channel returned a successful send response and a fresh history read-back matched it.

### Changelogs are a report artifact

When the ask is a changelog rather than a status report, the same evidence rules
apply: reconstruct from commits, tests, and measured results; state the SYMPTOM
per entry; and verify every checkable claim (module names, config values, hashes,
cost deltas) against the code before committing. Status must match reality — do
not file deployed work under `Unreleased`. See
`references/changelog-curation.md`.

Do not promote an item between states because a later step appears likely. A local test does not prove deployment; a deployment does not prove announcement; session evidence does not prove channel publication.

### Keep a blocker register, not a blocker memory

When the owner's ask is "finish this", the honest deliverable includes a live
register of what still blocks release, kept in the project's own directory. Each
line is one of exactly two shapes:

- `CLOSED` — with the evidence that closed it (the probe, the test, the served
  bytes), never "should be fixed now";
- `OPEN` — naming what would close it and which lane/candidate owns it.

Rules that make it useful:

- **A worker's "Remaining blockers / limits" section is the source material.**
  Read it verbatim and carry each item up; do not summarise the list away as
  "minor gaps". Workers are systematically more honest about their own residuals
  than the parent's summary is.
- **Cross-reference probes against the register.** A failing probe assertion is
  only a release blocker if it maps to an OPEN item; group the failures by that
  item so the count does not read as N distinct defects when it is one.
- **Never report "finished" while any item is OPEN.** Report the count, the
  owner-facing consequence of each, and what you are doing about it. "Almost
  done" with an accurate open list is a better answer than a completion claim
  that the next session has to walk back.
- **Re-verify a CLOSED item's evidence before citing it in a later report** — a
  later successor candidate can reopen a closed line by regressing it.

## Long-running work status cadence

When the owner asks to be kept up to date during a long-running operation, do not rely on occasional interactive replies or phase changes alone. Use a detached, lock-protected notifier with a first update within 15 seconds and a default cadence of 60 seconds. Each update should state the current phase, measurable progress and total when available, rate with explicit units, the latest evidence timestamp, the next gate, and effects not performed.

If the worker exposes only a coarse phase, enrich the report with a bounded read-only counter from the existing worker or status source. Never start a duplicate hash, archive scan, extractor, verifier, or other competing full-file job merely to improve reporting. Treat stale or unavailable progress as `unverified`, not as completion. Phase transitions should trigger an immediate update, and terminal status should be sent exactly once with independent target-channel read-back.

## When a task is withdrawn mid-work

A reassignment ("I'm taking this one, skip it") arrives while you have work in
flight. The deliverable changes shape immediately: it is no longer the fix, it is
an honest accounting of what you touched and what you already know.

1. **Stop the work before anything becomes externally visible.** Cancel a running
   build or deploy, and remove staging artifacts you created. A staged binary or a
   pushed branch left behind is a collision hazard for whoever picks the item up.
2. **Confirm nothing was published.** Prove it from the remote, not from memory:
   the branch is absent or unpushed, no PR is open from you, `origin` is at the
   commit you say it is. "I did not push" is a claim like any other.
3. **Clean the debris and say so** — worktrees, scratch dirs, probe scripts,
   temporary env files. Name what was removed.
4. **Hand over the diagnosis you already have.** A withdrawal does not delete what
   you learned. If you reproduced a defect, state the reproduction and its evidence
   in plain prose, and — critically — say **whether it is the same defect** the
   owner described. Two different bugs in one flow are easy to conflate: the other
   person may fix the one they found and reasonably believe the whole feature now
   works while the defect you reproduced is untouched. Say that explicitly.
5. **Offer the artifact, do not dump it.** "I have a fix ready and discarded it per
   your instruction — say the word and I'll hand over the diff" respects the
   reassignment; pasting a full patch back into the channel does not.
6. **Restate your queue** in one short table so the owner's picture stays accurate:
   what is live, what is theirs now, what is queued behind it.

## Required workflow

1. **Pin the window.** Determine the current time with a tool and define the exact cutoff for “last N hours.” **Done when** the report records the time zone, current time, and cutoff.
2. **Collect candidates.** Search session history, repositories, service evidence, and relevant artifact directories as permitted. Prefer completed changes, verified diagnoses, and meaningful blockers over plans or generic discussion. **Done when** every candidate has a source, timestamp, scope, and status.
3. **Normalize each candidate.** Record product, changed paths/artifacts, user-visible result, verification, and remaining blocker. **Done when** candidate wording does not imply a stronger state than its evidence.
4. **Check publication separately.** Inspect the actual target channel history/API when accessible. Match by stable identifiers, topic, changed paths, and time—not only title wording. **Done when** each candidate is `posted`, `not found in inspected history`, or `publication-unverified`.
5. **Deduplicate conservatively.** Treat “no session match” as insufficient to prove “not posted.” If channel history is unavailable, use `session-evidence-only` and leave external publication unresolved. **Done when** every exclusion has a recorded evidence basis.
6. **Draft the report.** Use concise human prose followed by structured entries. Include only material updates and mark candidate, partial, accepted, deployed, and blocked states explicitly. **Done when** no item contains an unsupported acceptance, deployment, or publication claim.
7. **Gate external effects.** Sending or editing the report is a separate owner-authorized action. If not explicitly authorized, return the draft and the owner action instead of sending. **Done when** no report side effect occurred without authority.

## Research and knowledge-work special case

For server/KB/Wiki updates, distinguish:

- generated inventory or article candidates;
- source/provenance-reviewed research;
- production rows or documents written;
- registered retrieval tools;
- fresh representative retrieval acceptance;
- external announcement.

A linked server ID, article count, staging directory, or successful ingestion command does not prove current content quality, version correctness, or retrieval. Each entry must name the exact server/version identity and the missing gate when coverage is incomplete.

## Stop conditions

STOP and report `publication-unverified` when the target channel cannot be inspected.

STOP and report `candidate-only` when independent verification is absent or stale after an edit.

STOP when two sources disagree about timestamp, candidate identity, deployment state, or publication state. Resolve with a fresh read-only source check; do not average or guess.

## Output shape

Use this compact structure:

- **Window:** time zone, now, cutoff.
- **New reportable updates:** one entry per material update.
- **Already covered:** only items supported by target-channel read-back; otherwise say `not established`.
- **Blocked/unverified:** exact missing evidence and owner action.
- **Effect status:** whether anything was posted or changed externally.

## On-demand references

| Need | Load |
|---|---|
| report candidate matrix and conservative deduplication examples | `skill_view(name='development-reporting', file_path='references/report-evidence-matrix.md')` |
| writing a changelog from existing history (no tags, useless commit messages) | `skill_view(name='development-reporting', file_path='references/changelog-curation.md')` |
| separating model roles, timings, and who did what in a report | `skill_view(name='development-reporting', file_path='references/model-role-and-timing-reporting.md')` |

## Verification checklist

- [ ] time window and cutoff are recorded;
- [ ] each candidate has a source and timestamp;
- [ ] candidate/accepted/deployed/announced states are separate;
- [ ] target-channel read-back was used for publication claims, or publication is marked unverified;
- [ ] no credentials or private payloads appear;
- [ ] no external effect occurred without owner authority;
- [ ] blockers and owner actions are explicit.

## Preserved Oro rules

These rules come from the Oro version of this skill and are not in the
upstream text. Keep them: they encode operator-specific authority and
effect boundaries.

- Disambiguate sibling deliverables before writing: a standalone companion mod and a source fork that inlines the same fix are separate products. Pin the exact repository, tag, release URL, artifact, and release status; never transfer changes, dates, or verification from one sibling project to the other. If the owner corrects the target, discard the prior summary and re-check the corrected target. For the mod-specific tree taxonomy, version-lineage collision, and full-patch-recall procedure, see `skill_view(name='forge-mod-maintenance-fork', file_path='references/mod-optimization-fork-vs-companion-taxonomy.md')` under the `forge-mod-maintenance-fork` skill.
