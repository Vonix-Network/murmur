---
name: vonix-house-style
description: Use before shipping code, UI, or public copy. Routes craft checks to the installed anti-slop skills and their deterministic gates.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/vonix-house-style sha256:a4cf2cbeb67f0887; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Vonix house style

One place that says what "done" means for craft, so no session needs re-briefing. Each
section names the skill that owns the work and the command that proves it. The gates are
deterministic: they exit non-zero, so they can block a commit the way a failing test does.

The bar is a stranger's view: **not lied to, loses no work, not exposed.** Anti-slop sits
inside that bar. It never widens scope, never adds a dependency to a project to satisfy a
linter, and never blocks a fix the owner asked for.

## Route by artifact

| Artifact | Load | Gate before it ships |
|---|---|---|
| A branch's code diff | `deslop` | rules pass + tests and type check green on the real artifact |
| Comments in a diff | `no-comments` | report only; no unproven keep survives |
| Any UI surface (dashboard, admin, landing, wiki skin) | `impeccable`, then `unslop` when it is slop-shaped | `design_slop_gate.py` on `src/` **and** on the running URL |
| Public prose (announcement, wiki page, changelog, staff guide, embed, release note) | `avoid-ai-writing` | `prose_gate.py --genre <update\|guide\|release\|social>` |
| A Three.js / browser game | `threejs-game-director` and its specialists | full production pass with canvas-pixel and bot-playtest evidence |
| Owner-facing report or plan | this skill + `discord-status-cards` when it renders in Discord | claims traceable to a command or path |

`anti-slop-quality-filter` stays the rules-only reference for design direction, dials and the
Delivery Gate. `humanizer` stays the prose voice pass when the ask is "make this sound like
me" rather than "score this draft".

## The gates

**Design slop (deterministic, no LLM, no API key).** 62 detector rules, split evenly: 31 `slop`
(gradient text, AI palette, nested cards, pulsing dot, dark glow, icon-tile stack, monotone
spacing, cream palette) and 31 `quality` (low contrast, tiny text, skipped headings, cramped
padding, text overflow, tight leading, line length). By severity: 16 advisory, 2 error, 44
warning. The split is load-bearing: `--category slop` will not fire on `skipped-heading`, because
that is a `quality` rule. Confirm a rule's category in the catalog before deciding the gate
missed something:

```bash
<impeccable-skill-dir>/scripts/impeccable detect --list-rules --json | \
  python3 -c 'import json,sys; [print(r["id"],"->",r["category"]) for r in json.load(sys.stdin)]'
```

```bash
G=~/.hermes/profiles/oro/skills/software-development/vonix-house-style/scripts/design_slop_gate.py
python3 $G src/ --category slop                    # source: pattern rules only
python3 $G http://127.0.0.1:5173 --category all    # rendered: adds quality rules too
python3 $G src/ --baseline .slop-baseline.json     # accepted debt does not block; new findings do
python3 $G src/ --write-baseline .slop-baseline.json
```

Exit codes are the gate: `0` pass, `2` new findings over budget, `1` the scan could not run.
A `1` is never a pass — it means the gate is blind, which is worse than red.

**Probe the gate in three directions before trusting either verdict.** One file with a known tell
of the category you selected (must exit 2), one clean file (must exit 0), and one missing target
(must exit 1). A gate verified only against a passing file is indistinguishable from a gate that
returns 0 unconditionally. When the expectation and the exit code disagree, check the rule's
category and the target's format before declaring the gate broken — the wrong verdict here is
expensive in both directions.

**Source-only scans cannot see contrast.** Rules that need a rendered page (low contrast, tiny
text, cramped padding, heading rhythm, text overflow, occlusion) only fire against a URL or a
built `.html`. A UI gate that claims accessibility coverage must point at the dev server or a
served build, not `src/`. There is no minimum-tap-target rule, so touch sizing stays a manual
check.

