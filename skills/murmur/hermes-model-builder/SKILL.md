---
name: hermes-model-builder
description: Orchestrate and independently verify numeric Python-built GeckoLib creature iterations, preserving approved assets and the best render.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:hermes-model-builder sha256:150d047b99d13281; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Hermes Model Builder

## Ownership and handoff
- Keep the verifier in the parent lane; the builder may run it but may not edit, redefine, or self-certify it. Reason: a self-reported pass is not independent evidence.
- Before delegation, inventory geo, bbmodel, bones, four limb chains, wing struts, UVs, textures, and current renders. Reason: omitted anatomy can disappear during a rewrite.
- Give the cheap builder one numeric brief: exact bone names, cube counts, origins/sizes, degrees, RGB, preserved hashes, and script-checkable acceptance bands. Reason: precise tasks are more reliable than open-ended art direction.
- Limit the builder round to one coherent defect and require build, fresh renders, and a concise measured report. Reason: broad prompts can stall without producing an artifact.
- Use an expensive vision model once for an independent defect list across side, front, three-quarter, and player-scale views; do not ask it to score or replace gates. Reason: visual critique complements measurement without becoming a subjective pass stamp.

## Measured gates
- Turn every important property into a measured hard gate before trusting it. Reason: advisory prose does not protect the model.
- Gate exactly four complete leg chains and four grounded feet (`|foot_min_y| <= 0.5` units), including left/right front and hind names. Reason: a biped can otherwise pass every ratio check.
- Gate geo/bbmodel bone-name equality, cube-count equality per bone, valid animation channels, in-bounds UVs, and zero isolated oriented-box cubes. Reason: the deliverables must describe the same connected rig.
- Gate each wing-root/torso posed overlap volume >= 8000 u^3, wing-root thickness / thickest strut >= 2.0, and first membrane slab/root overlap > 0. Reason: file-valid wings can look detached.
- Gate each membrane reach / outer strut reach >= 0.95, membrane projected coverage / S-wrist-tips polygon area >= 0.60, exactly one connected membrane sheet per wing, and no slab gap > slab width. Reason: exposed struts read as mechanical rods.
- Gate wingspan/body length 1.8-2.2, body pitch 10-15 degrees nose-down on `body`, head width/height 1.40-1.60 when the art brief requires it, and belly clearance >= 34 units. Reason: proportion failures survive a green build.
- Gate front/three-quarter core rendered luma >= 1.6 times the brightest non-exempt cube where a core is specified; gate membrane luma 60-110, strut luma 20-40, and membrane/strut luma >= 1.30 where those are approved bands. Reason: value hierarchy must survive rendering.
- Gate locked texture regions by exact pixel hash and frozen wing records by structured equality, including transforms, cube counts, and UVs. Reason: an approved membrane must survive every round unchanged.
- Gate fresh 512 px side/front/three-quarter renders and a true-scale 32-unit player render from the current geo and texture hashes. Reason: stale images and wrong camera scale conceal defects.

## Round discipline
- Snapshot builder, generated files, texture, hashes, verifier results, and renders before every round. Reason: each experiment must be reversible.
- Record objective measurements and a short visible-defect list per round; retain the best fully passing round. Reason: the latest round is not necessarily the best.
- Reject any round that changes a locked hash; restore only that round's approved asset from its snapshot, rerun the builder and verifier, and inspect fresh renders. Reason: hash drift is a hard regression.
- Treat a green verifier as necessary but insufficient; inspect fresh side, front, three-quarter, and scale renders before promotion. Reason: a passing script can miss an obvious art failure.
- Add a new measured gate whenever a visually important defect appears that current gates permit. Reason: the same failure should not recur silently.

## Failure signatures
- Flag a wing whose root does not visibly enter the torso, even when the file parses. Measure posed overlap volume.
- Flag membranes ending well before outer fingers, exposed rod fans, or straight ruler-like struts. Measure reach, coverage, connectivity, and inspect the silhouette.
- Flag only two legs, missing front feet, or one described leg chain copied without its pair. Count four complete chains.
- Flag constant-width barrel torso, vertical spine, undersized head, and tiny unpupilled eyes. Measure proportions and inspect all views.
- Flag dark body disappearing into the background or a bright core that is only bright in its source texture. Measure rendered luma and use a player-scale view.
- Flag "all green" reports paired with a detached, bipedal, or unreadable render. Stop promotion and extend the parent verifier.

