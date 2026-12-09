# Merging two Hermes skill libraries

Use when folding one profile's skill tree into another (a bot profile into an
orchestrator profile, a host tree into a project profile).

## Why not diff-and-copy

Two libraries that were copied in the same migration batch share mtimes, so
mtime cannot order them. Declared versions cannot order them either: a version
bump may accompany a truncation. Only measured content is trustworthy.

## Classification (in order)

| # | Condition | Action |
|---|---|---|
| 1 | only in source | import, after the exclusion checks below |
| 2 | only in target | keep |
| 3 | byte-identical trees | keep |
| 4 | same reference payload, target SKILL.md shorter | keep target (router refactor) |
| 5 | source reference payload >1.20x target | take source tree |
| 6 | source body much larger, neither has references | take source body |
| 7 | target payload >1.40x source | keep target |
| 8 | otherwise | keep target |

Rule 4 must require `support_bytes > 0`. Without that guard, an 18-line stub
with no references is misread as a router.

**A larger body is not a superset.** Rule 6 picks a BASE text; it does not prove
the chosen text contains everything the replaced side had. Run the rule-level
diff in "Post-promotion rule-loss audit" before calling the merge done.

## Catalog identity

Index by frontmatter `name`, not by directory. A directory-keyed index conflates
distinct skills that share a folder name in different categories and silently
drops compat shims. Expect legitimate `name != dirname`; treat only a
case-only variant as a defect.

## Exclusion checks for source-only skills

1. In the target's `.curator_suppressed` -> exclude (suppressed).
2. Alias of an existing target skill -> exclude (alias), collapse into canonical.
3. Lifestyle/unrelated bundle -> exclude (noise).
4. Domain capability -> import.
5. Target archived it and nothing matches -> exclude (archived).

Importing every source-only skill undoes the target's curation and inflates the
prompt index. Record one reason per excluded skill.

## Monolith splitting

Do not mechanically split. Drive each split from a JSON spec listing which
sections stay in the router and which move to each reference. The splitter MUST
abort if any original section is unplaced, so nothing is dropped or duplicated.
Add real stop conditions and a verification checklist to the new router, plus an
`On-demand references` table.

## Pointer repair

Pre-existing dangling pointers survive a merge and must be repaired, not
inherited. Three shapes:

- bare `references/x.md` resolving in another skill -> rewrite as a qualified
  `skill_view(name='owner', file_path='references/x.md')`
- bare pointer resolving nowhere -> replace with an explicit
  "unavailable in this tree; do not attempt to load" statement
- qualified pointer naming its own skill for an absent file -> same treatment

Never invent a reference file to satisfy a link check. A stub reference (heading
plus one sentence) passes existence checks but teaches nothing; redirect it to
the real content when a named equivalent exists.

## Verifier requirements

- Frontmatter at byte 0, closed, with name/description/version/author/license.
- No CRLF.
- Description single-line, <= 1024 chars.
- Qualified pointers validated against the NAMED skill, not the containing one.
- Duplicate catalog names are defects; duplicate directory names are not.

A verifier that validates every pointer against the containing skill reports
every legitimate cross-skill load as broken. Fix the verifier before trusting it.

## Promotion

1. Verify the staging tree: 0 defects.
2. Rebuild twice and compare tree digests; a non-deterministic pipeline is not
   promotable.
3. Take a restore-capable profile backup first.
4. Move the live tree aside (never delete) and swap in staging.
5. Restore runtime metadata that is NOT skill content: `.archive/`,
   `.curator_state`, `.curator_suppressed`, `.curator_ledger.jsonl`,
   `.bundled_manifest`, `.usage.json`, `.hub/`, `.locks/`.
6. Read back with the verifier against the LIVE path, then run a real load probe
   for one imported skill and one split skill plus its reference.

`cp -a live/.archive dest/` does not copy a dot-directory's contents. Use
`cp -a live/.archive dest/.archive`. Silently losing `.archive` looks like a
successful promotion.

## Post-promotion rule-loss audit (mandatory)

Replacing a skill's body with the other library's version silently drops every
rule bullet that existed only in the replaced copy. Those bullets are usually the
operator-specific authority rules — effect gates, session rotation, credential
prohibitions, exact work-tree paths — that upstream text never had, so the loss is
invisible to a size or diff-line check that only looks for growth.

Audit every skill whose disposition was "take the other side's tree" or "take the
other side's body" — the classes of decision where one side's `SKILL.md` replaces
the other's entirely:

1. Extract bullets (`- ` / `* `, longer than ~40 chars) from the pre-merge tree and
   from the live tree for each such skill.
2. Set-difference them after whitespace normalization.
3. Any bullet present only in the pre-merge copy is lost content — restore it.

Re-append restored bullets under an explicit heading naming the replaced side
(for example `## Preserved <replaced-profile> rules`) rather than splicing them
into the prose. Provenance stays visible, and a later reader can tell which rules
are local additions rather than upstream text.

Restoration can reintroduce a bare dangling pointer if a restored bullet contains
one — re-run the pointer repair and the verifier after restoring, not before.

Fold the restore step into the reproducible build pipeline so a rebuild reproduces
the live tree instead of silently re-losing the rules.

**Done when:** the audit reports zero missing bullets across every take-other-body
skill, and the verifier still passes.

## Doctrine boundary

Skills carrying identity, safety, effect, routing, or acceptance rules are not
ordinary content. Before promoting, diff each doctrine-critical skill against the
pre-merge tree and confirm the only changes are metadata fields or pointer
repair. If rule text moved, stop and treat it as a material doctrine candidate.