**Prose (deterministic JS detector, no network).** The raw upstream gate counts every finding and
has no per-rule allowance, so it goes red on reference docs whose bullet lists are structural. Use
the genre wrapper instead; it allows the genre's own shapes and counts the rest.

```bash
P=~/.hermes/profiles/oro/skills/software-development/vonix-house-style/scripts/prose_gate.py
$P draft.md --genre update        # player-facing announcement, wiki update page, embed
$P draft.md --genre guide         # staff guide, how-to, wiki article
$P draft.md --genre release       # changelog, release notes
$P draft.md --genre reference     # skill or reference doc
$P draft.md --genre social        # short Discord copy
$P draft.md --genre update --threshold 0    # strictest: zero tolerated
$P doc.md   --genre reference --ignore em-dash
```

Genre allowances, measured rather than guessed — a clean hand-written update scores 0, a
buzzword-stuffed one scores 6 to 9, and a reference doc that is all bare noun-phrase bullets
scores 7:

- `update`, `social`: 2 findings, nothing ignored
- `guide`, `release`: 3 findings, `bullet-np-list` allowed
- `reference`: 8 findings, `bullet-np-list`, `formatting` and `em-dash` allowed

A draft under 10 words is not scored at all: the detector returns `tooShort` with score 0, and the
wrapper exits `2` rather than reporting a pass on a fragment. Short announcement copy needs its own
manual read.

Verified against 120 real profile docs: the raw gate red-flagged reference docs at 4 to 7
findings each; at `reference` allowance all 120 pass, and the same docs still fail at `update`
allowance. That asymmetry is the point — the genre control is what makes the gate usable.

Exit codes: `1` over allowance, `0` pass, `2` the gate could not run.

The detector is a signal, not a verdict: it fires on second-language writers and on compressed
technical prose. A finding the author defends with a reason stays. Silence enforced by a
threshold is not the goal.

## Where each check slots in

**Code, every commit.** `deslop` runs on the exact proposed commit before it lands, not at the
end of a branch, and not only when someone remembers. Its rule 17 (unrelated edits) is the one
that keeps a reviewable diff reviewable; its Process step 4 (tests plus type check on the real
artifact) is the only proof that a cut changed nothing.

**UI, every candidate.** `impeccable` first — it is the vocabulary, not a linter: `critique`,
`audit`, and the 24 steer/finish commands. `impeccable init` writes `PRODUCT.md` once per
project, `impeccable document` captures the incumbent visual system into `DESIGN.md`. Then the
gate. Then, only for a screen that is genuinely slop-shaped, `unslop`'s nine ordered passes.
`unslop` requires a written direction (product, character, world, moments, signature) and an
explicit stop for approval before it edits; take that stop, it is cheap and the direction is
expensive to redo.

**Design gate in a dashboard.** The gate is a scripted check, so it belongs in the same place as
the screenshot gate: in the candidate's own verification, on the built artifact served over
http, with the screenshots kept as evidence. Wire it into CI only when the repo has a UI test
budget — a detector that runs on every push to a repo with a legacy debt pile needs
`--baseline` first, or it goes red on day one and gets disabled.

**Public prose, before it posts.** Every player-facing thing: wiki update pages, pack pages,
announcements, staff guides, Discord embeds. Run the gate on the draft file, not on the model's
memory of it, and run it where the file lives. The wiki tree is not on every host that edits it —
check the path exists before claiming a gate ran (`test -d <wiki>/updates`), and when the tree is
remote, gate the draft locally first and paste the exit code into the same change that posts it.
Public repo docs are the same surface: a README or CHANGELOG about to become world-visible is
public prose — gate it during the publish pre-flight (README → `reference`, CHANGELOG →
`release`), before the push, not after.

**Games.** `threejs-game-director` for anything broad, specialists for a narrow fix. Its QA
discipline is the transferable part even for non-game builds: declared capture manifest with a
run ID, canvas non-blank check with measured metrics, both viewports, real input, and "premium"
claims backed by a filled scorecard rather than a screenshot of a static scene. Three specialist
skills need provider keys (`TRIPO_API_KEY`, `GEMINI_API_KEY`, `ELEVENLABS_API_KEY`); without them
the director falls back to procedural assets and reports the limitation. Never put those keys in
browser code.

