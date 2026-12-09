---
name: skill-authoring
description: Use when authoring or revising Hermes skills. Write clear, compact, verifiable instructions.
license: MIT
author: Hermes Agent
version: 2.1.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/skill-authoring sha256:97ba8e3be324fcde; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Hermes skill authoring

## Use this skill when

- creating a new Hermes skill;
- revising a skill body or description;
- splitting a large skill into a short router and lazy references;
- fixing unclear, duplicated, stale, or unverifiable skill instructions.

Do not use this skill to change runtime configuration, provider routing, credentials, deployment, publication, or other external effects. Load the applicable safety and evidence skills first for those tasks.

## Core rule

A skill must be easy for a weaker model to execute correctly:

1. say **when to load** it;
2. state **what it owns**;
3. state **what it must not do**;
4. give a numbered workflow with one action per step;
5. state a checkable completion condition for each step;
6. end with verification, failure/stop rules, and owner actions.

After a nontrivial session, treat an unexplained no-op library review as a miss. If the session produced a reusable procedure, pitfall, tool workaround, or owner preference, patch the currently loaded class skill first; create a new skill only when no existing class covers it. Load relevant skills at the beginning of a session and reuse the already-loaded content across turns; do not reload the same unchanged skill after each request merely to refresh it, because repeated large bodies waste tokens. Reload if pruned, changed, a new topical reference is needed, or a fresh read-before-write gate explicitly applies to a skill edit. Say `Nothing to save.` only when no generalizable learning survived verification.

Use direct words: **MUST**, **MUST NOT**, **IF**, **THEN**, **STOP**. Avoid implied rules, nested exceptions, and long narrative prose.

## Required frontmatter

The file must begin at byte 0 with `---`, contain a YAML mapping, and close frontmatter with `\n---\n`.

Required fields:

- `name`: lowercase hyphenated identifier, at most 64 characters;
- `description`: trigger first; at most 1024 characters; make the first 57 characters self-contained;
- `version`, `author`, `license`;
- `metadata.hermes.tags` and `metadata.hermes.related_skills`.

The body must be non-empty. Keep the description as a router, not a mini-runbook.

## Body layout

Use this order unless a real domain reason requires another order:

```text
# Title

## Use this skill when
## Do not use it when
## Authority and safety
## Inputs and preconditions
## Workflow
## Stop conditions and pitfalls
## Verification checklist
## On-demand references
```

### Keep in SKILL.md

Keep rules needed to decide whether to act, how to route, what is forbidden, what counts as completion, and when to stop. Keep the shortest safe workflow and the names of required references.

### Move to references

Move exact commands, provider/API syntax, long examples, dated incidents, detailed domain maps, large checklists, and troubleshooting branches to `references/*.md`. Preserve the requested scope and practical depth: when adapting a source skill, inventory its workflows, examples, recipes, and supporting files before rewriting, map each to an included reference, justified exclusion, or explicit gap, and do not present a short router as a complete replacement. Check the exact source revision and license before copying or adapting expressive material, retain required attribution, and distinguish copied examples from original ones. Each reference must be reachable from an explicit table in the main body:

| Need | Load |
|---|---|
| branch-specific detail | `skill_view(name='<skill>', file_path='references/<file>.md')` |

Do not move credential, trust, effect-authority, acceptance, or stop rules out of the main body merely to save tokens.

## Writing rules for weaker models

- One sentence should express one rule.
- Put the condition before the action: `IF X, THEN do Y`.
- Define an acronym the first time it appears.
- Use stable names for the same object; do not alternate between synonyms.
- Prefer tables for fixed choices and numbered lists for sequences.
- Separate **observed**, **inferred**, **unknown**, **candidate**, **accepted**, and **owner-authorized**.
- Never say “verify everything”; name the exact gate and expected result.
- Never let a worker, reviewer, screenshot, exit code, or checklist self-authorize acceptance.
- Never tell a model to “use best judgment” where a stop rule can be written.
- End with a report format so the agent knows what to return.

## Executable procedure standard

Any skill that causes an agent to inspect, edit, build, test, call an API, control a service, or create an external effect MUST contain enough executable detail to run the task without guessing. For every action-bearing step, include:

- the canonical Hermes tool call (`read_file`, `write_file`, `patch`, `search_files`, `web_search`, `delegate_task`, `cronjob`, or another applicable tool), or a verified CLI command wrapped as `terminal(command="...", workdir="...", timeout=...)`;
- exact required inputs, paths, working directory, timeout, permissions, and safe handling of secrets;
- the expected success marker, exit status, response shape, or read-back condition;
- the failure interpretation, explicit `STOP` rule, and whether the effect was performed;
- a fresh read-back or independent verification step after a write, build, API call, service action, or other consequential operation.

Use the actual live tool signature and verified command syntax. Do not invent flags, wrapper names, endpoints, paths, environment variables, or success output. If a command or syntax has not been verified in the live environment, label it `UNVERIFIED` and do not present it as the canonical path. Keep shell syntax inside `terminal(...)`; do not make raw shell prose the only procedure.

A compact action step should be executable in this form:

```text
1. Call `read_file(path="<repo-relative path>", offset=1, limit=200)`.
   Done when: the returned content contains the required marker.
2. Call `terminal(command="<verified command>", workdir="<repo-relative directory>", timeout=60)`.
   Done when: exit code is 0 and the named artifact/read-back check passes.
3. If the gate fails, STOP and report the exact blocker; do not substitute an unverified command.
```

Do not force commands into read-only or conceptual skills. Instead, state `No executable action; inspection/reporting only` when that is the honest scope.

## Make the standard enforceable, not aspirational

