---
name: agy-gemini-cli
description: Use when running agy with Gemini.
license: MIT
author: Hermes Agent
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/agy-gemini-cli sha256:b2a33998f053a552; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# AGY Gemini CLI

## When to Use

**Default model:** `gemini-4-hydrogen-high`. Pargon's direction (2026-11-24): Hydrogen is the primary model for AGY dispatch, ahead of 3.8 Flash; it runs on his Gemini Pro plan. Do not silently fall back to a Flash selector — if Hydrogen is absent from `agy models`, STOP and report the route blocker rather than substituting.

**Verify the model actually served, not just the flag.** Passing `--model` is the request; AGY's own CLI log is the receipt. Check `~/.gemini/antigravity-cli/log/cli-<stamp>.log` (also symlinked as `~/.gemini/antigravity-cli/cli.log`) for:

- `Print mode: starting (promptLength=…, model="…")` — the model accepted at launch;
- `Propagating selected model override to backend: label="…"` — the override reaching the backend;
- `Resolving model …` — the resolver's pick.

Two log lines look like falls-back and are not: `Model ID <x> not in local config, defaulting to CCPA` plus `CCPA routed this account to AICode` mean the account-routing layer resolved the model through the code-assist path — **CCPA is a routing mode, not a model**. Separately, `LLM Monitor <name>` lines are a lightweight safety sidecar that runs alongside the session (hundreds of them per run); that is not the work model changing. Grep for `fallback|downgrade|switch|unavailable` to confirm no real substitution happened.

**Do not put binary assets inside the repo for a dispatch.** AGY's patch machinery logs `failed to create patch for untracked file …: bytes are not valid utf8` for untracked PNGs, twice per file. It can still read them as images; put them outside the worktree or commit them first.

For this owner's creative workflow, use AGY for **generating original image assets**. Oro handles requested image/site comparisons and design, language and content assessment; that preference does not waive any separately required independent verification. Do not start an AGY review or review-availability probe merely because AGY has vision capability. A different modality requires the owner to explicitly reopen that scope.

When the owner supplies a visual theme, treat it as the design authority and move directly to a bounded implementation brief; do not ask whether the theme is "just visual" or a full page unless the answer changes the files or effect being dispatched. If the owner asks for the brief, return the reusable Markdown prompt in one fenced code block before dispatching it.

- generating original images/assets through the AGY workflow;
- checking the exact Gemini selector and generation capability needed for the authorized asset task;
- recovering and validating an actual generated artifact without treating a prose claim as a file;
- running a **code/UI build or polish pass** when the owner has explicitly named AGY (or a specific Gemini model through AGY) as the implementation route. That is a different authorization from image work, and both the model selector and the write scope must be pinned by the owner, not inferred.

When the owner assigns implementation to Hydrogen, keep Oro lean and parallel. Let Hydrogen discover the feature code, implement it, and repair failed gates in the owner's order. For a substantial UI/build pass, dispatch Hydrogen in an isolated clean worktree first, then continue Oro-owned data normalization, reconciliation, and evidence work immediately; do not sit idle waiting for the AGY process. The owner requires delegation/worker timeouts of at least **2 hours**; use `--print-timeout 0` for open-ended repair loops rather than a short deadline. Oro writes a self-contained, outcome-based brief, checks the returned diff, runs the applicable gates, updates the build state and changelog, and commits and pushes each verified step when authorized. Do not take over feature search or editing, even for a small repair; hand back the failing assertion or rendered defect with the exact candidate. On a mid-turn role correction, hand off any in-scope feature work still with Oro and state what was handed off.

When the owner explicitly switches a running repair lane to Hydrogen, stop the prior builder before dispatching AGY; do not resume the old implementer and do not let two writers share the candidate. Preserve the stopped worktree, pass the immutable reviewer-authored defect brief verbatim, verify the exact Hydrogen selector with `agy models`, run the bounded sentinel probe, and only then launch the isolated Hydrogen pass. Treat the AGY daemon or a launcher PID as infrastructure, not proof that Hydrogen is the active worker; verify the run-specific model-resolution log and changed candidate paths.

**Reviewer-authored repair briefs are immutable handoffs.** When an independent verifier identifies a defect or a follow-up scope, have that reviewer author the complete builder brief from the exact pinned candidate and verdict; pass the resulting file to Hydrogen verbatim. If the owner wants to minimize review cost, reuse the last verifier's exact verdict and ask that verifier to transform it into the builder brief without re-reviewing the repository; the parent then passes that file verbatim and owns orchestration. Do not paraphrase, soften, expand, or append Oro's repair instructions. After Hydrogen edits, create a successor pin and rerun fresh parent gates and independent review; never reuse predecessor acceptance evidence for repaired bytes. If AGY cannot execute the brief, preserve the exact brief and obtain a reviewer-authored recovery brief rather than writing the recovery instructions yourself.

## Do not use it when