Read the whole capture report, not just its verdict. The non-blank test is a narrow floor
(`variance > 8 or colors > 3`), so `PASS` alone says only that the canvas is not empty. The same
report carries `drawingBuffer`, `renderBudget` (`calls`, `triangles`, `geometries`, `textures`) and
`diagnostics`; a scene with 24 draw calls and 5202 triangles is rendering even when a dark,
low-contrast frame reads as empty to a glance. Confirm the render with those counters, and with a
full-frame capture rather than a crop, before reporting either "blank" or "working".

## Steps that don't pass through a manager

These are Oro's own paths; the same gates apply inside them.

1. **Worker and verifier briefs.** Every delegation packet names the gate command the worker must
   run and paste, not the gate's opinion. A worker report saying "looks clean" is not evidence; a
   gate exit code plus the diff scope is.
2. **Oro's own Discord output.** Reports, status cards, and announcements are public prose. One
   `avoid-ai-writing` pass on anything longer than a status line. Never quote the score.
3. **Skill and doctrine authoring.** New skills follow `skill-authoring`: a self-contained 57-char
   trigger, one action per step, real commands, a completion check. A skill that describes a gate
   without the command to run it will be skipped under load.
4. **Changelogs and release notes.** The changelog rule and the prose gate are the same slot: the
   release is not cut until both pass.
5. **Cron and scheduled output.** Bound the report and gate any user-visible text; a scheduled job
   that posts slop every morning is a house-style failure with a schedule.
6. **Acceptance.** A candidate is accepted on gates and independent verification. A slop gate that
   was not run makes the candidate incomplete, not implicitly clean.
7. **Project records.** Wiki update pages, pack pages, and staff guides are written by lanes that
   never see this skill loaded. Put the gate command in the project's own `AGENTS.md` or release
   checklist so the rule travels with the repo.

## Installed skills this depends on

| Skill | License | Notes |
|---|---|---|
| `impeccable` (design) | Apache-2.0 | engine binary verified against its own `scripts/engine-checksums.txt`; telemetry off |
| `unslop` (design) | CC-BY-4.0 | keep the author credit in any copy or adaptation |
| `deslop`, `no-comments` (software-development) | MIT | ported from pstack; `CREDITS.md` retained in `deslop` |
| `avoid-ai-writing` (writing) | MIT | detector and gate bundled, no npm install, no network |
| `threejs-*` ×10 (games) | MIT | license copy at `games/LICENSE-THREEJS-GAME-SKILLS` |

Pinned sources, so a later reinstall can prove it took the same artifact:

| Install path | Upstream repo | Pin | License |
|---|---|---|---|
| `design/impeccable` | `pbakaus/impeccable` | `2fc5e1459efbbf06d92c7306517c286bf12490cf`, engine `0.1.31` | Apache-2.0 |
| `design/unslop` | `heydamir/unslop` | `620163eedb3529d9cd23a3994ed8d287d06f760d` | CC-BY-4.0 |
| `software-development/deslop`, `no-comments` | `mdsmithaustin/pstack` | `f9dd1cd78ffa8d78ac385fe7bc8b0904fdc90d1c` (`skills/deslop`, `skills/no-comments`) | MIT |
| `writing/avoid-ai-writing` | `conorbronsdon/avoid-ai-writing` | `8678c864383ade43f9866ffebb235b2e1e409fb0`, skill `3.39.1` | MIT |
| `games/threejs-*` | `majidmanzarpour/threejs-game-skills` | `8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2` | MIT |

