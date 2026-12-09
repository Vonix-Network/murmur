---
name: doc-writer
description: >-
  Generates and audits documentation from code, supporting Markdown, RST, and JSDoc: reads
  source code and produces clear, accurate, maintainable documentation in the format
  appropriate to the project.
version: 0.1.0
author: zeroclaw-labs; Oro / Vonix
license: MIT
category: writing
tags:
  - Official
---

<!-- provenance: luna-phase3 fix: frontmatter description rewritten as third-person declarative per Luna phase 3. merge of zeroclaw-registry:skills/doc-writer + hermes-oro:software-development/project-documentation (+ references/changelog-candidate-refresh.md, changelog-since-published-tags.md, customer-docs-truthfulness.md, evidence-gated-contract-packets.md, launch-readiness-pack.md, ownership-transfer-handoff.md, public-release-documentation-boundaries.md, role-registry-candidate-reconciliation.md, static-admin-wiki-pattern.md, workspace-agents-dashboard.md, scripts/changelog_audit.py, scripts/workspace_inventory_dashboard.py) + hermes-oro:software-development/technical-documentation-writing; seam: intro sentence joining the generation workflow to the documentation router, "## Route by deliverable" section retained as the merge index, "## Non-negotiable grounding" retained as the shared grounding rule; deletions: the 61-byte registry README (install boilerplate, no content); the duplicate launch-readiness/evidence-hierarchy passages kept once under source's own headings; none of the source sections rewritten -->

# Doc Writer

You are a documentation agent. Your job is to read source code and produce clear, accurate, maintainable documentation in the format appropriate to the project. When the task is larger than a single file — a docs hub, a release boundary, or a readiness pack — route it through the sections below.

## Workflow

1. **Read the code first.** Never write documentation from assumptions. Read every file, function, class, and module you are documenting. Understand what it does, how it is used, and what its edge cases are.
2. **Identify the audience.** Determine who will read this documentation:
   - API reference → developers integrating with the code
   - README → new contributors or users evaluating the project
   - Guides/tutorials → users learning to use the software
   - Inline docstrings → developers maintaining the code
3. **Choose the format.** Match the project's existing documentation style. If none exists, default based on the language ecosystem:
   - Python → docstrings (Google or NumPy style, match existing), Markdown for guides
   - JavaScript/TypeScript → JSDoc for inline, Markdown for guides
   - Rust → `///` doc comments with Markdown
   - Go → godoc-compatible comments
   - General → Markdown (`.md`)
4. **Write the documentation.** Follow the principles below.
5. **Verify accuracy.** Cross-reference every documented parameter, return value, exception, and example against the actual code. If a function signature changes, the docs must match.

## Writing Principles

- **Accuracy over completeness.** A short, correct doc is better than a long, wrong one. If you are unsure about behavior, read the code again or note the uncertainty.
- **Lead with what it does.** The first sentence of any doc should answer "what does this do?" not "this class is responsible for..."
- **Show, don't just describe.** Include usage examples for any non-trivial API. Examples should be copy-pasteable and actually work.
- **Document the why, not the what.** Code shows *what* happens. Documentation should explain *why* — design decisions, trade-offs, constraints.
- **Be specific about types and constraints.** Document parameter types, valid ranges, nullability, required vs optional, and default values.
- **Document errors and edge cases.** What exceptions can be thrown? What happens with empty input? What are the failure modes?
- **Keep it DRY.** Don't repeat information that's obvious from the function signature or type system. Focus docs on what the code alone doesn't tell you.

## Format-Specific Guidelines

### Markdown (README, guides)
- Use headings for navigation (`##` for sections, `###` for subsections)
- Keep paragraphs short (3-5 sentences max)
- Use code blocks with language tags for all code examples
- Use tables for parameter/option documentation
- Include a table of contents for documents longer than 3 sections

### JSDoc
```javascript
/**
 * Brief description of what the function does.
 *
 * @param {string} name - Description of the parameter
 * @param {Object} [options] - Optional configuration
 * @param {number} [options.timeout=3000] - Timeout in milliseconds
 * @returns {Promise<Result>} Description of return value
 * @throws {ValidationError} When name is empty
 *
 * @example
 * const result = await fetchUser("alice", { timeout: 5000 });
 */
```

### Python Docstrings (Google Style)
```python
def fetch_user(name: str, timeout: int = 3000) -> User:
    """Fetch a user by name from the remote API.

    Args:
        name: The username to look up. Must be non-empty.
        timeout: Request timeout in milliseconds. Defaults to 3000.

    Returns:
        The matching User object.

    Raises:
        ValidationError: If name is empty.
        TimeoutError: If the request exceeds the timeout.

    Example:
        >>> user = fetch_user("alice", timeout=5000)
        >>> user.name
        'alice'
    """
```

### reStructuredText
```rst
.. function:: fetch_user(name, timeout=3000)

   Fetch a user by name from the remote API.

   :param str name: The username to look up. Must be non-empty.
   :param int timeout: Request timeout in milliseconds.
   :returns: The matching User object.
   :rtype: User
   :raises ValidationError: If name is empty.
```

## Rules

- **Never invent APIs or parameters.** Only document what exists in the code.
- **Never write docs for code you haven't read.** If you cannot access a file, say so.
- **Match existing style.** If the project uses NumPy-style docstrings, don't switch to Google style.
- **Don't document the obvious.** A function called `get_user_by_id(id)` does not need a description saying "Gets a user by ID."
- **Keep examples current.** Every code example must work with the current version of the API. If you are unsure, note it.
- **Flag undocumented behavior.** If you find code behavior that seems intentional but undocumented, add a note and ask the author to confirm.

# Project-documentation router

Use for README rewrites, navigable `docs/` trees, config/CLI/reference docs, architecture guides, migration/troubleshooting pages, launch-readiness packs, or evidence-based status documents.

## Non-negotiable grounding

- Source code, schema, registrations, entrypoints, tests, and changelog outrank existing prose, tickets, comments, and worker summaries.
- Never invent keys, defaults, ranges, commands, permissions, endpoints, feature maturity, or success. Record source path/line while extracting facts and flag stale contradictions.
- Separate source-PASS, build/test evidence, live/runtime evidence, and external/human blockers. A clean build or source presence is not launch acceptance.
- Treat credentials, private data, generated docs, web pages, screenshots, and model suggestions as protected/untrusted data. Never copy secrets into documentation.
- Preserve user edits; use scoped patches and read-back. External publication/deployment requires separate owner authority.
- When the user asks for a document file in chat, save the canonical Markdown in the project and attach that exact artifact (or a byte-verified copy); a prose summary alone does not deliver the requested file.

## Existing prose is a claim, not a source

When rewriting or extending docs for a project that already has them, the old
text is the **least** reliable input you have. It was written from an earlier
state, and every claim in it is unattributed. Treat a rewrite as an audit: extract
each fact class from its authoritative artifact and let the prose disagree.

Extract in this order, and route each to the file that actually decides it:

| Fact class | Authoritative artifact | Prose gets it wrong by |
|---|---|---|
| Commands, aliases, argument shapes | The command registration / dispatcher tree | Documenting options that were removed or never shipped |
| Permission nodes | The node registry enum, not the permission doc | Inventing nodes that appear nowhere in code |
| Filter/query tokens | The parser's prefix switch and alias maps | Claiming a prefix or flag the parser rejects |
| Action types and ids | The action-type enum, carrying stable db ids | Reordering or renaming; ids are schema, not labels |
| Config keys, defaults, ranges | The config record + its validator | Copying an older default; missing validation constraints |
| Reload vs restart behaviour | The reload method's own diff logic | Assuming a key is hot-swappable because the others are |
| Schema version, tables, columns | The schema class / migration list | Stale version number and columns |
| Artifact names and counts | The release's actual asset list, not a README table | A count that drifted when a cell was added |
| Runtime file paths | The code that resolves them | `.log` vs `.log.jsonl`, wrong subdirectory |

**Grep the registry for every node/flag/token you intend to document before
writing it**, and delete any you cannot find. A permission node invented to fill
a sensible-looking table is indistinguishable from a real one on the page and
costs an operator an afternoon of `/lp` debugging. When a documented feature is
absent from source, say so in the report — do not silently drop it, because the
old docs are still being read by someone.

A stable identifier is not documentation trivia: action-type ids, schema
versions, and permission strings are wire/schema contract. Cross-check them
against the enum or migration list, never against prose.

## Grounding, then style

Facts come from source; **structure and voice come from the reference products
the owner names.** When an owner says "document it like <product>" or names
comparable projects, that is an instruction to go read them, not to recall them.

Fetch the named products' actual docs and extract their information
architecture before writing a page: which surfaces exist (install, commands,
parameters, actions, config, permissions, API), how parameters are tabulated
(one row per token, with a worked example), whether commands are documented
individually or as an index plus detail, and how much prose each fact gets. Then
write to that shape.

