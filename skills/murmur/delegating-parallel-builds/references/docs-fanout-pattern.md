# Docs Fan-Out — Parallel Documentation Completeness Waves

Specialized shape of the `delegating-parallel-builds` pattern for documentation
work. Different enough from code fan-out to warrant its own playbook, but uses
the same dispatch mechanics.

## When to use

- A repo is shipping (or has shipped) a release and is missing 5+ public docs.
- The gaps are **disjoint by file** — INSTALL.md, CONFIG.md, ARCHITECTURE.md,
  FAQ.md, etc. — each ownable by one subagent.
- The user wants industry-grade documentation polish, not a single overview doc.
- Source code already exists and is the source of truth for what gets written.

## Why this is its own pattern (not just "code fan-out")

Code fan-out's central risk is wiring-file races: the registry/enum/facade
that every subagent has to touch. Docs fan-out has a DIFFERENT central risk:

1. **Voice drift** — 12 subagents with no shared context will write in 12 voices,
   each subtly off from the project's house style.
2. **Cross-link inconsistency** — every doc has a `## See also` footer; they all
   need to reference the same other docs by the same paths.
3. **Fabrication drift** — a subagent paraphrasing a config field, a method
   name, or a permission node is the biggest hazard. Code that compiles won't
   ship if it's wrong; docs that read fluent WILL ship if they're wrong.

## The dispatch shape that worked (VonixGuardian 2026-06-28)

**12 parallel subagents, 0 max_iterations, 0 collisions, ~225s wall clock.**

Result: 3,653 LOC of markdown across 12 files, all grounded in actual source.
Three subagents caught real discrepancies with the contract:

- CONFIG subagent: detected `/vg reload` is a placeholder in `GuardianCommands.java`,
  documented honestly with both "Intended" and "Today (1.0.0)" columns instead of
  paraphrasing the README.
- API subagent: task hint claimed `Guardian.get()` and `isReady()` existed —
  they didn't. Documented the actual loader-singleton accessor pattern.
- MIGRATION subagent: `Schema.java` declares `CURRENT_VERSION=2` but task said
  baseline is v1 — flagged the discrepancy in the summary instead of silently
  picking one.

These catches are the WHOLE POINT of having subagents read source. A single
parent writing 12 docs would not have noticed any of them.

## The dispatch template

For each doc, the subagent's `context` MUST include:

```
Project: <project name + one-line description>
Repo: <absolute path>
Truth sources you MUST read (do NOT paraphrase, quote verbatim):
  - <path to actual source code that defines the thing this doc covers>
  - <path to existing contract / schema docs>
NEVER touch (parent-owned, cross-link clobber risk):
  - README.md
  - CHANGELOG.md
  - <any other doc the parent reconciles after the wave>
  - <any other doc owned by a sibling subagent>
Sole deliverable: <one absolute path>
```

For each doc, the `goal` MUST:

1. List required sections explicitly with numbered headings.
2. State the length target as a range (e.g. "150-250 lines").
3. State the voice rule verbatim: "clear, direct, no marketing fluff, no
   ChatGPT-isms" or the project's specific style.
4. State the `## See also` footer rule, listing the EXACT relative paths to
   link to. This is what gives cross-link consistency across the wave.
5. State the markdown format (heading levels, code-block usage, etc).

## Parent-owned files (DO NOT subagent these)

These are the docs analogue of the wiring file from pitfall #7a:

- **README.md Documentation block** — links to every new doc; only the parent
  has the full list. Subagent can't write this because subagent doesn't know
  what its siblings produced.