- changing Hermes provider/model configuration, credentials, gateways, plugins, or skills;
- sending protected data to an unapproved route;
- publishing, deploying, messaging, billing, or making a production change;
- treating an AGY response, worker self-report, or exit code as acceptance evidence.

Load `hermes-agent` for Hermes configuration and `hermes-model-routing` for risk, data class, fallback, and verifier rules.

## Authority and safety

- The live `agy --help` and `agy models` outputs outrank this skill and older references.
- Keep these gates separate: catalog visibility, exact-selector text usability, image/asset-path usability, artifact read-back, and quality fit.
- Use non-sensitive candidate inputs only unless an approved data-class route is explicitly proven.
- Do not expose, paste, or persist credentials. Do not add `--dangerously-skip-permissions` unless the owner separately authorizes the isolated effect.
- Gemini/AGY produces candidates. Hermes or a named independent verifier owns acceptance; owner authority remains separate for external effects. Honor task-specific modality restrictions: permission to generate original images does not authorize AGY to compare screenshots, review design, or accept the result.

## Inputs and preconditions

Before running AGY, pin:

1. task and risk/data class;
2. exact model selector;
3. prompt and reference inputs;
4. workspace and output path;
5. forbidden content/effects;
6. required artifact or text success condition.

For an image/asset task, require an actual file path and a visual read-back—not only a prompt, URL, or prose claim.

## Workflow

1. Run the live discovery commands from `references/commands.md`.
   Done when the CLI help is readable and the requested selector appears in `agy models`.
2. Run the bounded exact-selector smoke probe from `references/commands.md`.
   Done when the exact sentinel is returned with exit code 0; otherwise STOP and report the route blocker.
2b. **Probe file edits separately from text.** Run the disposable `--mode accept-edits --sandbox` fixture from `references/commands.md`. Read the changed bytes yourself; a sentinel proves text routing, not write access.
3. Run the pinned candidate task with one `-p`/`--prompt` invocation. Do not combine `-p`/`--prompt` with `--print`. For substantial implementation, use a detached clean worktree at the pinned base, run the job with completion notification in the background, and leave deployment and parent-owned cleanup to Oro; a live process is not progress evidence, so inspect changed paths and the candidate diff while it runs.
   For source-only work in an isolated snapshot, name the first file to open and require native Read/Search/Edit/Write tools only. Leave shell, builds, Git operations and browser gates to Oro. If a required deletion needs a shell, request an exact deletion patch and inspect its path and applicability before integration.
   For generated background art, request one asset per invocation with an absolute output path, fixed dimensions, no readable text/logos/watermarks, and a calm copy-safe region; keep the output in an isolated candidate directory until read-back and visual review. For a whole-site background pack, use a manifest mapping each candidate to one major section, focal point, copy-safe region, overlay, and responsive crop; do not treat one successful hero image as coverage for the rest of the site.
   Done when the requested text or actual artifact exists at the pinned output path.
4. For images/assets, independently read back file type, byte size, dimensions, and visual content. Use `vision_analyze` for visual inspection.
   Done when the file is valid, matches the requested modality, and visual inspection finds no forbidden or unintended content.
   Keep this inspection separate from generation: do not ask AGY to review its own output or compare sites in the owner's generation-only workflow. If the owner explicitly authorizes another modality, recheck the applicable reference and permission boundary; a reference recipe never independently authorizes permission-bypass flags.
5. For UI candidates with root-relative CSS, JS, fonts, or images, render through a local HTTP server before judging the screenshot; never use `file://` as the primary render harness because `/asset.css` and `/asset.js` resolve outside the candidate and create false unstyled evidence. A minimal harness is `python3 -m http.server 8765 --bind 127.0.0.1 --directory <candidate-asset-root>`, followed by headless Chrome against `http://127.0.0.1:8765/<page>`. Use a separate local mock endpoint when interaction needs a POST response; keep both the server and browser local and temporary.
   Then read back the changed consumer paths, render every required viewport, and run the named deterministic checks outside AGY. Done when the actual asset loads, its intended responsive placement is exercised, the screenshot has been visually inspected, and the consumer checks pass for the exact candidate.
6. Report route identity, selector, prompt/input scope, output path, evidence, blockers, and owner action. For an in-flight dispatch, match the live AGY PID to the pinned worktree (`readlink /proc/<pid>/cwd`) and read the run-specific `--log-file` for model resolution before claiming it started — a launcher receipt alone can outlive a rejected launch. Separate started, candidate returned, and accepted.

## Stop conditions and pitfalls