A prose authoring standard that nothing checks decays: the rules survive in a doc while the
corpus diverges. When establishing or repairing standards for a whole library, ship the
deterministic subset as a gate at the same time, and measure the corpus before claiming
anything about it.

- **Measure first, per file, then quote numbers.** Description length distribution, section
  heading frequency, presence of `scripts/`/`references/`, and line counts are all countable.
  "122 of 336 descriptions exceed 60 chars (36%), max 554" is a finding; "descriptions are too
  long" is an opinion.
- **Gate only the mechanically checkable subset.** Description length and terminal period,
  banned marketing words, canonical section headings, machine-local path leaks, and
  reference existence are decidable. Prose quality, tier placement, and router-smell stay
  with review; a gate that tries to judge them produces false failures nobody trusts.
- **Carry a grandfather allowlist that may only shrink.** Pre-existing debt must not block
  the gate on day one, but new entries are forbidden and paying down debt removes entries.
  Encode that as a rule in the gate itself, or the allowlist silently becomes the standard.
- **Prove the gate by mutation.** Run it against a deliberately bad fixture and confirm it
  fails, then against a good one and confirm it passes. A gate that has never failed has not
  been shown to work.
- **Map every "I could not judge this" verdict to fail, never to pass.** A wrapper around a
  third-party detector inherits its escape hatches: input under a minimum length, input over a
  size cap, an unsupported script, a page that returned 404 — each of those returns zero findings
  and reads as clean. Encode them as a distinct non-zero exit ("the gate is blind") separate from
  "the gate found something". Collapsing both into one failure code hides the difference between
  a red artifact and a broken scanner, and collapsing either into `0` ships the bug the gate
  exists to catch.
- **Calibrate any allowance against the real corpus, and report the false-positive rate.** An
  allowance chosen from intuition is either so tight the corpus goes red on day one and the gate
  gets disabled, or so loose a bad artifact passes. Run the gate over the corpus, count failures,
  and quote the numbers. Where a rule fires on genre rather than on defect (a reference doc of
  bare noun-phrase bullets), add a named per-genre allowance instead of raising one global
  threshold, and prove the same file still fails under the stricter genre.
- **Gate only what the detector actually covers.** A source-only scan cannot see rendered
  properties, and a detector without a rule for a defect does not protect it. State the covered
  set and the manual remainder in the skill body; a green gate is a floor, not the review.
- **Normalise vocabulary mechanically, with a dry run.** Near-duplicate headings
  (`Verification checklist` vs `Verification`, invented `Stop conditions` vs `Pitfalls`) are
  a real retrieval cost because an agent greps one spelling. Write an idempotent script that
  prints a diff, run it `--apply`, and report the before/after frequency table. Headings only:
  never rewrite prose under the pretext of normalising it.

A bundled corpus with zero `scripts/` and zero `references/` directories across hundreds of
skills is the signature of this drift: the model re-improvises the same parsing and CLI glue
on every call because nobody shipped a helper file.

## Safe editing workflow

1. Inspect live files, provenance, references, and dirty state. **Done when** the edit set and protected files are listed.
2. Back up every file to be edited outside the active scan tree and verify the backup hash. **Done when** the manifest and hashes read back.
3. Freeze invariants before editing: trigger, authority, credential rule, untrusted-input rule, candidate/acceptance boundary, verifier independence, rollback, and owner effects. **Done when** each invariant has a target line or is explicitly unchanged.
4. Rewrite the smallest safe set. **Done when** duplicate or stale wording is removed and all moved detail has a reference pointer.
5. Validate frontmatter, names, references, links, and syntax. **Done when** deterministic checks return pass.
6. Load edited skills with `skill_view` and run an ordinary-path plus mandatory-risk loading probe in a fresh session when activation matters. **Done when** selected and excluded skills match the policy.
7. Report changed paths, hashes, byte/character deltas, preserved invariants, gates, blockers, and owner actions. **Done when** no acceptance or activation claim lacks evidence.

## Verification checklist

- [ ] frontmatter parses and starts at byte 0;
- [ ] name matches the directory and is unique in the active catalog;
- [ ] description is trigger-first and ≤1024 characters;
- [ ] body contains trigger, boundaries, workflow, stop rules, and verification;
- [ ] every exact reference exists;
- [ ] no credential values or private payloads were copied;
- [ ] every moved invariant is present in the body or an explicit governing reference;
- [ ] every action-bearing step has exact Hermes-tool/verified-command syntax, expected success evidence, failure/STOP handling, and read-back;
- [ ] edited skills load successfully;
- [ ] fresh prompt-size and enabled-count results were recorded;
- [ ] current-session cache limitations are reported honestly.

## Report format

```text
Status: PASS | BLOCKED | PARTIAL
Scope: <count and paths>
Changed: <paths>
Evidence: <commands, hashes, before/after metrics>
Preserved: <invariants>
Blockers: <exact blockers or none>
Owner action: <only if required>
```

## On-demand references

| Need | Load |
|---|---|
| curation backup, provenance, and prompt-cost rules | `skill_view(name='skill-library-curation')` |
| a deployment's skill index shows fewer skills than exist on disk, or a multi-root / optional-tier fix | `skill_view(name='skill-authoring', file_path='references/skill-corpus-root-resolution.md')` |
| detailed cache-cost optimization | `skill_view(name='skill-cache-cost-optimization')` |
| Hermes CLI/runtime validation | `skill_view(name='hermes-agent')` |
| candidate pins and independent verification | `skill_view(name='evidence-gated-agent-orchestration')` |
| frontmatter validator details | `skill_view(name='hermes-agent-skill-authoring')` |