- **CHANGELOG.md Added section** — same reason; needs the full enumeration.
- **The doc this wave is refreshing, not adding** — e.g. an existing USAGE.md
  whose version header needs bumping. Parent does the surgical patch with
  `read_file` first (pitfall #10) — subagents would clobber.

Pre-write these in the parent thread AFTER the wave finishes, not in a
subagent.

## Toolset

`["file"]` is correct. Subagents need read+write. No terminal needed
(they're not building anything). Per pitfall #1, parent runs
`chmod -R a+rX docs/ <root-files>` after the wave because file-toolset
subagents write at mode 600.

## Skill-pitfall sanity check before dispatch

Before launching a docs wave, grep your goals and contexts for:

- **"Verify by listing the dir"** — good. The subagent must introspect the
  actual filesystem before writing.
- **"Quote verbatim from <path>"** — good. Forces source-grounded writing.
- **"Document X, Y, Z" without a path to read** — bad. The subagent will
  paraphrase from its world model, and that's where fabrication lives.

## Reconciliation step (parent thread, post-wave)

After all subagents land:

1. `chmod -R a+rX` everything they touched (pitfall #1).
2. `read_file` README.md, write the Documentation block linking new docs in
   the project's grouping style (operator / developer / project / etc).
3. `read_file` CHANGELOG.md, patch the current-version `Added` section to
   list every new doc as a bullet.
4. Surgical-patch any version-bumped headers in existing docs (e.g. USAGE
   "v0.1.0" → "v1.0.0" + re-verification date).
5. ONE commit covering the whole wave with a body listing the doc set, a
   rollback hint, and a one-line summary of any source-of-truth discrepancies
   the subagents flagged that need follow-up (e.g. `Schema.java CURRENT_VERSION`
   reconciliation tracked as future work).

## Smell tests

**Before dispatch:** can you list the exact `## See also` line every doc should
end with? If you can't, neither can the subagents — they'll each invent their
own cross-links. Author the link table first.

**During wave (if you have to check):** every subagent should be calling
`read_file` or `search_files` against the actual repo within its first 1-2 tool
calls. If a subagent's tool_trace shows it jumped straight to `write_file`,
it's paraphrasing — its output will need the most scrutiny.

**Post-wave:** open one doc at random and verify a claim against the source.
If the claim is wrong, audit ALL the docs. Source-fabrication errors come in
batches because the same world-model gap produced them.

## When NOT to use docs fan-out

- Single-doc rewrites (overview, RFC, design doc) — main thread, with author
  voice, not parallel.
- Docs that REQUIRE deep cross-reading of each other (a single tutorial that
  weaves five topics together) — sequence them, not parallel.
- Docs that are essentially API references where the API isn't shipped yet —
  ship the API first, then doc.

## Numbers to plan with

- 12 subagents in one wave is **fine** when files are disjoint. The system cap
  on parallel children is 30 for this user (delegation.max_concurrent_children);
  3 is the default cap. 12 well within room.
- Wall clock ~3-4 minutes for the slowest subagent at ~225s.
- Total tokens ~2M input / ~85k output across the wave. Budget accordingly.
- Per-subagent budget: 5-10 tool calls is typical. Doc subagents that hit
  max_iterations were almost always over-scoped (asked to cover too much
  source code).

## Two refinements from the Tectonic Agents session (2026-07-13)

1. **Author the index hub DURING the wave, not only after.** The parent's
   `docs/README.md` TOC hub links to fixed, known output paths
   (`docs/overview.md`, `docs/api-reference.md`, …). You already decided those
   paths when you wrote each subagent's "sole deliverable" line — so the hub can
   be written in the same turn you dispatch, referencing the paths the swarm is
   about to create. This overlaps parent work with subagent work instead of
   serializing it. Same for the top-level README callout (`> 📖 Full
   documentation: see docs/…`). Only the LINK-VERIFICATION step waits for the
   wave to land (grep every relative link resolves to a real file before commit).

2. **"Label stubs honestly / invent nothing" is a MANDATORY per-subagent context
   line, not an afterthought.** For a repo with documented not-yet-wired paths
   (a 503 chat stub, a `NotImplementedError` agent turn, an unimplemented billing
   portal), every doc subagent's context MUST say: "where something is a
   documented stub, label it clearly as 'stub / not yet wired' — do NOT present
   it as shipped." Otherwise the docs read as if the whole product works, which
   is worse than no docs (it sets false expectations for the reviewing operator).
   This is the same discipline the `project-documentation` skill enforces
   (real-vs-stub classification) — carry it into every docs-fanout dispatch.

3. **Ground the swarm in a pre-computed component map.** Before dispatch, the
   parent runs a few main-thread commands to enumerate the REAL surface (module
   list, migration list, mounted routes, page list, test count) and bakes those
   exact facts into each subagent's context. This is the docs analogue of the
   gap matrix — it stops N subagents each re-discovering the module list and
   guarantees they all cite the same authoritative inventory.