- If the selector is absent from the live catalog, STOP; do not invent an ID.
- If the smoke probe fails, times out, or returns partial output, classify the route as unproven; do not silently substitute another model.
- A successful text probe does not prove image generation.
- A successful AGY response, clean exit, or candidate-file claim does not prove a usable UI. Verify the exact changed paths, model-resolution log, static CSP gates, HTTP-served render at the required viewports, and one local interaction path before calling the candidate complete.
- On a headless command denial, read the scoped diff first. If the task only needs file edits, retry with an explicit native-tool-only brief starting at a named file: `accept-edits` lets native edits through without granting Bash. Seek a narrow, authorized allowance only if the operation genuinely needs it. Never use blanket approval as routine recovery.
- Before dispatching a native-tool-only implementation brief, preflight every identity or executable check the brief requires. Compute hashes, byte counts, HEAD, and status in the parent immediately before dispatch; persist the exact candidate-root evidence and path scope. If the builder cannot execute those checks, have an independent reviewer author a continuation that consumes the parent evidence explicitly rather than making the builder stop or relabel unavailable checks as passes. Re-pin after any edit.
- On timeout, confirm the writer exited, then compare the candidate to its pinned base, including new files. Preserve any actual edits; if the same Hydrogen conversation is resumable, continue it with `--conversation <id>` and `--print-timeout 0` rather than starting a second writer, and require it to inspect the current diff and finish the gates. A timeout or missing final response does not erase writes; a surviving diff does not prove completion.
- **Vision review output is a hypothesis list, not a defect list.** Verify each claimed defect against computed geometry or a cropped screenshot before acting; reviewers confidently report collisions, misalignment and contrast failures that measurement refutes. Record refutations alongside acceptances.
- **A model's preference between two designs is not a verdict, and it can be confidently wrong.** Asked which of two pages is the stronger product page, the model ranked a restrained, documentation-flavoured layout above a competitor's product-forward one, and justified it on typographic scale and CTA presence. Its countable observations in the same answer were accurate and useful (words per section, what occupies the fold, whether product imagery exists); the ranking was taste, and the owner looking at the same two screens reversed it immediately. So: harvest the measurable and structural claims, label the preference explicitly as one opinion, and never relay it as the finding or let it argue against a direct owner visual call. When the owner names a competitor page as the standard, that comparison outranks a model's ranking.
- **Split the review into image and text passes.** A visual comparison and a copy diagnosis are separate prompts with separate timeouts; combining them, or sending more than two images at once, returns partial output with the turn still in progress that reads like a complete answer.
- Review images one or two at a time. Multi-image prompts time out with the turn still in progress and return partial output that reads like a real answer.
- A CLI message saying an image was created or a nested generator was dispatched does not prove an image artifact or a still-running job. Inspect the exact output path and process state; require real image bytes, dimensions, and independent visual read-back before using it. If the artifact is absent after bounded recovery, report the generation as incomplete and preserve the candidate without substituting fabricated output.
- Use the exact effort-suffixed selector from `agy models` without a separate `--effort` flag — a conflicting override rejects the launch before the worker starts. Use the same selector on the probe and the real run.
- Do not make Gemini the default Hermes worker or verifier from one successful run. Use a pinned golden-task matrix for promotion decisions.
- **A working implementation route is not a mandate to take over the layer.** When the
  owner names a model to *implement* a design, separate three questions and answer each
  from the owner's own words: who owns the design, who implements it, and who accepts it.
  A standing instruction that another lane owns the design does not lapse because a faster
  implementer appeared — and starting a large rewrite of a layer someone else is actively
  authoring destroys their work. Before the first pass, get the route's shape settled
  explicitly (implements an agreed design / authors it too / runs an isolated candidate
  for comparison); when the two instructions conflict, the isolated-candidate shape is
  the only one that touches nobody's live work, so prefer it and say why.
- **Decompose before handing a large surface to a model.** Line-count and file-count the
  target first; a surface measured in tens of thousands of lines across dozens of files
  is not one pass. A single "overhaul this" prompt over that size produces a confident
  rewrite that compiles and silently drops behaviour nobody enumerated. Split by stable
  boundary (design tokens and shell first, then one major surface per pass), give each
  pass its own before/after evidence, and refuse to report the whole as done from the
  last pass.
- Keep generated assets in a candidate directory until separate publication/deployment authority exists.

## Verification checklist

- [ ] live `agy --help` checked;
- [ ] live `agy models` checked;
- [ ] exact selector smoke-probed;
- [ ] prompt/input and forbidden effects pinned;
- [ ] text or artifact read back independently;
- [ ] image dimensions/type/size and visual content checked when applicable;
- [ ] deterministic checks run for code/document candidates;
- [ ] acceptance, publication, deployment, and owner authority kept separate.

## On-demand references

| Need | Load |
|---|---|
| verified AGY command grammar and examples | `skill_view(name='agy-gemini-cli', file_path='references/commands.md')` |
| read-only vision review of existing images, and how to adjudicate vision claims | `skill_view(name='agy-gemini-cli', file_path='references/commands.md')` |
| Gemini model-fit evidence and local inventory | `skill_view(name='agy-gemini-cli', file_path='references/model-fit.md')` |
| image-generation capability gate | `skill_view(name='agy-gemini-cli', file_path='references/image-gates.md')` |
| Hermes route/risk/verifier rules | `skill_view(name='hermes-model-routing')` |
