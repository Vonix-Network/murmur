---
name: vonixguardian-development
description: Develop VonixGuardian; use for CoreProtect-parity audit/rollback, multi-loader builds, runtime triage, releases, and safe reviews.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: vonix
tags:
  - vonix
  - minecraft
  - vonixguardian
  - coreprotect
  - forge
  - neoforge
  - fabric
---

<!-- provenance: hermes-oro:vonix/vonixguardian-development sha256:882f37382024015e; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# VonixGuardian development router

Use for `/root/DEV/VonixGuardian` source, tests, CoreProtect-parity audit/rollback, multi-MC loader glue, releases, runtime triage, and second-opinion review. Use `vonix-mod-build-workflow` for cross-project build/release conventions and `pterodactyl-game-server-ops` for live server deployment.

## Reference-mod boundary (CoreProtect, Ledger, Prism)

VonixGuardian's parity references are **read-only comparisons**, never source
donors. Ledger is **LGPL-3.0**; core is **MIT**. Copying Ledger code into the tree
would force the project to LGPL — a licence change nobody has authorised.

- **Behaviour and ideas are free.** Display-name resolution, hover text,
  click-to-teleport, strikethrough for rolled-back rows, delimiter headers, a
  phantom block preview — these are Minecraft API calls and a UI pattern. Build
  them.
- **Expression is not.** Do not copy their source, their file/class structure,
  their utility-object layout, or their lang file verbatim. Write the
  implementation in Java under `core/`, in our own key namespace, with our own
  translation text.
- **Describing prior art is fine.** A comment crediting an observation to another
  mod is not derivation. Keep it that way: the line between "inspired by" and
  "derived from" is whether text or structure moved.
- When the owner says *"use X as a reference but differ legally,"* the deliverable
  is the **capability list plus our own implementation plan**, never a port. State
  the reference's licence in the same breath as what you intend to take from it.

## Hard contract

- **Read the live log before reasoning about the source.** When the owner reports a failed rollback, the server's `latest.log` already contains the plan-time skip histogram, the per-row failures, and the batch status. One read of the log answered "which of three possible causes is this" that source inspection could only rank. Pull it first: `latest.log` gives the counts, and a failure line that names world/position/target/amount/slot gives the cause.
- Read the repo `AGENTS.md` and pin checkout/branch/HEAD, target cells, version, scope, and dirty-tree policy before editing.
- Core logic stays in `core/`; loader cells remain thin and behaviorally/parity aligned. Any cross-cell change needs explicit accepted API/version deltas and all-cell evidence.
- Read-only runtime triage first; never mutate live players/worlds/config from a diagnosis. A service-active or source-present result is not runtime acceptance.
- Schema/config/action changes require migration/reload/registry/read-back coverage. A new source file that is not registered is dormant.
- Workers produce candidates. Hermes integrates and accepts only fresh candidate-pinned gates; publication/deployment/message/production effects require separate owner authority.
- Do not expose credentials, protected tenant data, or private review payloads through logged G0I.
- **A requested artifact outranks a green suite.** When the owner asks for a build, a jar, or a snapshot, deliver it with an honest caveat manifest rather than spending unbounded cycles converting a known-red suite to green. State the exact test count, the failure count, and which failures are stale assertions versus real gaps. The owner's standing preference is throughput over mid-work test churn — but never present a partly-red build as release-ready, and never ship a jar without stating what was not verified.
- **A published page is a claim ledger; grep every entry before it ships.** A next-update page, changelog, or README describing work as done is a factual claim the owner and their users act on. Generate it from the tree and the actual diff — never from a worker report, a lane summary, or a commit subject, because parallel lanes report intent and routinely stop before the edit lands. Recount category totals from the rendered page's own rows, and keep the page and its catalogue card in agreement with a gate. See `references/published-claim-verification.md`.
- **A release entry decays while you keep working, in both directions.** A "known open" table drafted before the fixes stays there after they land, and optimistic bullets survive after a fix is withdrawn. Re-verify every open-item row against the tree **at the moment of release**, and grep the version header for `Unreleased` — it is the one line no edit touches. Finish the changelog, commit, then tag, then generate notes; tagging first leaves the tag pointing at a tree whose entry contradicts the published notes. See `references/published-claim-verification.md`.
- **Toolchain is not implied by MC version.** Declared `options.release = 21` does not mean JDK 21 builds the cell — 1.21.1 needs JDK 25, and the failure surfaces inside `createMinecraftArtifacts` rather than as a compile error. Build every cell with `build` (not `compileJava`) before calling a release shippable, and filter `slim`/`-all`/`-sources`/`common` out of the artifact set. Matrix and measured commands: `references/build-profiles-and-cross-cell-porting.md`.
- **Build the cell, not just core, before claiming a jar is ready.** Core can be fully green while a loader cell fails to compile — an added enum variant breaks hand-written label switches that exist only in the cells. `:core:test` passing is never evidence the artifact packages.
- **A green build is not evidence an artifact works; boot it before the owner does.** Three artifacts in one session compiled, packaged, passed every gate, and were unusable the moment they ran: a mixin that could not bind its shadow, a network channel that made a server-side mod mandatory on clients, and a manifest that demanded the mod on every client. None of those conditions is visible to `compileJava`, `:core:test`, or bytecode inspection. For any change touching mixins, networking, or manifests, boot the exact packaged jar on a disposable server of the matching lane and read the four pass signals before handing it over — the recipe is one installer command plus a direct `java` invocation (`minecraft-mixin-compatibility-diagnostics` § disposable-boot-verification). If a lane cannot be booted locally, say so in the delivery message rather than letting "it compiles" imply "it runs".
- **Remove superseded artifacts the moment a fix lands.** Keep exactly one candidate per cell in the delivery directory. A folder holding `-rc1`, `-test`, and an unlabelled build guarantees the owner installs the wrong one — near-identical names are indistinguishable at a glance, and the symptom they report ("still broken") is really "still the old jar"). Delete or rename every pre-fix file when the corrected build exists, restate size and SHA-256 in the same message, and tell the owner which in-game indicator proves they have the right jar (e.g. the version string in the mods list), so a stale install is self-diagnosing.
- **A gate you have not mutation-tested is not a gate.** Gradle's up-to-date check will
  skip `:core:test` when it believes nothing changed and leave the **previous** XML in
  `build/test-results/` — so a deliberately broken input still reports the old green.
  Prove every new guard by breaking the thing it protects, running with
  `--rerun-tasks`, watching it fail, restoring, and watching it pass. The same trap
  makes a real regression look fixed: re-reading `test-results/*.xml` after a
  *failed* build shows the last successful run, so check the build's exit status
  before quoting any test count. A guard whose inputs live outside the module (a docs
  tree, a sibling repo) is the most likely to be silently skipped — those are exactly
  the ones to mutation-test.