Two upstream surfaces were deliberately not installed: `avoid-ai-writing-mcp` (an MCP wrapper
around the same deterministic detector already bundled here, so it would add a running server and
npm dependencies for no new capability) and Impeccable's `impeccable-design-hook` plugin (it
rewrites the `write_file`/`patch` result path for every session; the scripted gate is the default
and enabling the hook is an owner decision). `hermes plugins validate <plugin dir>` is the
read-only check that the hook is sound before that decision is put to the owner.

## Pitfalls

- **Never infer rendered UI from source.** A clean `src/` scan says nothing about contrast. Render
  it, then scan the URL. The engine says so itself: a `.tsx` scan is "regex matching only" and
  "findings are an undercount, not a clean bill of health".
- **The detector does not cover everything slop means.** It has no emoji-in-label rule, no
  "Trusted by 10,000+ teams" honesty rule, and no taste rule. Those stay with `unslop`'s nine
  passes and the owner. A green gate is a floor, not the design review.
- **A 404 is not a pass.** The gate exits `1` when a URL returns an error page rather than
  reporting zero findings against the error page. Treat `1` as a broken gate and fix the target.
- **A short fragment is not a pass.** Under 10 words the detector returns `tooShort` with score 0;
  the wrapper exits `2`. Short Discord copy gets a manual read, not a green light.
- **Never adopt a skill by name.** `deslop` and `unslop` are reused by unrelated authors and at
  least one repo swaps their meanings. Installed copies are pinned by path in the table above.
- **A baseline is debt, not a pass.** Re-baselining to silence a new finding hides the finding.
  Baselines shrink or stay; they do not grow with each release.
- **Do not let a gate edit code.** `unslop` and `impeccable` propose; the owner or the owning lane
  accepts; `deslop` cuts only inside the branch's hunks.
- **Do not gate owner-authored text into silence.** A correction, a stated preference, or brand
  copy the owner wrote is not a finding to fix.
- **A license credit is part of the deliverable.** `unslop` needs the author credit; `deslop`
  needs `CREDITS.md` beside it. Removing either breaks the grant.
- **`unslop`'s snapshot and story scripts need the `playwright` package.** Where it is absent they
  exit without writing a capture. Use `impeccable shot <page>` for captures instead (it ships its
  own verified binary and needs no Playwright) and skip the story video. Install `playwright` into
  a project that needs it, never into the profile. The Chromium browser binary is shared, not
  per-project: once `npx playwright install chromium` has run, `~/.cache/ms-playwright` holds it
  (~640M) and later projects reuse it without re-downloading.
- **A skill's own Verification section is a claim to test, not proof.** Ported and third-party
  skills routinely document a check that cannot pass — `--help` on a script that rejects unknown
  words, a link to a file the subset install did not carry. Run each claimed command once after
  any install or edit, and fix whichever side is wrong.

## Scripts

| Script | What it does |
|---|---|
| `scripts/design_slop_gate.py` | Impeccable detector scan with baseline budget; exit 0/2/1 |
| `scripts/prose_gate.py` | `avoid-ai-writing` detector with per-genre allowances; exit 0/1/2 |

Both resolve the skill they wrap from the profile tree and need no env vars.

## Verification

```bash
G=~/.hermes/profiles/oro/skills/software-development/vonix-house-style/scripts/design_slop_gate.py
A=~/.hermes/profiles/oro/skills/writing/avoid-ai-writing
P=~/.hermes/profiles/oro/skills/software-development/vonix-house-style/scripts/prose_gate.py
python3 $G <dir-with-one-known-tell>   # expect exit 2 and a named rule
$P <draft-with-tells> --genre update   # expect exit 1 with the offending findings
$P <your-skill> --genre reference      # expect exit 0 (genre allowance holds)
node $A/bin/avoid-ai-writing.js <draft> | head -5   # raw score JSON still available
hermes skills list | grep -E 'impeccable|unslop|deslop|no-comments|avoid-ai-writing|threejs'
```

A gate that returns `0` on a file with an obvious tell is broken; fix the gate before trusting it.
Run the three-direction probe above on any new install or after any edit to either gate script.
