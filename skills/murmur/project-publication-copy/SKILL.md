---
name: project-publication-copy
description: Marketplace listing copy and changelogs for our projects.
license: MIT
author: Hermes Agent
version: 1.0.0
category: productivity
---

<!-- provenance: hermes-oro:productivity/project-publication-copy sha256:a7dcd3cea3ad2871; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Project Publication Copy

Write the description, changelog, or listing copy that ships a project we own to a storefront (CurseForge, Modrinth, npm, an app store, a GitHub Release page). The user is the project owner; the job is to produce copy they can paste, that is accurate enough to defend, and that does not contradict what the repository already says.

## When to Use

- "Generate a CurseForge description."
- "Write the changelog from X to Y."
- "Make a store page / release notes for <our project>."

Do not use for: marketing copy about someone else's project (no repo access, no provenance duty), or for internal docs. Internal docs have no publication boundary to honor.

## Why this is not ordinary copywriting

Four duties separate it from writing ad copy. Every one has bitten by being skipped:

1. **Evidence.** Every claim must trace to the repo. Never invent features, benchmarks, or compatibility the source does not state.
2. **Publication-boundary doctrine.** The repo very likely contains statements that assume it is *not* published ("no CurseForge publication is claimed", "not a production deployment", "do not enable without administrator authorization"). Publishing copy turns those into false statements. Flag it every time; do not quietly proceed.
3. **Provenance and licensing.** A derivative, port, or fork carries attribution and license obligations a listing must reproduce.
4. **Evidence honesty.** Storefront users install from this page. A concealed regression or null result is false advertising.

## Procedure

### 1. Find the repo before writing anything

The user may name a project you have no memory of. Do not guess, and do not ask a question you can answer yourself — list the owner's repos with descriptions and match offline:

```bash
gh repo list <owner> -L 200
gh repo list <owner> -L 200 | grep -i '<keyword>'
```

`.description` is the highest-value field for a small org: nearly every repo carries a one-line purpose. Only after listing should you conclude a project is theirs, someone else's, or absent.

### 2. Pull the real docs — never draft from the description string

```bash
cd "$TMPDIR" && rm -rf proj && mkdir proj && cd proj
gh repo clone <owner>/<repo> -- --depth 1
ls <repo>/docs <repo>/*.md
```

Read, in this order of value: `NOTICE.md` (provenance/attribution), `README.md` (status banner, requirements, install), `docs/limitations.md` (the honest boundary), `docs/compatibility.md` (works with / refuses), `docs/configuration.md` (config file + commands), `CHANGELOG.md`, `LICENSE`, and the build file for declared version/dependency ranges.

### 3. Grep for the statements the listing will contradict

This is the step that gets skipped and it is the one that matters:

```bash
search_files pattern="does not claim|not claimed|no .* publication|not production" path=<repo>
```

Look specifically for: "no <platform> publication is claimed", "not a production deployment", "controlled testing only", "do not use in production without authorization", "no performance claim". Report each hit with the file and the line, and say which ones go false the moment the listing goes up.

### 4. Carry the licensing and provenance block

If the project is a port, derivative, or fork, the repo should carry a `NOTICE.md` naming the upstream project, tag/commit, license, and original copyright holder. That block is a legal obligation of the listing, not optional flourish. Reproduce it in substance, and reproduce the explicit non-affiliation sentence if the repo has one.

### 5. Draft to the house format

Default structure, in this order — it puts the honest boundary above the features, where a cautious reader stops:

1. Title + one-line what-it-is, including platform/loader/version.
2. **A visible status warning in bold** — experimental, back up first, no proven benefit — before any feature list.
3. What it does — feature bullets, each a real capability from the docs.
4. Requirements — versions as a labeled list. CurseForge does not render markdown tables from a paste; bullets survive.
5. Installation — numbered, with the backup step and the artifact filename.
6. Commands / configuration — the actual command root and config path.
7. Known limitations — the measured regression or null result **in bold with its workload caveat**, plus the untested surface.
8. Credits and provenance.
9. Support — where to report, and what to include.
10. License.

Keep it paste-sized. If the first draft is long the user will ask for short, so go short by default and cut in this order: long feature explanations, the full technical boundary, reporting minutiae. Never cut the limitations, the credits, or the conflict warning.

### 6. Deliver the file the user asked for

When the user asks for a file, write it and return it with a `MEDIA:<absolute path>` line. Format follows the request, not the extension: "send it in a .txt but md format" means literal markdown in a `.txt` file — the extension is for their workflow, the content is what the storefront renders.

Write drafts under the scratch dir, with a filename that encodes the artifact (`<project>-curseforge-description.txt`, `<project>-changelog-<v1>-to-<v2>.txt`).

## House style (standing preferences)

- **No performance headline.** Never lead with speed. If the evidence is a regression or a null result, it belongs in Known limitations, in bold, worded as evidence.
- **Bold status warning before the feature list.** The reader who stops at the warning is the reader you wanted to stop.
- **Bullets over tables.** Verify against the target platform's renderer rather than assuming markdown tables work.
- **Name what was cut.** When producing a short version, say in chat which sections were dropped, so the owner knows what they are publishing without.
- **Separate verified from assumed,** and label provenance gaps as gaps.

## Pitfalls

- **Drafting from the repo's one-line description.** It is a summary, not a spec — features, limits, and licenses come from the docs.
- **Treating "no publication is claimed" as boilerplate.** It is a doctrinal statement the listing invalidates; surface it and offer the corrective diff.
- **Dropping the credits block when shortening.** It comes out last, never first — it is the one section with legal weight.
- **Softening a bad measured number.** Quote it plus its workload caveat; a caveated negative number is defensible, a concealment is not.
- **Writing a listing from `CHANGELOG.md` alone.** It is often stale. Verify versions against `git tag -l` and the release list first (reconstruction recipe lives in the `github` skill, under its repo-management reference).
- **A marketplace changelog that cites version numbers that were never tagged.** Confusing and unverifiable; offer the single-version entry instead.

## Verification

- [ ] The repo was found by listing, not guessed, and the docs were read from a clone or the README API.
- [ ] Every feature, requirement, and threshold in the draft traces to a file in the repo.
- [ ] Publication-boundary statements were grepped and each is flagged in chat with file + line.
- [ ] Any provenance/attribution block from `NOTICE.md` is reproduced.
- [ ] Any measured regression or null result appears in bold with its caveat.
- [ ] Requirements render on the target platform (bullets, not tables).
- [ ] The deliverable matches the requested filename/format, sent with a `MEDIA:` path.