- **Verify a delegated lane is *writing*, not just running.** A worker handed a long multi-defect brief spends its whole turn read-phase and returns nothing; two waves in one session did exactly that for ~25 minutes each. Dispatch one defect per lane, name the exact file it owns, and end the brief with "edit that file, then stop — do not build". Detect stall from the transcript's write/failure count rather than from `running` status, and be ready to do the work yourself: cancel and implement rather than waiting out a second wave. Lane slots are not lane numbers — recover identity from the brief text in the transcript.
- **A helper class in a `*.mixin` package compiles, packages, and boots, then crashes the live server.** Mixin forbids outside references into a declared mixin package, and enforces it at class-load time on the server thread — not at startup. Keep only registered mixins in that package and gate the invariant with a test that parses each `*.mixins.json` and cross-checks its `package` against the classes present. Rule and mechanism: `minecraft-mixin-compatibility-diagnostics`.
- **Deploy verification is a re-read, not a status code.** An upload route returning `200` is transport evidence only; the file can be absent from the listing afterwards. Re-list the target directory, confirm the exact filename and byte size, and only then report the deploy as landed — otherwise a failed upload reads as a successful one and the next round wastes the owner's time on an unchanged server. Do not retry the upload hoping it lands; if the re-list is empty after two polls, treat the route as unavailable and hand the artifact to the owner instead of continuing to probe.
- **When the owner reports "it is still broken" after a fix, suspect the artifact before the code.** Nearly every such report in practice is the old jar still installed, not a failed fix. Before debugging anything, ask what the in-game version string says, or list the mods directory and hash what is there — and delete stale artifacts at the moment the fix lands so the wrong one cannot be chosen at all.
- **Server-only means the manifests say so.** Every Forge/NeoForge cell needs `displayTest = "IGNORE_ALL_VERSION"` and every Fabric cell `"environment": "server"`, or vanilla clients are refused at connect while every gate stays green. Audit all cells at once and keep a manifest test. See `minecraft-server-mod-client-safety` § a server-only mod that never declares itself server-only.
- **A version bump touches more than `mod_version`.** The API constant, the release workflow's CHANGELOG-section extractor, and tests pinning the previous release section all drift independently, and the artifact's internal metadata is the only proof of what shipped. See `references/version-sync-guard.md`.
- **A new ActionType is a docs change, and the docs page is a hand-maintained copy of the enum.** `actions.md` renders a per-token table with DB id, family, and direction sign; shipping a type without adding its row leaves an operator unable to filter the rows the release just started recording — the log then looks *empty* rather than limited, which is worse than the feature being absent. Adding a type also forces edits in every exhaustive switch (rollback inverse/forward, inspector kind/verb, lookup text, cell label switch) — let the compiler enumerate them, and expect a hand-written `idsAreUniqueContiguousAndExpanded`-style count pin to fail. Gate the doc side with a test that parses the table and compares it to `ActionType.values()`, skipping cleanly when the docs checkout is absent so it does not break a code-only build. A drafted type with no producer is dead code the producer-coverage gate will (correctly) reject — wire the producer or delete the type rather than documenting it.