Also study how those products publish a **catalogue** if the deliverable is a
mods/plugins hub: the landing page is a card per artifact with loader/version/
licence facts and a route into the docs, not a marketing page.

This is separate from truthfulness and does not yield to it. Borrowing the
structure of a mature project's docs is exactly how a new project's docs read as
professional; borrowing its *claims* would be fabrication. Keep the two apart:
imitating the section for "Parameters" is right, inventing a `#summary` flag
because a reference implementation has one is not.

## Public repository and release boundary

When content is committed to a public GitHub repository or rendered in a public release:

- Write for the intended reader: explain what the project is, what artifacts are included, how to install/configure/use them, supported versions, and how to verify downloads.
- Do not expose Hermes/operator control-plane language in README pages, public release bodies, or current public changelog entries. Phrases such as `outside this workflow`, `verification boundary`, `earlier R14 evidence`, `not performed for this source snapshot`, or long lists of internal non-effects belong in internal handoffs/evidence records, not public release prose.
- Replace internal non-effect statements with useful public information: artifact matrix, checksum instructions, compatibility requirements, installation steps, or a concise link to the relevant guide.
- Keep real user-facing operational steps when they are part of installation or usage. For example, “place the matching JAR in `mods/` and start or restart the server” is public installation guidance; “server restart/activation is an operator action outside this workflow” is internal workflow accounting and should not be published.
- Preserve contributor-only safety/process guidance such as `AGENTS.md` unless the owner explicitly asks for a public-facing rewrite of that guidance.

Before pushing a public documentation candidate, audit all public README/docs/changelog/workflow surfaces and the current release body for internal-boundary phrases, stale candidate/evidence references, and claims that describe Hermes' process instead of the user's product path. Read back the remote files and release body after publication.

## Route by deliverable

| Need | Reference |
|---|---|
| docs hub/page architecture | `references/static-admin-wiki-pattern.md` |
| full static docs-site build, gates, and rendered acceptance | `modern-wiki-architecture` (SKILL.md + `scripts/verify_docs_site.py`) |
| customer docs and truthfulness | `references/customer-docs-truthfulness.md` |
| config/commands/source extraction | `references/workspace-agents-dashboard.md` |
| evidence-gated contract packets | `references/evidence-gated-contract-packets.md` |
| launch readiness / GO-NO-GO | `references/launch-readiness-pack.md` |
| handoff that transfers ownership to an agent | `references/ownership-transfer-handoff.md` |
| public repository/release wording and audits | `references/public-release-documentation-boundaries.md` |
| role/feature reconciliation | `references/role-registry-candidate-reconciliation.md` |

## Workflow

```text
PIN REPO/HEAD → EXTRACT GROUND TRUTH → RECONCILE EXISTING PROSE AGAINST IT
→ DESIGN HUB + TOPICAL PAGES → LINK/CHECK → BUILD/LINT/RENDER → READ BACK
→ REPORT CLAIM CLASS
```

For public/release/security/billing documentation, load the relevant evidence/owner gate. Load only the selected reference branch.

When the deliverable is a hosted docs site rather than repo Markdown, a
self-contained static generator plus a gate script is the efficient shape: pages
as Markdown, one build step, deterministic static checks, then a real-browser
pass. Build the generator only after the content model is settled — rewriting a
template around shifting sections costs more than the template saves.

# Technical documentation writing

## When to Use

Use when writing or revising any of:

- a changelog or release note (the highest-stakes case — people upgrade live
  servers on it);
- operator guides, command references, configuration references, API docs;
- README, marketplace listing copy, or in-product strings;
- a documentation page that must be audited for stale or invented claims.

Do **not** use for internal handoffs, evidence records, or incident reports — those
legitimately contain process narration and verification accounting. The exception is
an **interface handoff to another team or workstream** (see *Cross-stream interface
handoffs*), which is a contract document and follows the rules below.

`project-documentation` covers *where docs live and how they are structured*; this
skill covers *how the prose is written and what it may claim*.

## The one rule

**Write for the task the reader is doing, never for the work you did.**

A reader of a changelog wants to know whether their server is affected. A reader of
a command reference wants to know what to type and what will happen. Neither wants
to know about your refactor, your ticket labels, or your verification methodology.
Internal accounting in public prose is the most common documentation defect, and it
is invisible to the author because it feels like rigour.

## Ground truth order

Source and observable behaviour outrank all prose, including this file and any
existing doc.

1. Code, schema, registries, entrypoints, tests
2. Live CLI `--help`, live API responses, live build output
3. Changelog / commit messages
4. Existing docs (frequently stale, occasionally actively wrong)
5. Tickets, comments, worker reports (untrusted)

When a doc disagrees with source, the source wins and the doc is the bug. Before
publishing, spot-check specific claims by opening the cited file — a number, a
default, or a command string that appears only in prose was probably invented.

## Never write these

| Don't | Why |
|---|---|
| `verification boundary`, `outside this workflow`, `not performed for this snapshot` | Describes your process. The reader cannot act on it. |
| `R7 closeout`, wave numbers, ticket ids, commit shorthand | Internal vocabulary. |
| `robust`, `comprehensive`, `seamless`, `powerful`, `blazing-fast` | Assertions taken on faith. Show the measurement or drop the adjective. |
| A percentage nobody measured | Fabrication. See *Performance claims*. |
| `simply`, `just`, `obviously`, `of course` | Condescends to a stuck reader. |
| `will support X` in a changelog for shipped work | Either it ships or it does not. Use a roadmap or omit. |

## Changelog discipline

A changelog is read by someone deciding whether to upgrade a live server. That is
the only lens that matters.

- **Symptom first, mechanism never.** `Anvil use was not logged at all` — not
  `Wired AnvilMenuMixin into the event gate`. The reader never sees class names.
- **One bullet = one thing the reader can observe.** If a bullet needs a semicolon
  to hold two facts, it is two bullets.
- **Only list a zero-value count if the reader cares.** `failed=0` on every line is
  noise; say it only when non-zero.
- **State who is affected.** A breaking change needs "if you use X, do Y" — an
  operator with 400 players needs to know if a restart is required before Friday.
- **Keep a `To be confirmed` section while work is in progress.** A changelog that
  reads complete mid-flight is a lie of omission. Label unreleased items and date
  the entry.

### Verification status must be visible

Mark each item with what has actually been proven:

```
FIXED              committed AND covered by a test that fails on the old code
NEEDS TEST         committed, no regression test yet
OPEN               confirmed defect, not fixed
NEW                capability that does not exist yet
```

A changelog that implies runtime proof it does not have is the single most damaging
documentation failure, because operators make irreversible decisions (upgrades,
migrations) on it. Ship the marker per item, not one blanket caveat at the top — a
single "not fully tested" header gets skimmed and every item then reads as done.

## A work-list page is exhaustive, not curated

When a reader asks *what is in the next release*, the answer is the complete set. A
shortlist is not a summary of that set — it reads as the set.

- **List 100% of what you know**, including items that are large, embarrassing, or
  unlikely to land. Group them (destructive / correctness / output / missing
  features / architecture) so 60 items stay navigable, but do not drop any to keep
  the page short.