## Expensive reviewer lane (GPT 6.1 SOL) - measured workflow
- Use the expensive model as ART DIRECTOR only: it reviews renders against a reference and writes a numeric fix list; it never builds the model. Reason: its judgement is the scarce resource, its iterations are the expensive part.
- Budget: one review per art cycle, a second only to check the stop rule. Reason: a full review costs ~60-70k tokens; cheap builders cost cents.
- Invoke exactly: `cat PROMPT.txt | codex exec -m "openai/gpt-6.1-sol" --sandbox danger-full-access --skip-git-repo-check -C "<workdir>" -i <img1> -i <img2> -i <img3> - > out.log 2>&1`. Reason: every one of these flags was paid for tonight.
- Pass the prompt on STDIN with a trailing `-`. Reason: a positional `"$(cat file)"` argument is silently dropped and codex exits with `No prompt provided via stdin`.
- Attach every image with `-i` (references first, then current side / front / three-quarter). Reason: without images the review is guesswork.
- Use `--sandbox danger-full-access` when the reviewer must write its output file. Reason: `workspace-write` was not honoured on Windows and the reviewer reported a read-only workspace twice while still charging tokens.
- Read-only sandboxes still return the reviewer's conclusions in stdout, so capture the log even when the file write fails. Reason: the analysis is paid for; do not discard it.
- Write the review prompt to a file first, never as an inline heredoc inside a compound command. Reason: nested heredocs are consumed by the outer shell.

### Review prompt skeleton that works
- Give the yardstick as measured numbers from the reference (proportions, palette RGB per zone, silhouette rules), not adjectives.
- Mark already-approved parts as satisfied and forbid spending review rows on them.
- Require sections: VERDICT (3 sentences) | WHAT ALREADY MATCHES | GAP table (part, target, ours, why it breaks the read) | FIX LIST (numbered, exact numbers, script-checkable acceptance measure, impact 1-5) | STOP RULE (max 6 measurable criteria) | HANDOFF BRIEF (<=250 words, copy-pasteable for the cheap builder).
- State that the implementer is a cheap model that will do exactly what is written and nothing more. Reason: ambiguity becomes the builder's invention.
- Ask for "the single criterion you would check first" at the end. Reason: it surfaces the highest-signal gate to verify yourself.

### Division of labour after the review
- Hand the HANDOFF BRIEF to the cheap builder verbatim, with the preservation hashes and the parent verifier command appended. Reason: the reviewer already optimised the instruction; rewriting it adds drift.
- Verify the builder's result with the parent gates, then inspect renders. Reason: the reviewer's acceptance measures are only real once something measures them.
- Spend the second review only on the STOP RULE, with fresh renders. Reason: that is a pass/fail question, not a new design cycle.

## Do not use the expensive reviewer as the implementer
- Keep the expensive model on review and art direction only. As an implementer it under-delivers against its own written spec, and its self-reported measurements are unreliable. Reason: observed directly - it wrote region cube minimums (head >= 70, legs >= 24 each) and then shipped 55 and 12, reporting success; a second pass hit the counts only when the deficits were quoted back at it verbatim.
- When a reviewer must also build, resume its session (`codex exec resume --last`, no `--sandbox`/`-C`: use `--dangerously-bypass-approvals-and-sandbox` and launch from the target directory) and pass the parent's measured numbers, not adjectives. Reason: resumed turns are short and survive transport drops that kill long runs.
- Judge the result on the renders, not the report. Reason: a build can pass every geometry gate, hit every cube budget and still read as a toy; that is the owner's call, not the verifier's.

## Done
- Promote only a snapshot with all hard gates passing, approved hashes intact, four complete limbs, identical geo/bbmodel bones, and fresh views that show one connected readable creature at true scale.
- Report the kept round, measured values, locked hashes, and independent visual defects resolved; never substitute a builder's success claim for these results.