## Route by need

| Need | Load |
|---|---|
| build profile, Java/loader routing, cross-cell port | `references/build-profiles-and-cross-cell-porting.md` |
| live lag/ghost/audit triage | `references/runtime-readonly-triage.md` |
| secure second-opinion review | `references/secure-external-review.md` |
| CoreProtect parity/source comparison | `references/coreprotect-source-map.md` or `references/vg-cross-mod-parity-audit-pattern.md` |
| schema/config/action/permission change | `references/vg-config-widening-reload-and-boot-plumbing.md`, `references/widening-ctor-drift-audit.md`, or the relevant existing migration reference |
| registration/hook/event coverage | `references/parallel-cell-patching.md` and the relevant loader/parity reference |
| release/version/artifact | `references/release-gate-audit-recipe.md` and `references/vg-release-state-verification.md` |
| publishing the GitHub release (main collision, tag, assets, notes) | `references/github-release-publication.md` |
| fleet deployment | `references/vg-release-fleet-closure-2026-07.md` + `pterodactyl-game-server-ops` |
| parallel wave/review | `references/parallel-cell-patching.md` + `delegating-parallel-builds` |
| performance/async audit | `references/vg-post-wave-perf-async-audit-pattern.md` |
| chat/output legibility, theme contrast, lookup row content, "output is hard to read", "I don't like result/command answers" | `references/chat-output-readability.md` + `scripts/render-command-output.sh` |
| "is this feature fully functional / why is this knob dead" | `references/lookup-pagination-and-dead-config.md` |
| silent non-application, dropped rollback rows, "why would we allow a change not to apply" | `skill_view(name='read-only-code-review', file_path='references/vonixguardian-logging-rollback-audit.md')` |
| "does it work on other mods / other grief types", grief with no log row, modded explosion or machine untracked, coverage architecture | `references/block-write-chokepoint-coverage.md` |
| rollback repeatedly partially fails, `REPAIR_REQUIRED`, `applied=1`, batches left OPEN, "this still fails too much on my rollback" | `references/vg-1.3.0-w5-explosion-rollback-fidelity.md` |
| a rollback skip count is opaque (`MALFORMED_PAYLOAD=N`), or the operator cannot tell why rows were refused | `references/vg-1.3.0-w5-explosion-rollback-fidelity.md` § a skip reason that hides three causes |
| `ENTITY_KILL` rollback fails on every row, target looks like `#mob:...`, respawn returns false with no exception | `references/vg-1.3.0-w5-explosion-rollback-fidelity.md` § a sentinel-prefixed id is not a registry id |
| a mixin change must be proven to apply, or boot fails and it is unclear whether the mixin or the JVM is at fault | `skill_view(name='minecraft-mixin-compatibility-diagnostics', file_path='references/disposable-boot-verification.md')` |
| ship a fix as a `.hf` hotfix or a version bump | `references/version-sync-guard.md` § hotfix vs version bump |
| container/inventory rows all fail in one batch, `CONTAINER_WITHDRAW`/`CONTAINER_DEPOSIT`, items not returned | `references/vg-1.3.0-w5-explosion-rollback-fidelity.md` § container rollback |
| blast attributed to `unknown`, "it cannot see who griefed this", ridden-mount damage | `references/vg-1.3.0-w5-explosion-rollback-fidelity.md` |
| post-wave compile errors, two lanes disagreeing about one record/symbol, red suite after a parallel wave, "is this failure a test bug or a code bug" | `references/parallel-lane-collision-repair.md` |
| shipping a jar/snapshot for the owner to test (not release) | `references/parallel-lane-collision-repair.md` + `templates/test-build-caveat-manifest.md` |
| version bump / release cut / "is it ready to ship" | `references/version-sync-guard.md` + `references/release-gate-audit-recipe.md` |
| docs need updating / reference page out of date / new action type or config key shipped | the doc-token gate rule in Hard contract; `references/published-claim-verification.md` |
| vanilla clients asked to install a server-side mod | `minecraft-server-mod-client-safety` |

Use only references that exist in the active installation; never invent a reference or live state. Load only the branch needed.

## Minimum workflow

```text
PIN REPO/CELLS → TARGETED EVIDENCE → CANDIDATE EDIT
→ CORE/CELL TESTS + PARITY/REGISTRATION GATES → INDEPENDENT REVIEW
→ FRESH CANDIDATE-PINNED GATES → ACCEPT OR REJECT
```

For R3/R4, production, release, security, or delegated acceptance, load `evidence-gated-agent-orchestration` first. The pre-edit full tree is preserved in the timestamped optimization backup; open only the matching active reference for an uncovered edge case.