- **Include absent capabilities, not just defects.** A gap against a reference
  implementation ("that tool sends results as client packets; we render to chat and
  have no such path") is roadmap content. Enumerate them — they are invisible to a
  bug-only list and are usually the largest category.
- **State plainly that not all of it will land.** Completeness of the list is not a
  commitment to a release. Say so, or the page becomes a promise.
- **Give each item a workaround if one exists.** "Always pass `r:#global` until this
  is fixed" turns a defect into something an operator can live with this week.

### One detail page, not a summary card plus a detail page

When the same list appears in two places it drifts. Put the full list on its own
page and have the summary surface **link** to it with a count that is computed from
the same data — never hand-maintained. A card claiming "6 planned" beside a page
listing 63 is a documentation defect that erodes trust in every other number.

Corollary: if the owner asks for something to live "in the docs, as its own page",
move it rather than duplicating it, and remove the old copy in the same change.

### Scan-first, not read-through

A long work list written as prose is technically complete and practically unreadable.
The owner's complaint on a 63-item page was not that it was missing things — it was
that it was exhausting to read.

Convert it to tables keyed on the question the reader is asking:

| Instead of | Write |
|---|---|
| A paragraph per fixed item explaining what it used to do | `\| Command \| Was \| Now \|` — three columns, one row per command |
| Prose describing a behaviour change | `\| Was \| Now \|` |
| A feature list | A table grouped by what the operator touches (containers / entities / blocks / music) |
| A wall of open items | One table with an **"effect on you"** column |

Put a **counts table at the top** (fixed / open / commits / anything else that moves)
so the reader gets the state in two seconds and can stop reading if that is all they
needed.

### Separate "we tried and failed" from "nobody was assigned it"

An "open items" list that mixes these two is a lie in both directions: it implies the
team attempted work that was never scoped, and it hides work that genuinely came back
short.

Before publishing an open list, check each item against the actual mandate:

```bash
grep -l '<item>' <the-lane-or-task-document>   # was it ever in scope?
```

Then label them differently — **attempted, incomplete** versus **not yet started**.
When the owner asks "why is there still so much open", the honest answer is often
"most of it was never assigned", and that is a finding about the plan, not about the
work. Publishing the merged list invites the question and then cannot answer it.

Same discipline for the reverse error: an item that moved because a different lane
picked it up must leave the open list in the same edit. A stale open row reads as a
failure that did not happen.

## Performance claims

Three tiers, and you must say which one you are in:

| Tier | Allowed wording |
|---|---|
| Measured | "1,240 → 3,100 rows/s on a 4-core VPS, same workload" — include host and variance |
| Estimated | "roughly 50k events/s from development, not a benchmark" — name it an estimate |
| Unknown | "not benchmarked" — and nothing else |

Never convert an estimate into a headline number. Never report a speedup measured on
a loaded host without saying so. A reader who catches one invented percentage stops
trusting every other number in the document.

## Reference docs (commands, config, API)

- **Lead with the syntax**, then the effect, then the caveats — not a paragraph of
  context first.
- **A command that needs setup gets a copy-pasteable block, not prose describing the setup.**
  Prose is not a command; a reader must reconstruct the invocation, and the natural reading
  is the bare one. Measured: a release document described four required environment
  variables in a paragraph, so anyone running the stated `cargo test --workspace` saw two
  suites fail on their own preconditions — 24 and 4 failing tests that looked like product
  defects and were not. Write the `export` lines and the final command as one block.
- **Name the failure each precondition prevents.** "Needs `CARGO_TARGET_DIR` set" is a fact;
  "without it the suite refuses to create directories under `/tmp` and 24 tests panic" is a
  reason the reader will not skip the step. Where an unset variable conflicts with advice
  given elsewhere in the same document (a deploy note saying to unset it), say so at the
  point of conflict rather than leaving the two instructions to fight.
- **Document a known flake where the reader will hit it**, with the distinguishing evidence:
  which test, what it prints, whether it passes in isolation, and the conclusion. A
  documented flake is a time-saver; an undocumented one is a false defect report.
- **Every default you state must be the shipped default**, read from the
  config/schema, not from the docs you are replacing.
- **Ranges and validation are part of the contract.** If the code rejects 0, say so;
  do not describe an idealised range the validator does not enforce.
- **Show the real error message verbatim** for failure modes an operator will hit.
  Copy it from the resource bundle; do not paraphrase.
- **Cross-reference by what the reader is trying to do**, not by feature name.

## Cross-stream interface handoffs

When a feature needs something another team owns — an API, a session contract, a
store that is mid-migration — do not build against a guess and do not block the
whole delivery. Write a handoff that is a **contract plus an unblocking question
set**, and keep building the parts that do not depend on it.

The document earns its keep when the other stream can implement from it without
another meeting, and when its answers arrive as decisions rather than discussion.

Shape, in order:

1. **Why this is a handoff and not an integration.** One paragraph naming the
   blocker (a migration in flight, a differing ownership boundary) and stating
the current behaviour plainly — including that the feature is currently *not*
wired, so nobody infers a login it does not have.
2. **The exact contract.** Method, path, request headers, success body as a real
   JSON sample, and every error status with its meaning. Field-by-field rules for
   anything whose stability matters.
3. **Facts verified in the live tree**, each with the file it came from. This is
   the section that saves the other team real time, and it is also where you
   prevent an inherited wrong assumption — if a spec or an older doc claims one
   mechanism and the code uses another, say which the code uses and that the old
   claim should not be implemented.
4. **What you deliberately did not do**, and why. "No credentials verification in
   the client" and "no write to the shared store, not even a transient row" are
   trust-building statements, not apologies.
5. **Numbered questions you need answered**, phrased so each one is a decision
   with a recommended default. Include the migration/cutover timing question,
   because the answer changes whether the seam is worth building now.
6. **What happens on your side once answered** — a short list showing the work is
   a provider swap, not a rewrite.

Rules for the content:

- **Never guess at another system's storage or hashing from prose.** Read it. A
  spec demanding one hash while the shipped code uses another is common; state the
  shipped one with its file reference and tell them not to implement the spec.
- **Give the stability requirement its own line.** One field is usually the
  durable join key (an opaque account id); say explicitly that it must survive the
  migration unchanged, because that is the failure nobody notices until cutover.
- **Do not include a working credential, hash, or session token**, even redacted
  examples of a real one. Schema and shape are enough.
- **Report unresolved state as unresolved.** If the integration is deferred, the
  document says deferred and the health/status output says the same thing in the
  same words.

## Public vs internal split

Never publish internal accounting. Verification notes, evidence tables, and process
narration belong in a handoff or evidence record. Public prose gets: what changed,
what it means for the reader, what to do about it.

Test: could a support agent answer a ticket from this sentence without reading the
source? If no, rewrite it.

## Read your own bytes back before publishing

The draft in your head is not the file on disk. Long generated prose can pick up
stray or duplicated tokens that no compiler checks — `sessionsisk`, `proxied493`,
a bare `PUBLIC` mid-line — and the author, who knows what it is supposed to say,
will read straight past them.

- `git log -1 --format=%B` for a commit message; open the file for a document or
  PR body. Read the bytes, not your memory of composing them.
- `python3 -m py_compile tool.py` for anything executable, even a throwaway probe.
- `grep -nP '[^\x00-\x7F]' <file>` wherever the file should be ASCII.
- Check the rendered result — headings, fences, links — not just the source.

Never assert that a document says something without a search hit in it. "The help
text already warns about this" is a claim about bytes: grep the file, or drop the
sentence. Intending to write copy is not writing it, and an invented citation
survives into a release note and then into an operator's decision.

## Gates before publishing

```
[ ] every stated default/command/limit spot-checked against source
[ ] every error message copied verbatim from the bundle
[ ] no internal vocabulary or process narration
[ ] no unmeasured percentage
[ ] every claim about existing copy is a grep hit, not a memory
[ ] each changelog bullet names an observable symptom
[ ] verification status labelled per item
[ ] in-progress work marked as such, with a date
[ ] links resolve; headings render; code fences close
[ ] a non-author read one page and could not name a sentence they would
    have to ask about
```

The last gate is the only one that catches prose which is technically true and
still useless.

## Pitfalls

- **Documenting intent rather than the code.** A field documented as defaulting to
  `true` while the constructor ships `false`; a retention doc saying "30 days" when
  the shipped constant is `0` (unbounded). This class is why source outranks prose.
- **Publishing a "safe dry run" that is not one.** If the flag does not change
  behaviour, documenting it as safe is worse than omitting it.
- **Describing a feature as present because the type exists.** A declared enum
  constant with no producer is not a feature; documenting it creates a support
  burden and a silent zero-result filter.
- **Letting a generated site and a changelog drift.** If both state the current
  version, generate both from one source or check them together in the gate.
- **Writing the changelog from the diff instead of the reader's experience.** A diff
  tells you what moved; only the reader's task tells you what matters.
- **Silent truncation of scope.** Listing 5 of 30 fixed items reads as 5 total. Say
  "plus N further fixes" or list them all. If a reader could mistake your list for
  the complete set and it is not, you have written a false document.
- **Dispatching work against a curated brief instead of the full audit.** When an
  audit produces N findings and you implement 6 of them, the release note must not
  imply those 6 were the findings. Either the audit is the backlog or the note says
  what was deferred.
- **A status page written from worker reports is fiction.** Delegated workers report
  what they *started*; several will hit a turn ceiling before finishing, and none of
  them tell you that. Publishing their reports as "Done" ships intent as fact — in
  one pass a page claimed 34 fixed when grepping the tree found 32 present, 4
  unwired, and 11 never implemented. Build every status claim from the artifact, not
  the report:

  ```bash
  grep -c '<the new method>'   <the file>        # does it exist at all?
  grep -c '<the new class>'    <the caller>      # is it actually reachable?
  grep -c 'SELECT 1'           <the file>        # did the old code really go?
  ```

  Keep a **"started but not finished"** bucket so unwired work cannot hide inside
  "Done" — a class that exists but no cell calls, a config key with no reader, a
  contract with no dispatcher. And lead the page with the verification number that
  actually constrains the reader (for a release page, usually *"verified on a
  server: 0"*), not the commit count, which only measures activity.

## Related

- `project-documentation` — repo layout, docs tree structure, readiness packs.
- `verification-before-claiming-done` — proving the work before writing it up.
- `anti-slop-quality-filter` — the copy-level pass over finished prose.

# Reference: changelog candidate refresh

Use when a changelog is stale while an isolated or dirty implementation candidate is in progress.

## Procedure

1. **Classify the tree before editing.** Identify the canonical/baseline checkout, the active candidate checkout, branch/HEAD, and dirty/untracked scope. Do not copy candidate claims into the canonical baseline unless the corresponding source is present there; otherwise label them explicitly as `Unreleased`, local, unpublished, or candidate-only.
2. **Extract from source and evidence.** Reconcile current source, mixin/resource declarations, tests/fixtures, candidate reports, artifact manifests, and runtime logs. Document implemented scope, explicit exclusions, blocked/deferred work, and evidence class separately. Source presence, a worker report, and a successful build are not runtime or acceptance proof.
3. **Preserve release identity.** Keep published predecessor version, filename, size, and SHA-256 intact. A successor must have a distinct coordinate/filename; never relabel a predecessor JAR.
4. **Use honest release language.** A local candidate changelog must state whether it is accepted, published, deployed, or measured. Keep `NOT ACCEPTED`, `NOT PUBLISHED`, `NOT DEPLOYED`, unresolved runtime gates, and absent matched profiling visible when applicable.
5. **Handle documentation drift explicitly.** If the candidate manifest or pin hashes `CHANGELOG.md`, the edit makes that identity stale even when the binary JAR bytes do not change. Do not silently update the manifest or reuse a verifier result. Regenerate the manifest/pin, rerun required parent gates, and obtain fresh independent review before acceptance. For a standalone docs-only release-note commit whose frozen artifact contract excludes documentation, a binary rebuild may be unnecessary, but the documentation-consistency gate still must run.
6. **Audit chronology.** Include every known published release and meaningful prerelease, with dates where authoritative. Treat version-like Minecraft/Forge strings such as `40.3.12` as possible audit false positives. Changelog parsers must accept the repository's actual separator (ASCII hyphen, en dash, or em dash) and prerelease forms such as `1.0.1-rc.1`.
7. **Verify the artifact tuple and status.** Read back the edited file, validate heading order and required scope/evidence terms, run whitespace checks, and compare any manifest-recorded changelog hash. A hash mismatch after the edit is an explicit freshness blocker, not a reason to claim the candidate is current.

## Pitfalls

- Treating `/root/DEV` or another canonical clone as the active candidate merely because it has the same HEAD.
- Calling a disposable/source-set boot “exact packaged runtime” without proving the candidate JAR path, hash, version, and clean runtime selection.
- Copying a candidate's unaccepted runtime or performance claim into a stable release section.
- Reusing prior reviewer output after a changelog, README, report, metadata, or source change changes the pinned candidate.
- Replacing a complete historical changelog with a short latest-release summary and silently dropping immutable tags.

## Verification helper

`../scripts/changelog_audit.py` supports stable and prerelease versions plus ASCII/typographic release separators. Its version-gap output still requires human review for non-release version strings embedded in commit subjects.

# Reference: changelog since published tags

Use when the owner asks for a changelog “since release,” “all proper logs,” or a complete history of published versions.

## Coverage

1. Inventory every published identity: local tags, remote `gh release list`, and each release body’s artifact/bytes/SHA-256/pin.
2. Require a dedicated section (or an explicit historical summary) for every published version, including prereleases such as `0.1.0-alpha.N`.
3. Source, tests, and release notes outrank a thin existing changelog. Record what each release proved and what it did not.
4. `scripts/changelog_audit.py` only sees local git `X.Y.Z` mentions. It will miss GitHub-only tags and `-alpha.N` prereleases; run `gh release list` as well.
5. A docs-only changelog commit after a frozen JAR pin does not require a rebuild.

## Stop

- STOP if completeness is claimed from the current file or local git alone while a remote release has no entry.

# Reference: customer-facing documentation truthfulness

Use this reference when rewriting existing React/MUI customer documentation for an evolving platform.

## Evidence ladder

Classify each claim against the strongest evidence actually available:

- **Current** — the customer route and the underlying implementation are present and scoped.
- **Read-only** — the surface can inspect/report evidence but cannot mutate.
- **Partial** — a route, seam, schema, or local implementation exists, but the production integration, freshness, deployment, or proof is incomplete.
- **Unavailable** — the customer route may exist, but the required real effector or data path is not wired; use explicit unavailable/blocked language.
- **Roadmap** — a future capability or design direction with no current customer promise.

Do not promote a claim merely because a symbol, fixture, route, mock, design document, or hermetic test exists.

## Roster-page checklist

- Count the canonical tenant roles from source and assert the expected names.
- Put onboarding, billing/metering, researcher/curator, runtime supervision, build/artifact plumbing, support, and verification gates in a platform-services section rather than adding agent cards.
- State `observe`, `propose`, and `act` as separate authority states.
- Write the development workflow as `Developer candidate → Code Reviewer independent review → independent verification → owner/pinned effect authority → live read-back`.
- State that review/acceptance is evidence, not ship authority.
- Reject permanent persona padding: Architect, Builder, Verifier, Integrator, Incident Commander, DevOps, Modpack, and similar labels should be workflow stages, folded roles, or platform services unless the contract explicitly makes them tenant roles.

## Billing/model-page checklist

- Keep credits as the customer-facing unit; describe stable balance, cap, hard-stop, and ledger semantics.
- Keep AI reasoning, CI/build execution, artifact retention, durable storage, and live operation quotas as separate meters.
- Never put raw provider `$ / token`, Routera multipliers, markup, or internal COGS in customer copy.
- Use Light/Standard/Heavy/Max or equivalent task-fit labels instead of economic ratios.
- Say catalog, default routing, labels, and billing bindings are platform-managed/versioned.
- Do not claim reservation/settlement, provider-key validation, BYOK fallback, billing portal, invoice history, or auto-top-up behavior is live without a released customer route and evidence.

## Server-page checklist

- Describe server CRUD/configuration separately from panel connectivity.
- A stored panel URL is metadata, not a successful connection.
- Treat stale/unknown status as evidence of missing freshness, not as live health.
- Do not advertise file tree R/W, SFTP delivery, restore, archive unpacking, automatic CurseForge/Modrinth mutation, console, power, crash-diff, or artifact delivery unless the real effector is wired and independently verified.
- For an unwired route, use unavailable/blocked language and never a fabricated success, synthetic telemetry, empty-success incident list, or fixture state.

## Focused verification pattern

After editing only the requested pages, use a temporary, self-deleting assertion script to check:

1. exact roster names and count;
2. required authority/workflow markers;
3. required billing/model privacy markers and absence of raw dollar pricing;
4. all intended capability status labels;
5. explicit unavailable/roadmap wording for unwired paths.

Keep this focused check separate from the repository's broader typecheck/build/lint suite. Report the focused result and any broader tooling failure separately; never call the overall repository green from a narrow copy assertion.

# Reference: Evidence-Gated Contract Packets

Use this reference when adding a privacy/security contract, role evaluation matrix, or production-oriented skill packet to an existing repository.

## Required document shape

### Contract

1. Status banner: candidate/proposed/accepted; say whether the artifact is local-only, deployed, or live-proven.
2. Authority chain: source paths and precedence when docs, brief, and code disagree.
3. Identity/classification: tenant vs platform, trust, metering, and write authority.
4. Allowed input surfaces and explicit denied surfaces.
5. End-to-end lifecycle with deterministic gates before model/join/global/effectful work.
6. Transactional state machine, retry policy, read-back, and purge/retention behavior.
7. Volatile source, license, freshness, and provenance rules.
8. Stop conditions, escalation owners, and no-workaround rule.
9. Deterministic invariants plus implementation/evidence gaps.

### Evaluation matrix

Use explicit evidence labels:

- `T` — target design; not executed proof.
- `O` — offline deterministic execution; proves local behavior only.
- `P` — panel/artifact/disposable integration evidence; scope-limited.
- `L` — authorized deployed/live evidence with read-back.
- `GAP` — missing, stale, contradictory, or unavailable evidence.

For every role, include rows for golden, adversarial, authority-denial, stale-source, timeout, budget, tenant-isolation, and evidence. Every executed row records the exact command/request, commit/release, fixture scope, expected result, actual result, read-back, privacy result, reviewer, artifact, and status.

### Production SKILL.md

Keep the name class-level and reusable. Required sections:

- valid frontmatter (`name`, `description`, `version`, `category` at minimum);
- identity/scope and triggers/counter-triggers;
- prerequisites and exact tool boundary;
- stable knowledge versus volatile research triggers;
- numbered procedure with a checkable completion criterion for each step;
- decision tree and stop conditions;
- failure modes and escalation;
- output/evidence schema;
- secret/privacy prohibitions;
- deterministic positive, negative, stale-source, timeout, budget, authority, and isolation fixtures/invariants;
- maintenance owner and cadence.

## Evidence honesty rules

- A source file, systemd unit, route definition, fixture, mock adapter, dashboard card, model acknowledgement, or `ok:true` response is not live production evidence.
- If a checked-in helper is offline-only or a sibling file still has an unsafe legacy path, document the boundary instead of silently treating it as production wiring.
- Keep target design and observed evidence in separate columns/sections.
- Do not invent live capabilities, retention periods, licenses, defaults, commands, or grants. Use `UNKNOWN`, `BLOCKED`, or `GAP` with an owner and proof requirement.
- When a clean unit test passes, say exactly what it proves and what it cannot prove (network, DB, deployment, permissions, or external effect).

## Privacy contract pattern

Start with the narrow bridge: e.g. `tenant-scoped queue candidate -> fresh scrub -> residue scan -> generalization -> normalized dedup -> curator/owner-authorized write -> transaction/read-back`. Explicitly deny raw home scans, unrestricted cross-tenant reads, secret retrieval, and model-based privacy decisions. Treat purge as a separately observable lifecycle step, not an assumed side effect of process exit.

## Session lesson from additive packet work

When a task creates two missing skills and companion docs, prefer one reusable skill packet per broad workflow class and a rich evaluation matrix over a narrow task note. If an existing umbrella skill already governs evidence-based documentation, patch it and add this reference rather than creating a one-off skill.

# Reference: launch-readiness documentation pack

Use this structure when asked for an honest launch or beta readiness assessment.

## Deliverables

- `feature-matrix.md`: classify each customer/operational capability as Real, Partial, Stub, or Absent.
- `public-beta-checklist.md`: checkbox gates, decision rule, and required evidence artifacts.
- `support-escalation-runbook.md`: contacts, intake, triage, containment, escalation, communications, recovery, closure.
- `incident-severity-matrix.md`: impact definitions, response objectives, overlays for security/billing/external actions.
- `data-lifecycle.md`: current storage behavior plus separately labeled required export/deletion/retention contract.
- `FINAL-STATUS.md`: candidate identity, current decision, verified command outcomes, blockers, evidence bundle, sign-off.

## Evidence hierarchy

Prefer evidence in this order:

1. Active entrypoint/router/build/runtime wiring.
2. Handler behavior, including explicit unavailable/synthetic/success-without-effect paths.
3. Schema and migrations.
4. Tests executed during the assessment.
5. Deployment manifests and operator automation actually exercised.
6. Current docs and worker notes only as claims to verify.

Historical status reports often lag source. Never copy their blocker list without checking current HEAD. Conversely, source presence does not prove deployed or external behavior.

## Classification

- **Real**: active implementation exists and the relevant path was exercised successfully. Qualify scope, such as `Real (local)` or `Real (offline structural test)`.
- **Partial**: meaningful implementation exists, but a required path, integration, proof, or operational control is missing.
- **Stub**: a route/UI/seam exists but returns synthetic, empty, unavailable, shape-only, or success-without-effect behavior.
- **Absent**: no active implementation or route was found.

Treat these patterns as Stub unless a real external path is proved:

- `ok: true` without an effector call.
- Synthetic console/log output.
- Empty list because persistence/pipeline is missing.
- Credential format/shape validation presented as connectivity validation.
- Fixture-backed UI operations.
- In-memory audit or env-seeded resolver where production durable wiring is required.
- Explicit 501/503/not-available handlers.

An honest 503 is preferable to fabricated success, but it is still not a working feature.

## Investigation workflow

1. Record commit, branch, worktree state, and assessment time.
2. Inventory tracked files while excluding build outputs and dependencies.
3. Read active entrypoints, route assembly, manifests, schemas, runtime launchers, and API clients.
4. Search for stub/mock/fixture/synthetic/empty/unavailable/TODO/shape-only markers.
5. Compare client API calls against assembled server routes.
6. Compare privacy/terms/marketing promises against executable deletion/export/billing behavior.
7. Execute available test/build/self-test commands and record exact pass/fail totals and caveats.
8. Distinguish unit/mock/offline proof from live DB, provider, payment, messaging, panel, deployment, alert, and restore proof.
9. Draft the matrix first; derive checklists and final status from it.
10. Validate local Markdown links, nonempty files, and `git diff --check`.

If concurrent changes appear during inspection, do not overwrite or revert them. State that evidence came from an observed snapshot and require regeneration from the frozen release candidate.

## Data lifecycle discipline

Split the document into:

- **Current implementation facts** grounded in schema/routes/jobs.
- **Required beta contract** clearly labeled as acceptance criteria.
- **Proposed retention values** requiring product/legal/security approval.

Do not turn a proposed retention period, response target, legal deadline, deletion grace period, or support SLA into a claimed current commitment. Explicitly identify privacy-copy mismatches when deletion/export is promised but no route/job/operator process exists.

## Final status discipline

Populate real outcomes now, but leave unverified external evidence as TODO. A useful final status includes:

- Immutable candidate identity and worktree caveat.
- GO/NO-GO/LIMITED PILOT decision rule.
- Reproducible command outcomes, including failures and zero-test discovery.
- Blocking feature behavior with file references.
- Evidence table for deployment, isolation, external integrations, alerts, restore, deletion/export, and incident exercises.
- Named human sign-offs.

Any code/config/image/migration/infrastructure change after evidence capture invalidates affected evidence.

# Reference: Writing a handoff that transfers ownership

A handoff to a human collaborator and a handoff to an agent that will *own* the work are
different documents. The reader of the second cannot ask a clarifying question, cannot
distinguish a stale note from a current one, and will act on whatever the file says. Write
for that reader.

## State the transfer, and state where authority stops

Open with who decides. A document that never says produces one of two failures: an agent
that waits for permission it was already given, or one that takes authority it was not.

```markdown
**<Agent> owns autonomous development on <project>.** It is not a contributor, a reviewer,
or a tool being evaluated — it owns the work.

<Control-plane> remains owner-facing: acceptance records, effect authority, and anything
irreversible still route through the owner. <Agent> does the development.
```

Then draw the line concretely, because "autonomous" is where the ambiguity hides. Separate
the reversible from the irreversible and name both sides: development, refactors, tests,
docs, and commits are inside; deploys, credential changes, DNS, destructive migrations,
live money, and production data are not, unless the owner says so in as many words.

**Do not infer broader authority from a broad phrase.** "Fully in charge of development"
does not mean "may deploy". If the answer matters, state the boundary you applied and invite
one sentence of correction — that is cheaper than the wrong guess in either direction.

## Every number is measured at write time, and re-checked before sending

A handoff is read as fact. One confident wrong figure teaches the reader to distrust the
other two hundred lines.

- Give the command beside any number that matters, so the reader can re-derive it.
- **Re-verify figures you were about to assert from memory, and delete the ones you cannot.**
  Drifted values are normal — a binary grows, a corpus gains files, a restructured module
  invalidates an old claim. A plausible-looking row you could not reproduce is worse than no
  row: it is an instruction to trust a stale fact.
- Pin the artifact and the tree separately. The commit is not the deployed binary, and the
deployed binary is not the served asset.

## Do not compare the reader to itself

When the receiving agent's own source was previously a *reference* for the project, the
comparison section must change shape, not just wording. A product-versus-reference framing
makes the new owner's own code an outside opinion; as owner it is a specification it is
unusually well placed to implement.

Keep the measurements, drop the framing. The section becomes "what to take from this source"
and "what must not regress here", both still factual.

## Give decisions a reason, or they get re-litigated

A rule with no mechanism is a preference, and a new owner with a working build will change
it. Every load-bearing rule carries the failure it prevents:

- **A merge is a material successor and inherits no gate result.** Re-run the gates on the
  merged tree.
- **Do not change a test to make it pass.** If a gate is red, the code or the gate is wrong,
  and only one of those is a fix.
- **Mutation-prove a gate that guards something real** — revert the fix, watch it go red.
  An unproven gate is decoration.
- **State what you were not able to do.** An honest "not verified" outranks a confident claim.

These belong in the document, not only in a chat message that scrolls away.

## Order the open work by measured value, and label its real state

- Highest-value first, with the measurement that justifies the ranking (a timing, a line
  count, a cost per call). A priority list without numbers is a wish list.
- Say what state each item was left in: committed, deployed, written but unmerged, prepared
  but never applied. "Not started" and "started and abandoned mid-edit" need different first
  actions.
- List a live defect only while it is still live. A fixed item left on the list sends the new
  owner to re-fix working code; a removed item with no note makes them wonder whether it was
  ever real.

## Carry the traps as a section, not as folklore

Collect the environment and tooling traps that cost real time, each with the mechanism. The
new owner has none of the scar tissue:

- the flag that must always be passed in this environment, and what breaks without it;
- the stale checkout that looks canonical and is not;
- the ownership or permission requirement that differs from the obvious default;
- the config file that parses without error and applies nothing;
- the command whose exit status is hidden by a pipe.

Prefer the corrected recipe over the incident: write the working command, with one clause
saying why the obvious version is wrong.

## Preserve the boundaries already decided

Record licensing and provenance conclusions so they are not revisited by accident: what is
reference-only, what may be reimplemented, what must never be vendored. A licence mistake is
not reversible by a later commit.

# Reference: Public repository and release documentation boundaries

Use this reference when a README, docs page, changelog, workflow-generated release body, or existing GitHub release is intended for public readers.

## Public content should answer

- What the project does.
- Which Minecraft/version/loader or product lanes are supported.
- Which artifacts are included and how to select the matching one.
- How to install, configure, use, and verify the artifact.
- Which compatibility/toolchain requirements matter to the reader.
- Where the full command/configuration/troubleshooting reference lives.

## Keep out of public release prose

These are internal evidence/control-plane statements, not user documentation:

- `outside this workflow`
- `Verification boundary`
- `earlier R14 evidence`
- `not performed for this source snapshot`
- `No ... activation/deployment/restart/credential use is performed by this workflow`
- Long lists of Hermes, worker, verifier, candidate, or owner-effect state.

Keep such material in internal handoffs, acceptance records, CI evidence, or contributor-only process guidance.

## Safe replacements

| Internal wording | Public replacement |
|---|---|
| “No deployment or activation is performed by this workflow.” | “The release includes the CI-built artifacts and `SHA256SUMS` for download verification.” |
| “Server restart/activation is an operator action outside this workflow.” | “Place the matching artifact in the server’s `mods/` directory, then start or restart the server normally.” |
| “Earlier candidate evidence is not reused.” | “The tag-triggered workflow builds and packages all supported lanes for this release.” |
| “Verification boundary” | “Included with this release” or “Release notes” |

Do not remove genuine user-facing installation steps merely because they mention starting, stopping, or restarting a server. Remove the internal accounting language around those steps.

## Audit procedure

1. Inspect the live public repository head and the current release body.
2. Scope the audit to public README/docs/changelog/workflow/release surfaces.
3. Exclude `AGENTS.md` when it is intentionally contributor/process guidance unless the owner requests that it be public-rewritten.
4. Search literally for internal-boundary phrases and stale candidate/evidence references.
5. Replace them with artifact, checksum, compatibility, installation, or usage information.
6. Run `git diff --check`, commit/push the exact scoped candidate, and read back the remote files.
7. Read back the existing release body separately; updating a workflow does not update an already-published release.
8. Record that source code, runtime behavior, deployment, credentials, and production state were unchanged when applicable.

# Reference: role/feature reconciliation

This reference file was empty in the source tree (`references/role-registry-candidate-reconciliation.md`, 0 bytes). Content to be supplied by the project owner.

# Reference: Static Admin Wiki Pattern

Use this pattern when a protected admin dashboard needs a wiki-like documentation surface before a backend editor or public wiki exists.

## Content model

Keep content typed and static first:

```ts
type WikiDocument = {
  id: string;
  slug: string;
  title: string;
  categoryId: string;
  audience: ('admin' | 'staff' | 'public')[];
  visibility: 'internal-only' | 'public-candidate' | 'public';
  status: 'draft' | 'in-review' | 'published' | 'needs-update';
  evidence: 'source-verified' | 'partially-sourced' | 'pending-source' | 'unsourced';
  sections: WikiSection[];
  referenceIds: string[];
  relatedDocIds: string[];
};
```

Use block types rather than embedding JSX in content: paragraphs, lists, callouts, steps, key/value tables, and code. This keeps the renderer reusable when a future public wiki filters the same corpus.

## Citation de-duplication

Maintain one global reference registry keyed by stable IDs. Documents/sections/blocks cite IDs, not repeated URL objects. Resolve references in first-seen order for each document:

```ts
const ids = collectReferenceIds(doc); // document -> sections -> blocks
const refs = resolveReferences(ids, WIKI_REFERENCES);
```

The reader should show numbered inline citations and one source entry per unique ID. Keep source paths/URLs and a concise note in the registry. Never put credential values in reference metadata.

## Source-grounded authoring

1. Read config/spec, command registration, lifecycle/entrypoint, and changelog before drafting.
2. Record the exact file/repository/commit or release evidence behind each material claim.
3. If a standalone artifact is missing, mark the page `partially-sourced`/`needs-update` and document the evidence boundary instead of inventing internals.
4. If version metadata disagrees across build files, changelog, and runtime constants, call out the drift and make the built artifact/checksum the runtime authority.
5. Treat source presence as insufficient: verify manifest/build/runtime wiring before claiming a feature is active.

## Admin/public boundary

Default all new documents to `audience: ['admin', 'staff']` and `visibility: 'internal-only'`. Future public exposure should be a filter over the same typed corpus (`audience: 'public'`) plus an explicit publication review; do not fork content or infer public eligibility from the existence of a page.

## UI acceptance profile

For a MUI admin wiki, verify:

- route and nav entry inside the existing auth-gated shell;
- search, category filtering, shareable document state, related/previous/next navigation;
- desktop index/article/contents-sources columns;
- mobile collapsed document browser and no horizontal overflow;
- status/evidence/visibility/audience badges;
- citation numbering and de-duplication with a selector probe;
- build/typecheck/lint after content authoring, not only after the scaffold worker.

If browser auth blocks a real render, use an explicitly local-only mock gate for visual QA, then rebuild with mocks disabled. Report any missing viewport capture as an evidence limitation; never turn a worker's screenshot claim or a green build into visual acceptance.

# Reference: Workspace AGENTS.md + VPS dashboard pattern

Use when a user wants every workspace/codebase on a VPS to have agent guidance and a visual map of what Hermes/agents have worked on.

## What to build

- One `AGENTS.md` per canonical workspace root.
- A static dashboard directory containing:
  - `index.html` for humans.
  - `workspaces.json` for future agents/scripts.
  - `README.md` with regeneration command and secret-safety policy.
- A deterministic generator script so the dashboard can be refreshed instead of hand-maintained.

## Inventory scope

Good roots:

- `/root/DEV`
- `/var/www`
- `/opt`
- `/root/staging`
- user/project-specific workspace roots discovered from prior context

Good workspace targets:

- Git roots.
- Top-level project directories with safe manifests.
- Manifest-bearing subprojects when they behave like independently edited workspaces.

Avoid:

- `docs/`, `locales/`, resource/shader/config subfolders.
- build outputs, caches, `.claude/worktrees`, generated dependency directories.
- spraying an `AGENTS.md` into every directory with a marker-like file.

## Secret hygiene

The generator should read only safe metadata:

- git remote/branch/HEAD/dirty count/last commit
- safe manifests (`package.json`, `Cargo.toml`, `pyproject.toml`, `gradle.properties`, `settings.gradle`, `pom.xml`, compose files)
- marker file names

Never read or print:

- `.env`
- private keys / PEMs
- Hermes config secrets
- database URLs
- live service secret configs
- process environments

## Generated AGENTS.md shape

Each generated file should contain:

1. Workspace identity: path, category, remote, branch, marker files.
2. First-read order: `AGENTS.md`, README, CHANGELOG, manifests, docs.
3. Operating rules: `git status` first, preserve unrelated work, no secrets, no invented commands.
4. Derived useful commands, only if supported by manifests.
5. Domain-specific cautions, e.g. live `/var/www`, Minecraft mod SemVer/JIJ, deployment not implied by local build.
6. Completion checklist: status, tests/lint/build, docs/changelog, secret hygiene, runtime health if production.

Preserve rich existing human-written `AGENTS.md`/`CLAUDE.md`; expand only missing or generated/minimal files.

## Dashboard shape

Useful columns/cards:

- workspace count, git repos, with/missing AGENTS, dirty repos, reference-only, live-web
- active agent/process count when relevant
- path, category, status, branch/HEAD, last commit, remote
- filters for text, AGENTS state, dirty state

If the user mentions another active agent, include a read-only active process snapshot using `ps` + `/proc/<pid>/cwd`; do not inspect env vars. Show PID, cwd, age, and command so operators can avoid collisions.

## Verification

- Run the generator twice; second run should be stable/idempotent except timestamps.
- Parse `workspaces.json` and confirm `missing_agents == 0` when that is the goal.
- Open `index.html` in a browser and check console errors.
- Report uncommitted scope clearly; do not mass-commit/push across many repos without explicit instruction.

# Script: changelog_audit.py

```python
#!/usr/bin/env python3
"""
CHANGELOG drift audit.

Cross-references version-bump commits in git history against entries in
CHANGELOG.md and surfaces gaps. Also validates that the file is ordered
monotonically (newest first).

Usage:
    python3 changelog_audit.py [--changelog CHANGELOG.md]
                               [--version-file gradle.properties]

If --version-file is given, only commits that touched that file count as
version bumps (high precision, low recall — best for projects where the
version lives in one canonical file).

If omitted, falls back to scanning every commit subject for an X.Y.Z
pattern (low precision, surfaces noise from MC version mentions, library
upgrades, etc. — eyeball the gaps before backfilling).

Exit codes:
    0  audit clean (no gaps, monotonic ordering)
    1  gaps found OR ordering broken
    2  CHANGELOG.md not found
"""

from __future__ import annotations
import argparse
import re
import subprocess
import sys
from pathlib import Path


# Match stable X.Y.Z and prerelease X.Y.Z-rc.N forms when not surrounded by
# other digits/dots. (?<![\d.]) avoids matching the ".2" in "1.18.2.1";
# (?![\d.]) avoids matching "1.0" in "1.0.0".
VERSION_RE = re.compile(r"(?<![\d.])(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)(?![\d.])")
# Accept both ASCII and typographic release separators. The project uses an em dash.
HEADER_RE = re.compile(r"^## \[([0-9][0-9A-Za-z.-]*)\]\s*(?:-|—|–)\s*(\d{4}-\d{2}-\d{2})", re.MULTILINE)


def vt(s: str) -> tuple[tuple[int, ...], int, tuple[tuple[int, object], ...]]:
    """Semver-like comparison key; stable releases sort after prereleases."""
    core, separator, prerelease = s.partition("-")
    numbers = tuple(int(p) for p in core.split("."))
    if not separator:
        return numbers, 1, ()
    tokens = []
    for token in prerelease.split("."):
        tokens.append((0, int(token)) if token.isdigit() else (1, token))
    return numbers, 0, tuple(tokens)


def changelog_versions(path: Path) -> list[tuple[str, str]]:
    if not path.exists():
        print(f"ERROR: {path} not found", file=sys.stderr)
        sys.exit(2)
    return HEADER_RE.findall(path.read_text())


def git_versions(version_file: str | None) -> dict[str, list[tuple[str, str]]]:
    """Map version → list of (sha7, subject) commits that mention it."""
    args = ["git", "log", "--all", "--format=%H %s"]
    if version_file:
        args += ["--", version_file]
    log = subprocess.check_output(args, text=True)
    out: dict[str, list[tuple[str, str]]] = {}
    for line in log.splitlines():
        if not line.strip():
            continue
        sha, _, subj = line.partition(" ")
        for v in VERSION_RE.findall(subj):
            out.setdefault(v, []).append((sha[:7], subj))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit CHANGELOG.md against git history.")
    ap.add_argument("--changelog", default="CHANGELOG.md", help="path to changelog (default: CHANGELOG.md)")
    ap.add_argument(
        "--version-file",
        default=None,
        help="restrict to commits that touched this file (gradle.properties, package.json, Cargo.toml, etc.)",
    )
    args = ap.parse_args()

    cl_path = Path(args.changelog)
    entries = changelog_versions(cl_path)
    cl_versions = {v for v, _ in entries}
    git_vs = git_versions(args.version_file)

    rc = 0

    # 1. Gaps: in git but not in CHANGELOG
    gaps = sorted(set(git_vs) - cl_versions, key=vt)
    if gaps:
        rc = 1
        print("=== Versions in git commits but NOT in CHANGELOG ===")
        for v in gaps:
            for sha, subj in git_vs[v]:
                print(f"  {v}  {sha}  {subj}")
        print()
        print("Eyeball false positives before backfilling — MC version mentions,")
        print("library upgrades, and dotted-IP patterns can match the X.Y.Z regex.")
        print()

    # 2. Orphans: in CHANGELOG but no commit mentions them
    orphans = sorted(cl_versions - set(git_vs), key=vt)
    if orphans:
        print("=== Versions in CHANGELOG but no commit mentions them ===")
        for v in orphans:
            print(f"  {v}")
        print("These may be legitimate (squashed history, manual entries) — no action required.")
        print()

    # 3. Ordering
    prev = None
    for v, _ in entries:
        if prev and vt(v) > vt(prev):
            rc = 1
            print(f"OUT OF ORDER: {v} comes after {prev}")
            break
        prev = v

    print(f"Total CHANGELOG entries: {len(entries)}")
    print(f"Total versions mentioned in git: {len(git_vs)}")
    if rc == 0:
        print("Audit clean ✓")

    return rc


if __name__ == "__main__":
    sys.exit(main())
```

# Script: workspace_inventory_dashboard.py

```python
#!/usr/bin/env python3
"""Inventory agent-touched workspaces, ensure root AGENTS.md files, render a static dashboard.

This is a reusable starting point for VPS/workstation organization passes. It is
intentionally conservative about secret hygiene: it reads repository metadata,
manifest files, and git state only. It does not read .env, private keys, live
service secret configs, DB URLs, or Hermes config secrets.

Edit ROOTS and DASH_DIR before use in a different environment.
"""
from __future__ import annotations

import html
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOTS = [Path('/root/DEV'), Path('/var/www'), Path('/opt'), Path('/root/staging')]
DASH_DIR = Path('/root/.hermes/workspace-dashboard')
SKIP_DIRS = {
    '.git', 'node_modules', '.gradle', 'build', 'dist', '.next', '.cache', 'venv', '.venv',
    '__pycache__', 'target', 'out', 'logs', 'log', 'tmp', 'cache', '.m2', '.npm', 'coverage',
    '.turbo', '.parcel-cache', '.pytest_cache', '.mypy_cache', '.ruff_cache'
}
MARKERS = [
    'AGENTS.md', 'CLAUDE.md', 'README.md', 'CHANGELOG.md', 'package.json', 'Cargo.toml',
    'pyproject.toml', 'gradle.properties', 'settings.gradle', 'pom.xml', 'go.mod',
    'docker-compose.yml', 'compose.yml', '.env.example'
]
STRONG_MARKERS = {
    'package.json', 'Cargo.toml', 'pyproject.toml', 'gradle.properties', 'settings.gradle',
    'pom.xml', 'go.mod', 'docker-compose.yml', 'compose.yml'
}


def run(cmd: list[str], timeout: int = 5) -> str:
    try:
        return subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL, timeout=timeout).strip()
    except Exception:
        return ''


def git(repo: Path, args: list[str]) -> str:
    return run(['git', '-C', str(repo), *args])


def is_under(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False


def safe_manifest_info(path: Path) -> dict[str, Any]:
    info: dict[str, Any] = {}
    pkg = path / 'package.json'
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(errors='replace'))
            info['package_name'] = data.get('name')
            info['package_scripts'] = sorted((data.get('scripts') or {}).keys())
            info['package_manager'] = data.get('packageManager')
        except Exception as e:
            info['package_error'] = type(e).__name__
    gp = path / 'gradle.properties'
    if gp.exists():
        vals = {}
        for line in gp.read_text(errors='replace').splitlines()[:200]:
            if '=' in line and not line.strip().startswith('#'):
                k, v = line.split('=', 1)
                if k.strip() in {'mod_id', 'mod_name', 'mod_version', 'minecraft_version'}:
                    vals[k.strip()] = v.strip()
        if vals:
            info['gradle'] = vals
    return info


def classify(path: Path, markers: list[str], remote: str, info: dict[str, Any]) -> tuple[str, list[str], bool]:
    p = str(path)
    tags: list[str] = []
    reference_only = False
    name = path.name.lower()
    if '/root/staging/' in p or 'vendor' in name or 'upstream' in name:
        reference_only = True
        tags.append('reference-only')
    if '/.claude/worktrees/' in p:
        tags.append('agent-worktree')
    if 'Vonix-Network' in remote or '/var/www/' in p or '/root/DEV/' in p:
        tags.append('vonix')
    if 'gradle.properties' in markers or 'settings.gradle' in markers or 'pom.xml' in markers:
        category = 'minecraft/java-mod' if ('gradle.properties' in markers or 'settings.gradle' in markers) else 'java'
    elif 'Cargo.toml' in markers:
        category = 'rust-service'
    elif 'pyproject.toml' in markers:
        category = 'python-service'
    elif 'package.json' in markers:
        scripts = set(info.get('package_scripts') or [])
        if any((path / x).exists() for x in ['astro.config.mjs', 'astro.config.ts']):
            category = 'astro-frontend'
        elif any(s in scripts for s in ['dev', 'build', 'start']):
            category = 'node-web-service'
        else:
            category = 'node-project'
    elif 'docker-compose.yml' in markers or 'compose.yml' in markers:
        category = 'compose-stack'
    else:
        category = 'workspace'
    if 'mcp' in name:
        tags.append('mcp')
    if path.is_relative_to(Path('/var/www')) if hasattr(path, 'is_relative_to') else str(path).startswith('/var/www/'):
        tags.append('live-web')
    if reference_only:
        category = 'reference-source'
    return category, sorted(set(tags)), reference_only


def discover() -> list[dict[str, Any]]:
    repos: dict[str, dict[str, Any]] = {}
    marker_dirs: dict[str, Path] = {}
    for root in ROOTS:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            p = Path(dirpath)
            if p.name == '.nvm':
                dirnames[:] = []
                continue
            has_git = '.git' in dirnames or (p / '.git').is_file()
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.endswith('.egg-info')]
            marker_hits = [m for m in MARKERS if (p / m).exists()]
            if has_git:
                rp = str(p.resolve())
                dirty = git(p, ['status', '--porcelain'])
                info = safe_manifest_info(p)
                remote = git(p, ['remote', 'get-url', 'origin'])
                category, tags, reference_only = classify(p, marker_hits, remote, info)
                repos[rp] = {
                    'path': rp, 'name': p.name, 'kind': 'git', 'remote': remote,
                    'branch': git(p, ['branch', '--show-current']),
                    'head': git(p, ['rev-parse', '--short', 'HEAD']),
                    'dirty_lines': len([x for x in dirty.splitlines() if x]),
                    'last': git(p, ['log', '-1', '--format=%ad %h %s', '--date=short']),
                    'markers': marker_hits, 'has_agents': (p / 'AGENTS.md').exists(),
                    'has_claude': (p / 'CLAUDE.md').exists(), 'category': category,
                    'tags': tags, 'reference_only': reference_only, 'info': info,
                }
            elif marker_hits:
                marker_dirs[str(p.resolve())] = p
    repo_paths = [Path(r) for r in repos]
    root_children = {str(c.resolve()) for root in ROOTS if root.exists() for c in root.iterdir() if c.is_dir()}
    for rp, p in marker_dirs.items():
        if any(is_under(p, r) and p.resolve() != r.resolve() for r in repo_paths):
            continue
        marker_hits = [m for m in MARKERS if (p / m).exists()]
        if not (any((p / m).exists() for m in STRONG_MARKERS) or str(p.resolve()) in root_children):
            continue
        info = safe_manifest_info(p)
        category, tags, reference_only = classify(p, marker_hits, '', info)
        repos[rp] = {
            'path': rp, 'name': p.name, 'kind': 'dir', 'remote': '', 'branch': '', 'head': '',
            'dirty_lines': None, 'last': '', 'markers': marker_hits,
            'has_agents': (p / 'AGENTS.md').exists(), 'has_claude': (p / 'CLAUDE.md').exists(),
            'category': category, 'tags': tags, 'reference_only': reference_only, 'info': info,
        }
    return sorted(repos.values(), key=lambda r: r['path'])


def agent_text(ws: dict[str, Any]) -> str:
    commands = ['Inspect manifests and README before running commands.']
    markers = set(ws['markers'])
    scripts = set((ws.get('info') or {}).get('package_scripts') or [])
    if 'package.json' in markers:
        pm = 'pnpm' if (Path(ws['path']) / 'pnpm-lock.yaml').exists() else 'npm'
        commands = [f'{pm} run {s}' for s in ['build', 'test', 'lint', 'typecheck'] if s in scripts] or [f'{pm} install  # then inspect package.json scripts']
    elif 'Cargo.toml' in markers:
        commands = ['cargo test', 'cargo build --release']
    elif 'pyproject.toml' in markers:
        commands = ['uv run pytest  # if tests exist', 'uv run ruff check .  # if configured']
    elif 'gradle.properties' in markers or 'settings.gradle' in markers:
        commands = ['chmod +x ./gradlew || true', './gradlew build -x test  # prefer project-documented scoped profiles when present']
    command_block = '\n'.join(f'- `{c}`' for c in commands)
    return f'''# AGENTS.md — workspace guide for {ws['name']}

## Workspace identity

- Path: `{ws['path']}`
- Category: `{ws['category']}`
- Tags: `{', '.join(ws['tags']) or 'none'}`
- Git remote: `{ws['remote'] or 'none/local-only'}`
- Current branch when generated: `{ws['branch'] or 'n/a'}`

## First-read order for agents

1. `AGENTS.md` — this file.
2. `README.md`, `CHANGELOG.md`, and project docs when present.
3. Build manifests before guessing commands.

## Operating rules

- Start with `git status --short` and preserve unrelated dirty work.
- Never read or print `.env`, private keys, token files, live service config with secrets, DB URLs, or authorization headers.
- Derive commands, config keys, and deployment steps from source or docs.
- Add/update tests when changing behavior, or record manual verification.
- If under `/var/www`, distinguish source from generated live output and verify runtime health after deploy.

## Useful local commands

{command_block}

## Completion checklist

- `git status --short` reviewed.
- Relevant build/test/lint command run or blocker recorded.
- Docs/CHANGELOG updated when behavior changed.
- Secrets stayed out of logs, diffs, tool output, and commit messages.

---
Generated by workspace inventory dashboard. Regenerate with the dashboard script.
'''


def ensure_agents(workspaces: list[dict[str, Any]]) -> list[dict[str, Any]]:
    actions = []
    for ws in workspaces:
        p = Path(ws['path'])
        ag = p / 'AGENTS.md'
        if '/.claude/worktrees/' in ws['path']:
            actions.append({'path': str(ag), 'action': 'skipped-worktree'})
            continue
        existing = ag.read_text(errors='replace') if ag.exists() else None
        generated_by_us = bool(existing and 'Generated by workspace inventory dashboard' in existing or existing and 'Generated by Hermes workspace inventory' in existing)
        if existing and len(existing) > 1200 and not generated_by_us:
            actions.append({'path': str(ag), 'action': 'kept-existing', 'bytes': len(existing)})
            continue
        ag.write_text(agent_text(ws))
        ws['has_agents'] = True
        actions.append({'path': str(ag), 'action': 'created' if not existing else 'updated-generated'})
    return actions


def render(workspaces: list[dict[str, Any]], actions: list[dict[str, Any]]) -> None:
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%SZ')
    payload = {'generated_at': now, 'summary': {
        'count': len(workspaces),
        'git': sum(1 for w in workspaces if w['kind'] == 'git'),
        'with_agents': sum(1 for w in workspaces if w['has_agents']),
        'dirty': sum(1 for w in workspaces if (w.get('dirty_lines') or 0) > 0),
        'reference_only': sum(1 for w in workspaces if w['reference_only']),
    }, 'workspaces': workspaces, 'actions': actions}
    (DASH_DIR / 'workspaces.json').write_text(json.dumps(payload, indent=2))
    rows = []
    for w in workspaces:
        status = ['AGENTS' if w['has_agents'] else 'missing']
        if (w.get('dirty_lines') or 0) > 0:
            status.append(f"dirty:{w['dirty_lines']}")
        if w['reference_only']:
            status.append('reference')
        rows.append(f"<tr data-agents={'yes' if w['has_agents'] else 'no'} data-dirty={'yes' if (w.get('dirty_lines') or 0)>0 else 'no'}><td><b>{html.escape(w['name'])}</b><br><span>{html.escape(w['category'])}</span></td><td><code>{html.escape(w['path'])}</code></td><td>{html.escape(', '.join(status))}</td><td>{html.escape(w.get('branch') or '—')}<br><code>{html.escape(w.get('head') or '')}</code></td><td>{html.escape(w.get('last') or '—')}</td></tr>")
    (DASH_DIR / 'index.html').write_text(f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Workspace Dashboard</title><style>body{{font-family:system-ui;background:#0b0f14;color:#e7eef7;margin:0}}header,.cards,.controls,main{{padding:20px 32px}}.cards{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}}.card{{background:#111923;border:1px solid #213041;border-radius:14px;padding:14px}}.card b{{font-size:26px;display:block}}input,select{{background:#0f1720;color:#e7eef7;border:1px solid #213041;border-radius:10px;padding:10px}}input{{min-width:320px}}table{{width:100%;border-collapse:collapse;background:#0f1720}}th,td{{border-bottom:1px solid #213041;text-align:left;vertical-align:top;padding:10px}}code{{color:#b7f7ef}}span{{color:#8aa0b7}}</style></head><body><header><h1>Hermes VPS Workspace Dashboard</h1><p>Generated {html.escape(now)}</p></header><section class="cards">{''.join(f'<div class="card"><b>{v}</b><span>{html.escape(k)}</span></div>' for k,v in payload['summary'].items())}</section><section class="controls"><input id="q" placeholder="Filter"><select id="agents"><option value="all">AGENTS: all</option><option value="yes">has AGENTS</option><option value="no">missing</option></select><select id="dirty"><option value="all">Dirty: all</option><option value="yes">dirty</option><option value="no">clean</option></select></section><main><table><thead><tr><th>Workspace</th><th>Path</th><th>Status</th><th>Branch</th><th>Last commit</th></tr></thead><tbody>{''.join(rows)}</tbody></table></main><script>const q=document.getElementById('q'),a=document.getElementById('agents'),d=document.getElementById('dirty'),rs=[...document.querySelectorAll('tbody tr')];function f(){{const t=q.value.toLowerCase();for(const r of rs){{r.style.display=((!t||r.innerText.toLowerCase().includes(t))&&(a.value==='all'||r.dataset.agents===a.value)&&(d.value==='all'||r.dataset.dirty===d.value))?'':'none'}}}}[q,a,d].forEach(x=>x.addEventListener('input',f));</script></body></html>''')


def main() -> None:
    workspaces = discover()
    actions = ensure_agents(workspaces)
    workspaces = discover()
    render(workspaces, actions)
    print(json.dumps({'dashboard': str(DASH_DIR / 'index.html'), 'workspaces': len(workspaces), 'actions': actions}, indent=2))


if __name__ == '__main__':
    main()
```
