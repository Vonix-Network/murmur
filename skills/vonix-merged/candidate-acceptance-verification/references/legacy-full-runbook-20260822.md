# Preserved full runbook

This file is the pre-optimization body of the skill. It is lazy-loaded; the compact router retains the always-loaded authority, safety, stop, and acceptance rules.

## Reference closure

The preserved body contains one cross-skill pointer written as `references/discord-theme-candidate-gates.md`. Its owner is `orchestrated-grok-coding`; load it as `skill_view(name='orchestrated-grok-coding', file_path='references/discord-theme-candidate-gates.md')`. Do not resolve that pointer relative to this skill directory.

# Candidate Acceptance Verification

Use when a worker has changed a repository and the result must be accepted, rejected, or escalated on reproducible evidence. This class covers local code candidates, multi-module builds, correctness/security-sensitive fixes, and release-quality reviews. It never authorizes deployment, publication, commit, push, restart, migration apply, credential changes, or live mutation.

## Operating law

Workers produce candidates, not acceptance. A worker report, exit code, test summary, or confidence statement is evidence to inspect—not acceptance. Hermes owns candidate state; an independent verifier inspects the exact candidate after parent-owned gates pass.

```text
PIN -> IMPLEMENT -> PARENT GATES -> CANDIDATE FREEZE -> INDEPENDENT VERIFY -> ACCEPT/REJECT/ESCALATE
```

Any candidate change invalidates downstream test, artifact, and verifier evidence. Issue a successor pin; never silently update an existing pin.

## Dirty-tree candidate identity

When the authoring/source path is not a Git worktree, do not fabricate a commit pin or claim Git-safe rollback. Preserve the source origin read-only, copy it into an isolated candidate workspace, and bind candidate identity with the absolute workspace path, complete scoped path manifest, byte sizes, and SHA-256 hashes for every changed/new acceptance-relevant file. Compare the candidate tree against the origin while excluding only explicitly generated/local directories such as build output, dependency trees, caches, and workflow artifacts; report any out-of-scope path delta as a blocker.

For UI redesigns, screenshots are artifacts, not prose. Require actual files, readable byte sizes, and hashes for baseline and candidate captures. Distinguish public-origin captures from local-candidate captures, desktop from mobile, and full-page from section captures. A blank, failed, stale, or uninspectable screenshot is invalid evidence and must not be used to claim a visual regression pass. If the local candidate cannot hydrate a live API because of origin/CORS restrictions, preserve the honest loading/error state, record the unavailable live-data gate, and do not substitute synthetic values unless they are explicitly labeled as examples.

A successful static build proves generated output only. Before any effect handoff, separately verify the exact production source/deploy relationship and require owner authority; an isolated candidate build must never be treated as live publication.

## CSS theme candidate closure

For BetterDiscord/Vencord theme candidates, use `references/discord-theme-candidate-gates.md` from `orchestrated-grok-coding`. Preserve line endings, distinguish active imports from comments/examples, rebuild the submission worktree from the pinned base rather than resetting a mixed tree, and keep static CSS gates separate from live visual acceptance. A browser login page or worker screenshot claim is not render evidence.


### Sol verdict integrity and public-site semantic closure

For locked Sol verification, a clean transport exit, background-process completion, output-byte count, or reviewer prose without a complete structured verdict is **no verdict**. Create or truncate the durable output-last-message file before launch; after completion, read the exact output file and run log from that invocation, verify it contains `VERDICT: ACCEPT|REJECT|BLOCKED`, exact candidate identity, check plan, concrete evidence, P0-P3 findings, scope, effects, and reason, and confirm the reviewed candidate still matches the live path set/digest. Empty, stale, duplicated, truncated, or candidate-mismatched output fails closed. A candidate change after rejection requires a successor identity and fresh Sol verification; never reuse the prior verdict or rerun blindly after timeout/orphan recovery.

### Owner-directed verifier substitution and evidence relocation

The owner may explicitly replace the verifier route for the current workstream. Treat that as a bounded route decision, not as proof that the replacement is generally equivalent to the default independent verifier or suitable for every R3/R4 class. Stop the superseded verifier chain, mark any completed transport result as invalid for acceptance, preserve its logs as historical evidence, and use only the owner's exact replacement model/provider for the successor review.

For the public-site review class, an owner-directed Terra lane uses exact model `openai/gpt-5.6-terra` through Routera/Codex. Before the substantive review, run a bounded non-sensitive route probe and read back the transcript header, durable output, exact model, provider, and exit status. A model string in the prompt, catalog visibility, or a clean transport exit is not route proof. The Terra reviewer remains read-only, candidate-pinned, and candidate-only until its complete structured verdict is independently read back.

If an independent verifier reports missing evidence under an ephemeral or verifier-invisible path (for example, a disposable `/dev/shm` tree), do not merely rerun the same packet. Copy the immutable build, standalone runtime, QA JSON, screenshots, and reports into a unique verifier-visible path such as `/tmp/<candidate>-evidence/`; verify byte counts and SHA-256 values; bind those relocated paths and hashes in a successor pin; and require the verifier to read the relocated packet. Treat the prior pin as stale even when the source tree is unchanged.

Every successor pin used after a verifier evidence blocker must include its canonicalization recipe inside the pin itself: compact UTF-8 JSON, recursively sorted object keys, list order preserved, and only the top-level digest field omitted before SHA-256. Recompute the digest independently before dispatch and have the verifier recompute it from the declared recipe. A digest that is valid only by undocumented local convention is an evidence blocker, not candidate acceptance.

A Terra `BLOCKED` result caused by unavailable evidence is neither acceptance nor a candidate defect. Repair the evidence boundary, issue a successor pin, and rerun parent gates only when the candidate or generated evidence changed; never upgrade the parent-owned green result or a verifier transport success into acceptance. Use `references/public-site-verifier-substitution-and-evidence-relocation.md` for the replayable route-probe, relocation, pin, and read-back sequence.

### Owner checkpoint before continuation

When the owner asks for remaining work, current task, blockers, or ETA before continuation, stop further reviewer polling, mutation, or dispatch. Reconcile the live task list, process state, candidate identity, and latest durable artifacts first, then report concisely in this order: current task; completed gates; remaining work; blockers/authority; ETA. Wait for the owner's response before resuming. Background completion notices and clean transport exits do not override this checkpoint or constitute acceptance.

For a status request spanning recent workstreams, use the read-only reconciliation procedure in `references/recent-work-sol-status-reconciliation.md`. It distinguishes an active exact-Sol run from a completed transport with no verdict, an explicit owner-approved Sol waiver, an advisory result, and a real structured ACCEPT/REJECT. Never launch a duplicate verifier, poll a live verifier after the checkpoint, or infer acceptance from a route probe, exit code, worker review, or missing output file.

### Terra reasoning and exact CLI gate

Terra reviews are always exact `openai/gpt-5.6-terra` with `xhigh` reasoning; a lower tier is not an acceptable cost fallback. In the current Codex CLI, the verified read-only shape is:

```bash
codex exec --ephemeral --skip-git-repo-check --color never \
  --sandbox read-only --model openai/gpt-5.6-terra \
  --config model_provider=routera \
  --config model_reasoning_effort=xhigh \
  -C /absolute/candidate -o /absolute/verdict.txt - < /absolute/brief.md
```

The fixed-marker route probe and substantive run must read back the transcript header, model/provider, `reasoning effort: xhigh`, exit status, and durable output. Do not use `-a` or `--ask-for-approval` with this `codex exec` subcommand in the verified CLI; those forms failed as unexpected arguments. A route parse error is no verdict and must be corrected from live help before retrying.

### Freeze-before-Sol and restricted-verifier recovery

For dirty-tree candidates whose worker report or QA suite regenerates artifacts, freeze the evidence packet before dispatching Sol. The reliable sequence is:

1. Run the final parent gates, including the full dynamic browser/a11y matrix, and stop all candidate writers. Do not rerun an artifact-generating gate after the packet is frozen.
2. Finalize the candidate report exactly once after the last dynamic run. Recompute every embedded artifact hash from disk; never embed the report's own full-file hash. Compute the report's external SHA-256 only after the final write.
3. Build a complete source/artifact manifest with explicit generated-directory exclusions, concrete paths, byte counts, and SHA-256 values. Issue a new successor pin rather than editing an earlier pin; bind the report, manifest, source-tree digest, base identity, and external hashes. Compute the canonical pin digest with only the top-level digest field omitted.
4. Read back and recheck the pin, manifest, report, every scoped source file, and every acceptance artifact. A path/hash/count mismatch, stale embedded artifact table, or writer still running is a stale packet and requires a successor pin plus fresh gates.
5. Launch the real exact Sol route through Routera/Codex with the exact model ID, a bounded candidate-pinned brief, and a durable output-last-message path. Inspect the transcript header as well as the final JSON; configuration claims or a model string in prose are not route proof.
6. If a strict read-only verifier sandbox cannot write its durable output, do not relax candidate scope or write into the candidate. Retry the same exact route in an isolated disposable verifier workspace with workspace-write limited to verifier output, while keeping the candidate repository read-only by instruction. If an output-last-message file is missing, prose-only, partial, stale, or candidate-mismatched, there is no verdict; inspect the process/log before retrying, and start a fresh exact invocation when the prior rollout cannot be resumed.
7. If the verifier cannot execute required dynamic gates because disposable writes or loopback listeners fail (`EROFS`, `EPERM`, or equivalent), return a structured `BLOCKED` packet naming the exact environment error and marking it as a verification-environment blocker, not a candidate defect. Parent-owned green results remain parent evidence and must not be upgraded to independent evidence.

Acceptance remains separate from deployment, publication, messaging, credential changes, and every other owner-authorized effect.

### Custom prompt and durable doctrine candidates

For edits to active `SOUL.md`, `MEMORY.md`, `USER.md`, custom system-prompt overlays, routing doctrine, or acceptance guidance, classify the change as material doctrine/R4 even when no secret value is present. Freeze the exact live files before editing, obtain a complete read-only independent advisory review, and require explicit owner approval of the exact pinned delta. If the reviewer requests an adjustment or finds packet corruption, issue a successor packet with `supersedes`, regenerate every component hash and canonical diff, and obtain fresh review; never patch a frozen packet in place or reuse its verdict. Preserve a credential-neutral approved-route/data-class boundary when removing credential-specific prose: provider safety does not prove every channel or fallback is approved. See `references/prompt-doctrine-candidate-gates.md` for the packet, diff, review, approval, and post-edit read-back sequence.

#### Provenance-scoped doctrine removals

When the owner narrows a doctrine cleanup to “only manually added” or “only what was requested,” treat that as a hard candidate predicate, not a reporting preference:

1. Trace provenance before drafting the delta. Separate bundled, hub-installed, external, pinned, user-owned, and unknown-authority material from curator-managed local additions. A lexical match, local presence, or loaded-skill status is not provenance proof.
2. Express the removal predicate in the packet as `provenance ∧ requested semantic category ∧ exact allowed path`. Do not delete every line matching a term such as `credential`, `token`, `secret`, or `protected`; preserve original domain/authentication procedures, approved-route/data-class boundaries, and general risk, owner, effect, verification, and acceptance rules unless the owner explicitly included them and provenance is proven.
3. Prefer surgical edits that remove only the requested handling clause while retaining route/model facts and surrounding invariants. If a draft deletes a preserved invariant or expands beyond the predicate, discard it and issue a successor pin; do not send the out-of-scope draft for review.
4. Freeze the successor with baseline/candidate/diff hashes, changed-path and excluded-path manifests, explicit preserved invariants, and a `supersedes` link when replacing an earlier draft. Never patch a frozen packet in place.
5. Do not overlap reviews for superseded and successor pins. Stop the obsolete reviewer, confirm no live reviewer remains, then dispatch fresh independent review against the successor only. A partial or completed review of the predecessor cannot be reused.
6. Keep parent deterministic checks, independent advisory review, explicit owner approval, live application, and fresh post-apply read-back as separate states. A green hash/diff check or advisory recommendation does not authorize mutation.

Use `references/provenance-scoped-doctrine-removals.md` for the reusable inventory, candidate-packet, successor, and reviewer-hygiene checklist.

For ground-up public-site candidates, acceptance requires semantic closure across every scoped route, not just the hero: exactly one primary `<main>` landmark per route, one route `<h1>`, shared header/footer, and all substantive content and interactive controls inside the intended main landmark. Treat banners, docs sidebars, affiliate/promotional components, and route-level wrappers as part of the semantic audit; controls outside `main` must be intentionally documented or moved inside. Verify the source and current rendered/built DOM; stale compiled output is not evidence for the current candidate.

For responsive public UI, inspect the exact candidate at desktop, tablet, 390px, and 360px where applicable. Check overflow/clipping of primary content, panel radius/overflow interactions, fixed overlays, and mobile menu behavior. The mobile dialog must be conditionally absent when closed, a sibling outside the header DOM subtree when open, fixed to the viewport, keyboard-trappable with Escape/focus restoration, and background-inert without inerting the dialog itself. Do not infer acceptance from one screenshot or from passing typecheck/lint/build alone.

Public truth gates must fail closed: missing, malformed, unavailable, or non-authoritative config cannot advertise enabled signup; public roadmap/status/product claims must match deployed capability and clearly label designed, simulated, pending-proof, or unavailable states. Do not accept “Available now,” “learning,” “memory,” or control/action claims without source-backed live evidence. Live APIs, local fixtures, and compiled artifacts are separate evidence channels; a local CORS/proxy limitation never justifies fabricated production fallback data.

Use `references/public-site-semantic-and-sol-gates.md` for the reusable route-landmark, mobile-overlay, truthfulness, and durable-Sol-output checklist.

Use `references/public-site-candidate-verification.md` for the replayable public-site route/viewport evidence packet, dock/scrollport assertions, loaded-state interaction matrix, auth-render smoke checks, and inherited typecheck/console residual handling.

Use `references/public-site-freeze-replay.md` for the served-port, route/viewport replay, screenshot hashing, mobile-menu probe, successor-pin, and owner-checkpoint procedure.

Use `references/public-site-verifier-substitution-and-evidence-relocation.md` for owner-directed reviewer substitution, verifier-visible evidence relocation, reproducible canonical pin digests, and structured BLOCKED/ACCEPT handling.

### Ground-up public redesign and Mobile Edition gates

When the owner asks for a ground-up website rebuild, do not accept a homepage polish pass, additive command-deck section, or unchanged route shell as satisfying the request. Pin a route inventory, shared shell/design-system replacement, data-bound feature surfaces, and a desktop/mobile composition plan before delegation. Candidate evidence must show material changes across the shared chrome and multiple public routes, not only `index`.

When the owner asks for a Mobile Edition, treat phone viewports as a first-class product mode rather than a compressed desktop layout. Use primary targets such as 390x844 and 430x932; verify thumb-reachable navigation, safe-area handling, touch targets of at least 44px, no horizontal overflow, intentional first-screen hierarchy, and full clearance for fixed bottom docks. A screenshot that shows the dock covering the last card/action is a failed gate even when the DOM and click tests pass. Measure dock clearance against the actual rendered dock/scrollport, then re-capture at both target widths.

For mobile page heads, review the first viewport as a product surface: compact the eyebrow/title/description/action cluster, avoid repeated marketing-style preambles on utility routes, and make the primary task visible without excessive vertical consumption. Visual review must cover the first screen and the scrolled terminal content, not only route HTTP status.

Treat separately hosted live products as real integrations, not unavailable local placeholders. If a site bridges to an external product, verify the live destination directly, make the external handoff explicit in copy and href (for example, visible domain plus `Open live` action), and label any local example/preview content so it cannot be mistaken for the live product. Keep live API/auth probes distinct from local-preview CORS behavior; a local CORS failure is not permission to fabricate telemetry or alter production CORS.

For owner-authorized preview effects, stage an immutable candidate release under a unique path, use a dedicated wildcard-covered preview hostname when available, preserve a rollback symlink, validate nginx before reload, and verify the public HTTPS route, active release path, headers/noindex policy, representative routes, API origin behavior, and production isolation. Preview deployment is an effect separate from candidate acceptance and does not authorize production cutover.

`git diff --binary` excludes untracked files and is not a complete dirty-tree identity. Bind and recheck:

- repository, working-tree root, branch, `HEAD`, and `HEAD^{tree}`;
- tracked diff hash;
- complete `git status --short --porcelain=v1` path manifest;
- content hashes for every untracked/new file in scope;
- exact hashes for acceptance-relevant primary artifacts.

Compare the live path set to the pin with a symmetric-difference check. A valid pin digest does not prove candidate identity if a path or new file is omitted. Canonical pin hashing removes only top-level `pin_digest`, recursively sorts JSON object keys, preserves list order, and hashes compact UTF-8 JSON. Use `references/dirty-tree-candidate-pinning.md`.

For a reusable gateway/source-runtime review covering candidate/live hashing, lexical-scope tracing, exact-branch regression coverage, and activation boundaries, use `references/gateway-candidate-runtime-review.md`.

For library-wide curation candidates, also load `references/library-wide-guidance-and-reference-closure.md`: scan every active skill for actionable credential handling and resolve exact local/cross-skill references without broad-window false negatives.

## CSS theme candidate closure

For BetterDiscord/Vencord theme candidates, use `references/discord-theme-candidate-gates.md` from `orchestrated-grok-coding`. Preserve line endings, distinguish active imports from comments/examples, rebuild the submission worktree from the pinned base rather than resetting a mixed tree, and keep static CSS gates separate from live visual acceptance. A browser login page or worker screenshot claim is not render evidence.

## Live candidate closure

A manifest, backup, prompt-size report, or prior verifier result is candidate-bound evidence, not current truth. Before acceptance, re-enumerate the live `SKILL.md` path set and compare it to the manifest and backup with symmetric differences; recompute hashes for every edited file; detect unmanifested/new files; and compare parsed names, duplicate names, aliases/shims, and the runtime skill catalog. Count agreement alone is insufficient when paths or routing differ. Any path, hash, reference classification, or catalog change after a report makes that report stale and requires a successor pin plus fresh gates.

For library-wide curation candidates, use `references/library-wide-guidance-and-reference-closure.md` for actionable credential-handling scans and exact local/cross-skill reference closure. A secret-safe helper must not read raw credential-bearing URLs, environment values, credential stores, or token files merely to report metadata; hidden output is not evidence of a no-read boundary.

## Interrupted external-worker continuation

A worker process may exit normally after emitting only an initial progress message. Treat that as incomplete when the durable candidate artifact, review report, or required result file is absent. Inspect the exact worker session/lineage and event history before retrying; look specifically for cancelled permission/tool calls or an interrupted turn. Resume the same lineage with a bounded successor instruction that names the unfinished phase and forbids restart-only summaries. Preserve the original workspace, model, route, risk, and scope. Completion requires filesystem read-back of changed paths and the structured result, followed by parent-owned deterministic gates. Exit code, worker prose, and a claimed `candidate_complete` status are not sufficient evidence.

## Public multi-artifact worker completion

For public static/document updates delegated to a selected worker, candidate completion is conjunctive across every named artifact. Require each artifact—including the visual HTML/SVG flow chart and its Markdown/source companion—to be changed, read back, hash-checked, and validated against the same required-content matrix before verification or publication. A worker's natural-language “writing” message is not evidence: inspect filesystem size/mtime/hash and search for required literal labels. If one artifact remains stale, preserve the partial candidate and stop with `BLOCKED`; do not hand-write the missing artifact or switch model/transport without a new owner decision. A provider/quota failure after partial progress is a blocker, not completion.2. Run focused regressions for every requirement and negative case.
3. Run the full relevant suite with cache bypass or explicit rerun when stale output could mask changes.
4. Run compatibility/build/package matrices in isolated invocations when toolchains can contaminate one another.
5. Inspect primary artifacts, excluding auxiliary `-shadow`, `-slim`, `-all`, and sources jars. Verify archive integrity, metadata, required classes/resources, nested-dependency policy, and hashes.
6. Run whitespace, scope, secret-pattern, and forbidden-effect checks.

A build proves compilation/package behavior only. It does not prove dedicated-server startup, live user paths, backend compatibility, world-state mutation, or deployment state.

### Dirty-tree baseline and inherited failures

A repository-wide suite may contain unrelated owner/sibling changes. Before calling a failure a candidate defect:

1. Bind the exact candidate path set and changed-file ownership.
2. Map each failing test, compiler warning, formatter change, and generated artifact to the candidate's touched paths or declared dependency graph.
3. If the failure is outside candidate scope, record it as an **inherited residual blocker**, not as a candidate fix target and not as a clean-build claim.
4. Do not repair unrelated failures merely to obtain green status; preserve sibling work. Run focused candidate tests plus the relevant full suite and report both dispositions.
5. After any formatter, generated-file, or documentation change, issue a successor candidate identity before relying on prior evidence.

The acceptance disposition is therefore two-dimensional: candidate gates may pass while repository-wide acceptance remains blocked by inherited failures. Never collapse `candidate pass` into `repository green`.

## Ordered reviewer gates and provider blocking

When the owner or a named lane contract specifies an ordered reviewer chain, treat it as a hard gate in the candidate state machine. Otherwise use the proportional default: implement/repair -> parent-owned gates -> freeze an exact candidate pin -> one contract-satisfying independent read-only verifier. Terra XHigh is preferred for eligible ordinary R3/static work when live-proven; Sol is reserved for contracts that require it, high-impact or contested cases, or explicit owner authorization. Do not run a Grok review followed by Sol by default, and do not infer cleanliness from parent gates. A provider error, upstream 5xx, empty log, non-structured output, timeout without a final verdict, or exit without review evidence is `BLOCKED`, not `CLEAN`; do not substitute an unapproved model or waive the gate. If the selected verifier reaches its iteration ceiling after proving only part of scope, continue the same frozen review session only when the route procedure allows it; otherwise preserve `BLOCKED`. Any reviewer-requested repair invalidates the prior pin and evidence; issue a uniquely named successor pin, rerun parent gates, and run one fresh verifier against the successor.

## Candidate pin naming and successor identity

The pin filename, embedded `pin_id`, `supersedes` field, live candidate, and digest must describe the same successor. Never overwrite or relabel a prior pin in place, and never leave a new pin under a stale predecessor filename. After any source, test, documentation, or artifact change, regenerate the complete pin, recompute the canonical digest with top-level `pin_digest` omitted, and verify the live path set and hashes before review dispatch.

## Functional-port completeness gate

For version-port candidates, distinguish a **toolchain scaffold** from a **functional port**. A passing `compileJava`, valid ZIP, correct loader metadata, or minimal entry-point class proves only that the scaffold is loadable in isolation. Before acceptance, independently compare the functional source inventory with the primary artifact:

- enumerate expected implementation classes/resources, loader adapters, mixins, metadata, and declared dependencies;
- prove each acceptance-relevant source is compiled into the primary artifact or is intentionally excluded with a documented disposition;
- reject candidates whose functional source is moved under excluded directories such as `src/ported`, `src/port-pending`, or equivalent while a minimal entry point is compiled;
- inspect mixin declarations against packaged mixin classes and resources;
- reject metadata that claims full functionality when the artifact contains only a bootstrap class;
- inspect nested dependency metadata separately from application functionality: valid Jar-in-Jar structure does not prove the feature code exists.

This gate is especially important when porting from an older Architectury/Loom lane to a newer NeoForge ModDevGradle lane. A fresh target lane may be useful staging, but it remains `candidate_only` until the functional implementation, API adapters, and runtime paths are included and independently verified.


Before accepting a green candidate, inspect:

- **Defaulting before caps:** apply implicit defaults, then enforce safety limits. Pre-default cap checks can be bypassed by defaults.
- **Authorization after presentation filtering:** counts, totals, pagination metadata, previews, and exports must reflect the same rows the caller may see. Do not expose raw aggregates before child-permission filtering. **A permission-filtered total paired with raw-row offsets is still wrong:** denied rows consume page slots and can make permitted rows unreachable. Push visibility into SQL, filter before offset, or use a visibility-aware cursor; test interleaved allowed/denied rows across page boundaries.
- **Partial side effects:** if a later executor/task submission fails after earlier batches ran, preserve earlier outcomes, mark only confirmed successes, leave audit state recoverable, and never falsely close or claim full completion.
- **Multi-system Discord/database effects:** treat Discord mutations and persistence as a transaction-like workflow without assuming atomicity. Record an explicit effect status (`applied`, `failed`, `partial`, or a safe skip), surface one-sided failures to the caller and audit trail, and schedule reconciliation or durable retry when rollback is incomplete. Never swallow a cleanup half-failure (for example, a successful ban followed by a failed unban) and still report a successful composite action.
- **Retry-safe schema extensions:** every acceptance-relevant `ALTER TABLE ... ADD COLUMN` in a migration that may be retried after a partial run must use the database's idempotent form (for PostgreSQL, `ADD COLUMN IF NOT EXISTS`) or an equivalent guarded procedure. Add a contract test that inspects every such statement across the migration set; comments claiming idempotence are not evidence.
- **Retry exhaustion:** an in-memory drop counter is observability, not durability. Audit data needs a durable recoverable quarantine/retry path or an explicit blocked finding. **Audit the pause/shutdown boundary too:** a worker-local batch held outside the input ring must be flushed or quarantined before exit; final-draining only the ring buffer leaves a race-sensitive loss window. Treat a flaky durability test as a real blocker until fixed and repeatedly verified.
- **Redaction boundary:** sanitize command/message payloads before constructing persisted actions, queue insertion, or logging. Preserve only the minimum semantic token needed for filtering. **Trace every public ingress:** builder/helper sanitization does not protect direct `submit(Action)` / `submitAccepted(Action)`, deserialization, replay, or alternate loader entry points; enforce at the final action/persistence boundary. For progress/status features, test every egress independently: tool arguments, previews, reasoning, structured events, SSE, legacy queues, and final messages. Cover generic/camelCase/plural/compound key names, URL userinfo, vendor and platform-specific token shapes, malformed/non-dict payloads, and mid-line assignments. Use deny-safe handling: unknown structured payloads should not bypass redaction merely because their type differs from the usual dictionary shape.
- **Success semantics:** a void mutator returning means only that the call returned. Do not describe it as verified world-state success without read-back/runtime proof.
- **Pin completeness:** new source files and generated artifacts must be candidate-bound.
- **Packaging policy:** archive validity is insufficient. Verify each loader's dependency policy and runtime class ownership; a Fabric jar that passes ZIP/JNI checks can still violate the required Jar-in-Jar policy by shading JDBC implementations into the outer artifact.

Use `references/vonixguardian-gradle-clean-checkout-gates.md` for clean-checkout Gradle prerequisite checks, Forge reobf artifact sequencing, pin filename/digest hygiene, and bounded-review continuation handling.

Use `references/async-candidate-delivery.md` for interrupted delegation recovery, terminal-state reconciliation, and owner-requested downloadable artifact handling.

Use `references/acceptance-boundary-negative-cases.md` for the review matrix. For durable retry/quarantine changes and temporary verifier copies, use `references/durability-and-verifier-workspace.md`. For deterministic journal-failure coverage and the ordered Grok-before-Sol workflow, use `references/vonixguardian-remediation-negative-cases.md`.

## Exact artifact-evidence packets for restricted reviewers

When an independent reviewer cannot execute archive/hash tooling, prepare a parent-generated packet from the **same pinned artifact**, then treat it as evidence data—not as acceptance:

1. Generate the packet only after binding the exact artifact path, byte size, SHA-256, ZIP integrity result, duplicate-entry result, and complete archive listing.
2. Extract every acceptance-relevant packaged text input, including loader metadata (`META-INF/neoforge.mods.toml` for modern NeoForge), mixin configs, declared refmaps, Jar-in-Jar metadata, manifest, and pack metadata. Reconcile declared mixin classes bidirectionally against packaged class paths and Jar-in-Jar declarations against payload paths.
3. Include every extracted file in the packet manifest. If the packet gains files or the candidate changes, issue a successor pin or explicitly invalidate downstream review; never rely on a stale packet README or three-way textual agreement.
4. A reviewer that can only read the packet may independently re-derive counts and set relationships, but cannot independently prove the artifact hash or CRC. Missing required input, missing defect register, or unavailable runtime evidence is `ESCALATE`, not a clean verdict and not an invented rejection.
5. Treat stale packaged metadata (for example, an old pack format against the claimed Minecraft target), absent refmaps, `defaultRequire: 0`, bare manifests, and unassessed dependency currency as explicit residuals. Do not waive them merely because the JAR is valid.

## Disposable runtime and source-set separation

For NeoForge/ModDevGradle runtime gates, separate **development source-set execution** from **production-JAR execution**:

- Record the actual runtime classloader/source roots. `runServer` may load `build/classes/java/main` and `build/resources/main` while skipping a copied JAR in `mods/` because of metadata such as `FMLModType: GAMEMOD`; source-set startup is not packaged-JAR acceptance.
- In a combined-mod test, require each exact candidate to appear in the runtime mod list/classloader. A copied file in `mods/` is not coexistence evidence when the launcher explicitly skips it.
- Require dedicated-server `Done`, exact version/mod discovery, initialization, required command registration, and clean shutdown. Command registration is not command execution; without a player/user path, label execution evidence unavailable.
- A runtime error that is non-fatal during startup or shutdown (for example, config-file existence failure or `NoClassDefFoundError` during async cleanup) remains a defect/residual until repaired and retested; do not call the lane clean because the server reached `Done`.
- A verifier sandbox that cannot create writable disposable state cannot fresh-run stateful runtime gates. Preserve `ESCALATE`; a parent writable probe or worker log does not become independent evidence.

### ForgeGradle packaged-client proof

For ForgeGradle 5.x client runs, `runClient` normally injects a userdev mod coordinate such as `build/classes/java/main` and `build/resources/main`. A JAR copied to `run/mods` does not prove packaged execution while that coordinate is present. Use a disposable verifier project or temporary run configuration that removes all source-set `mods { ... source ... }` entries, leaves the run source roots absent or empty, and places the exact pinned JAR in `run/mods` beside exact mapped Forge/IoB/GeckoLib dependencies and any separate companion fix. Verify the log contains the exact candidate version and path before relying on mixin output.

### Forge SRG/reobf mapping gate

For Forge 1.18.x Mixin candidates, an official-mapped userdev boot and a production/reobfuscated JAR are different verification domains. A dev run can load `build/classes/java/main` and official-mapped dependencies, masking a production selector or shadow mismatch; conversely, an SRG selector can intentionally fail in the official namespace. Require both a deterministic mapping fixture and a fresh packaged-artifact SRG runtime gate when production mapping is acceptance-relevant.

- Treat the exact candidate JAR as the only candidate input: copy it byte-for-byte into a disposable runtime `mods/` directory, record its size/SHA-256, and prove the log selected that path. Do not count a source-set coordinate as packaged-artifact proof.
- Use the actual Forge server launcher/runtime for the pinned version and Java, with the production/SRG Minecraft classpath (for 1.18.2, the `server-1.18.2-...-srg.jar` domain), the original mod dependency, and any required library dependency. Keep the runtime isolated and stop it cleanly after `Done`.
- For every cross-namespace `@Shadow`, `@Inject`, `@Redirect`, and `@ModifyConstant`, verify the official-to-SRG mapping in generated mapping data and the packaged refmap/class bytes. A `@Shadow(remap = false)` on an official-name accessor is a production blocker when the SRG target exposes only the obfuscated selector. The safe pattern is the default remapped shadow, with a fixture asserting the packaged class contains the SRG symbol and the refmap contains no unmapped official selector.
- Require zero `MixinApplyError`, `InvalidInjection`, `InvalidInjectionException`, and linkage errors such as `AbstractMethodError` across the complete production runtime log. `Done` alone is insufficient.
- Preserve the prior rejected candidate and issue a successor pin after any mapping repair; rerun parent gates and exact Sol verification against the new artifact. Worker reports and a successful official-mapped run are not acceptance evidence.

See `references/forge-srg-packaged-candidate-gates.md` for the reusable Forge 1.18.2 mapping/runtime checklist and the failure pattern that distinguishes official userdev success from production SRG acceptance.

When the Forge client launch fails before mod construction with `NoSuchMethodError` from raw IoB/GeckoLib or module-access errors from Netty, do not classify the candidate as broken and do not waive the client gate: replace only the disposable runtime dependencies with ForgeGradle's exact `*_mapped_official_1.18.2` artifacts and use the Java 17/module-open flags from the known-good lane. The product JAR remains unchanged. If renderer targets are lazy-loaded, add a disposable client-only probe mod that loads every target renderer; retain a log showing all declared common and client mixins applied, zero mixin-application failures/fatals, and the exact packaged candidate hash.

After any source, metadata, documentation, or artifact change—including release-doc promotion—issue a successor pin and rebuild before review or publication. A prior Sol pass is stale when the final JAR byte stream changes.

## Validator hardening for candidate report/state machines

For candidate validators and durable local state used in acceptance-sensitive workflows:

- Artifact hash validation must read the candidate file and compare the computed digest; a 64-hex shape check is insufficient.
- Effect-language denial must normalize case and separators (spaces, `_`, `-`, punctuation), cover common inflections, and scan every free-text or identifier surface: job IDs, scopes, next actions, residuals, evidence references, changed paths, artifact keys, command fields, and result fields. Test both prose and canonical forbidden identifiers.
- Secret scanning must catch common labeled and provider-shaped values (including whitespace forms such as `api key`, AWS access keys, GitHub/Slack tokens, bearer values, and private-key markers) while avoiding false positives on internal identifiers such as `claim_token` and annotations such as `token: str`. Test both rejection and permitted-internal cases.
- A file-backed state machine is not fenced merely because it uses atomic replacement. Every public transition must take an exclusive lock, reload the latest state, validate the current token, and persist under the same lock; add a cross-instance stale-finalization test.
- Parent tests may run with a writable temporary directory even when the independent verifier cannot. Keep those results separate: stateful verifier setup failure is an evidence blocker, not a candidate acceptance.

## Packaged-artifact and user-path runtime gates

For loader/plugin/mod candidates, keep three runtime claims separate:

1. **Source-set boot** — the development launcher reaches readiness using `build/classes` and `build/resources`.
2. **Packaged-artifact boot** — the exact primary JAR is discovered and initialized by the target runtime. A copied JAR is not proof when the launcher may prefer exploded source roots or skip a JAR because of loader metadata.
3. **User-path acceptance** — an unchanged, representative client or user exercises the failing path, including login/relogin, command-tree delivery, handshake, or feature invocation as applicable.

`Done (` or equivalent service readiness proves only boot. Relay assignment, process liveness, mod discovery, and clean startup logs do not prove a player/user path. A login-triggered defect requires fresh login evidence against the exact pinned candidate; command registration is not command execution, and a staged server with no client path is `ESCALATE`, not acceptance.

For NeoForge/ModDevGradle candidates, record the effective classloader/source roots and perform an isolated packaged-JAR run after the development run. Bind the exact JAR hash to that run. If the environment lacks an unchanged compatible client, preserve the missing gate and stop before deployment rather than inferring success from staged boot.

## Candidate refresh against an existing successor manifest

When refreshing a candidate after a prior remediation wave, do not treat the prior manifest or verifier report as current truth. Re-enumerate the live candidate first, then run fresh parent gates against that exact state:

1. Capture `HEAD`, `HEAD^{tree}`, branch, tracked diff digest, collapsed `git status --short --porcelain=v1` paths, and expanded `git status --short --porcelain=v1 -uall` paths. Compare the collapsed path set to the prior manifest and hash every manifest-listed file with its byte count; record directory-root expansion separately.
2. Run independent deterministic gates in parallel where safe (language tests, syntax, build/lint, self-tests, checksums, diff checks). Keep live database, credentials, deployment, billing, DNS, publication, and mutation gates explicitly blocked when policy forbids them; a local service or `pg_isready` result does not authorize migration execution.
3. Distinguish a confirmed current source defect from an inherited/prior finding that still requires independent proof. Do not “repair” merely because a predecessor was rejected, and do not close a P0–P2 finding based on source-string tests when its required database/concurrency/runtime evidence was not executed.
4. Write the refresh report to the requested evidence location, then re-check candidate identity after the write. If source, tests, docs, or candidate artifacts changed, issue a successor manifest and invalidate downstream evidence; if only an ignored/out-of-band report changed, retain the manifest and state why.
5. State `fresh independent verification required` unless an independent verifier has examined the exact unchanged candidate identity. Never convert `pass=... blocked=... fail=0`, build success, or a worker report into acceptance.

## Deployment handoff after acceptance

Acceptance never authorizes deployment, but an owner-authorized handoff must remain bound to the exact accepted pin. Immediately before mutation, recompute the primary artifact hash and reject stale or mutable packets; use a non-self-referential canonical report digest plus an external report-file hash when report integrity is part of the gate. Create and hash a rollback copy of the live target, install atomically through a same-filesystem temporary path, and read back the final target hash. After the named service restart, verify a new service PID/start time and child-process start times, executable/target path, syntax or smoke gate, and rollback hash. A service that is merely `active` on the old PID is not activated-candidate proof. If the orchestrator runs inside the gateway being restarted, a self-restart guard is expected; complete the effect through a separate operator-shell path and inspect fresh state. Report provider/API errors during restart separately from artifact deployment success.

## Protected production-path preflight

Before constructing or accepting a production repair candidate, inspect repository-local guidance and classify every planned source path. Treat environment files, credential-bearing configuration, OAuth/session material, bot tokens, database configuration, and service secret files as protected artifacts: inspect only key presence, permissions, structure, or hashes unless an approved secret-safe path explicitly permits more. Never read protected files into the transcript.

If a protected file is accidentally exposed during inspection, immediately stop candidate construction, verification, restart, and deployment. Report only the credential classes affected, require owner-led rotation/revocation, and discard downstream evidence as contaminated. Do not continue because the intended repair is otherwise ready.

### Knowledge-backed Minecraft/support agents

Treat a wiki or research backend as a product capability, not as a table-count or configuration claim. For a public gameplay-support agent, acceptance requires a fresh matrix covering: (a) model-advertised tools, public allowlist, backend registry, enabled flags, and live process registration; (b) every current server/pack, including zero-row and newly added packs; (c) exact pack-bound mod inventory; (d) item, recipe, worldgen, progression, troubleshooting, and compatibility coverage; and (e) representative user questions such as “what is this?”, “how do I obtain/craft it?”, “where is it found?”, and “what should I do next?”.

Separate **inventory extraction** from **deep research**. Jar-derived pages that only identify a mod, version, counts, or sample registries are inventory evidence, not gameplay guidance. A deep mod page must be source-bound and freshness-stamped and cover the mod’s purpose, prerequisites, early/mid/late progression, important items/blocks/entities, practical how-to workflows, pack integrations, common failure modes, and server-specific differences where evidenced. Libraries and external popular-mod references may be shorter, but must be labeled accordingly and never presented as installed-server facts.

Require a pack/mod coverage ledger with explicit `covered`, `needs-research`, `missing-source`, and `stale` states. Bind server-specific claims to an exact server or pack artifact; bind external claims to authoritative source URLs and versions. Empty or stale rows fail the relevant gate rather than being silently replaced by general web knowledge. A local markdown corpus, SQL row count, approved-article count, or successful ingestion job does not prove Nyx can retrieve it: independently verify handler registration, live activation after the appropriate service boundary, authenticated tool calls, structured response shape, source attribution, and a fresh Discord/user-path probe.

See `references/knowledge-backed-agent-coverage.md` for the reusable coverage ledger and verification matrix.

### Read-only knowledge-backend parity repairs

For a candidate repair where a public research plugin advertises tools backed by an application registry and database corpus:

1. Read repository-local agent instructions first; preserve unrelated dirty/untracked work and never expose credential-bearing files or values.
2. Pin the comparison inputs: plugin-declared tool names/schemas, trust-gate allowlist, backend registry entries, per-tool flags, tenant identifier, and existing database table/column/index schema. Compare sets explicitly; do not infer parity from health counts.
3. Prefer the canonical live corpus over a dead or inactive secondary service. For wiki/search retrieval, bind every query to the approved/public status and tenant, use database-native FTS where indexed, validate slug input, and bound summaries/body/output limits.
4. Add missing handlers as read-only modules using existing schemas. Resolve user-facing server/pack references through safe public projections; never expose credentials, panel IDs, filesystem paths, raw metadata, or unbounded JSON. Missing rows must return a documented structured empty result rather than invented content.
5. Keep registry flags and response envelopes aligned with the model-facing schemas. Preserve unrelated write/ticket tools and their rate classes unchanged.
6. Add deterministic parity/serialization tests that do not require service restart or external mutation. Run syntax checks, focused tests, the full relevant suite, and a whitespace/scope check. Record real Postgres row counts and representative read-only query probes separately from code-test evidence.
7. If direct handler execution is blocked by the execution host (for example, a nested process inside the gateway), do not convert SQL/source probes or worker prose into live handler proof. Report the boundary explicitly as unavailable runtime evidence while retaining candidate-only status.

See `references/read-only-mcp-knowledge-parity.md` for the reusable matrix, SQL-boundary checks, and candidate report shape.

 It recomputes identity, inspects the actual diff and new files, reruns or independently validates gates, and tests negative behavior, partial success, authorization/count consistency, retry/recovery, redaction, and runtime-path selection. It distinguishes candidate defects, inherited residuals, and unavailable external evidence, then returns `accept`, `reject`, or `escalate` with exact evidence.

## Public-agent research and provider contract

For public research-bot repairs, keep the browser boundary explicit: ordinary research should use search plus extraction; if bounded browser research is intentionally exposed, allow only read-only navigation/snapshot/back/scroll/image/vision operations and keep click/type/press/console/dialog/CDP mutation operations denied. Preserve SSRF/private-path/query filtering and test both positive and negative tool-gate cases. A credential detected for an alternate provider is not fallback evidence when another backend is explicitly selected; probe the selected search and extraction providers independently.

When a protected credential-bearing file is accidentally read during inspection, stop candidate construction, verification, restart, and deployment. Owner confirmation that the payload stayed on an approved provider does not override the protected-artifact rotation boundary. Require owner-led rotation/revocation, invalidate downstream evidence, and issue a fresh candidate pin before resuming.

## Public-agent research and provider contract

For public research-bot repairs, keep the browser boundary explicit: ordinary research should use search plus extraction; if bounded browser research is intentionally exposed, allow only read-only navigation/snapshot/back/scroll/image/vision operations and keep click/type/press/console/dialog/CDP mutation operations denied. Preserve SSRF/private-path/query filtering and test both positive and negative tool-gate cases. A credential detected for an alternate provider is not fallback evidence when another backend is explicitly selected; probe the selected search and extraction providers independently.

When a protected credential-bearing file is accidentally read during inspection, stop candidate construction, verification, restart, and deployment. Owner confirmation that the payload stayed on an approved provider does not override the protected-artifact rotation boundary. Require owner-led rotation/revocation, invalidate downstream evidence, and issue a fresh candidate pin before resuming.


For a fan-out completion wave, the parent must reconcile every lane from durable, candidate-bound output before closing the wave or marking a task complete. Do not infer completion from dispatch success, a running process, a worker self-report, an output-preview line, or an expected report path.

1. Predeclare one unique result path and schema per lane; distinguish `candidate_complete`, `blocked`, `rejected`, `needs_escalation`, and `failed`.
2. After workers return, verify each result path exists, is non-empty, parses as the required schema, names the exact candidate identity, and records gates, changed paths, residuals, side effects, and verifier status. Missing/empty/malformed output is a lane failure or evidence blocker—not completion.
3. Reconcile the result against live state: inspect process exit/state, artifact existence and hashes, source/status changes, and any referenced logs. A report that claims an artifact or deployment exists must be read back independently; do not trust the report alone.
4. Keep lane disposition separate from wave disposition. One lane can pass candidate gates while another is rejected or missing; the wave remains open until every required lane is terminal and every acceptance-triggering lane has an independent verdict.
5. Never mark `completed` merely because local builds passed. Mark only the narrow evidence-backed work complete, leave blocked/rejected lanes open or escalated, and report owner-effect gates separately.
6. If a worker changes the candidate after reporting, or a report is written to a different path/identity than dispatched, issue a successor pin and invalidate the prior evidence before any review.

Use `references/parallel-wave-reconciliation.md` for the reusable lane ledger and closeout checklist.

### Mod-port artifact and reproducibility probes

For a fresh Minecraft/NeoForge or other loader port, add these probes to the independent review rather than trusting the parent's inventory:

1. **Define the effective source set from the build.** Enumerate the source directories actually wired into the active build, then separately enumerate stale/template trees such as `common/`, `neoforge/`, `src/ported`, or `src/port-pending`. A full-looking repository tree is not evidence that those files compile. Flag duplicate classes and excluded functional trees as scope risks, even when the active source set is complete.
2. **Map top-level classes, not raw file counts.** Exclude intentional `package-info.java` cases, map every active implementation source to a top-level class in the primary artifact, and report inner-class expansion separately. This avoids false positives from package descriptors and catches bootstrap-only artifacts.
3. **Rebuild independently with a clean, forced invocation.** Run the exact named gate from the candidate root with `clean` and, where feasible, `--rerun-tasks`; use the documented pinned Gradle binary if the wrapper is incomplete. Record exit code, toolchain, artifact size, and SHA-256 after the rebuild. A green rebuild whose hash/size differs from the claimed artifact is a reproducibility/candidate-identity blocker, not a cosmetic difference.
4. **Prove runtime dependency ownership by symbol coverage.** Inspect both the outer jar and every nested Jar-in-Jar archive. For each non-loader dependency referenced by application bytecode (for example JDBC, Discord SDK, HTTP, JSON, or crypto packages), prove that its classes are present in the declared runtime location and that metadata paths exist. A compile-only or declared `implementation` dependency with no outer/nested classes is a blocker when the code loads it at runtime.
5. **Validate mixin declarations bidirectionally.** Every declared mixin must have a packaged class at the declared package/path; every packaged mixin-like class must be intentionally declared or explicitly documented as an ordinary adapter. Empty mixin configs are acceptable only when no mixin behavior is required; they do not prove port completeness.
6. **Separate runtime availability from artifact evidence.** A valid ZIP, green compile, exact class mapping, and correct loader metadata still do not prove dedicated-server startup, event-bus registration, database initialization, optional-mod behavior, or live external-service paths. Report those runtime gates as unavailable unless actually exercised.

Keep the reusable Minecraft-specific matrix in `references/neoforge-26-1-porting-gates.md`.

If the verifier times out or lacks a final verdict, the candidate remains unaccepted. Do not verifier-shop or convert parent-owned evidence into independent evidence.

## Fast project-context/index candidates

For a Quick Context, repository map, or fast codebase-index feature, review the index as a **candidate map**, not as source-of-truth content:

- Require metadata-only inventory in the MVP: relative paths, sizes/timestamps, extensions, and bounded summaries; never ingest file contents merely to build orientation context.
- Require bounded **collection**, not only a bounded returned result: subprocesses must enforce output/record limits while producing output, rather than truncating after `communicate()` or after splitting a complete `git ls-files`/status result. Probe both tracked and unborn repositories.
- Require explicit opt-in for prompt injection and place the result in the workspace/context tier, never the stable safety/cache tier. Compatibility APIs that flatten prompt tiers must explicitly exclude the context index.
- Test the complete activation path, not only the scanner: config defaulting, prompt assembly tier placement, built-in tool discovery/registration, handler ABI, and default tool-schema behavior.
- Gate filesystem exposure with gitignore-aware enumeration, bounded non-git fallback, credential-like path filtering, symlink/root containment, external atomic schema-versioned root-keyed cache, and restrictive cache permissions.
- Label retrieval output `candidate_only`/`stale` and clamp malformed inputs, including non-finite numeric values. Require a fresh `read_file`/search read-back before edits or claims about current files.
- Preserve unrelated dirty-tree changes. Freeze and hash the exact new-file set, tracked diff, and test scope before independent review.

See `references/quick-context-mvp-review.md` for the reusable acceptance matrix and the read-only independent-review brief used for this class of candidate.

## Non-repository archive/world candidates

For large archive/world transformations, apply the same candidate-freeze rule without assuming a Git tree. Bind the exact source path, expected byte size, source digest, transform root, tool/version digest, query, dimension scope, and candidate path. Preserve the source immutably. Treat local extraction/trim as candidate generation; require a quiescent read-only verifier against the exact candidate before packaging, then rerun hash, complete archive structure/read, and post-transfer read-back gates. A verifier must inspect the data class it is meant to verify: terrain `region/r.*.*.mca` files are distinct from `entities`/`poi`, and empty Anvil slots are not present chunks. A failed or stale verifier result rejects the candidate; fix verifier scope/semantics and rerun before mutating again. For the reusable mounted-source/local-scratch pattern, see `references/archive-world-candidate-gates.md`.


Report tersely in this order: disposition; candidate identity/evidence match; parent gates; verifier verdict; changed paths; candidate P0–P3 defects; inherited residual blockers; unavailable runtime evidence; effect-authority status.

Never report release-ready while unresolved P0–P2 defects, false-positive success paths, incomplete candidate identity, or required runtime evidence gaps remain. Acceptance is not effect authority.

## Repair-loop lessons: interrupted gateway candidates

For a gateway/session-resume repair, keep the original candidate and each successor distinct. First isolate the intended fix onto a clean baseline; do not treat a copied dirty worktree as a minimal release merely because only one runtime file is under review. Add a direct regression test for the exact failure path, including queued-follow-up delivery and synthetic-resume metadata propagation, before broad-suite review.

When a verifier discovers a second defect in the candidate (for example, an undefined local introduced in a follow-up branch), issue a successor candidate identity, rerun focused gates, recompute hashes, and dispatch a fresh verifier. Never patch in place while retaining the prior verifier's evidence.

A full-suite failure outside the intended change is an inherited residual blocker, not permission to repair unrelated sibling work and not evidence of a clean repository. Compare against the exact baseline when practical and report candidate-scope failures separately from repository-wide failures.

If an independent reviewer times out or exits without a complete durable structured verdict, the result is `BLOCKED` even when parent tests pass. A missing/empty verdict file is not acceptance evidence; retry only after inspecting the candidate and verifier state, and preserve the failed transport as an evidence gap.

## Release-candidate claim and artifact-path closure

For Minecraft/mod release candidates, verify claims against the exact target bytecode and packaged artifact, not against historical review prose or a changelog entry. Before freezing the candidate, inspect dependency class members with `javap` or equivalent read-only class inspection and reconcile every advertised method selector, target version, and behavior claim with the implementation and packaged mixin configuration. A claimed continuation-method guard is a defect when source and JAR implement only activation/tick guards, even if those are valid fixes.

Bind artifact path, filename, byte count, and SHA-256 as one tuple. The pin, gate packet, verifier prompt, and filesystem path must name the same artifact; a correct hash at a differently spelled or nonexistent path is a candidate-integrity blocker. After any final source, documentation, workflow, metadata, or release-script edit, issue a successor pin and rebuild the primary artifact before independent verification. Do not reuse an earlier JAR merely because the edit appears non-runtime.

For folded `MANIFEST.MF` attributes, parse continuation lines according to the manifest grammar and remove continuation indentation before comparing values. Validate the same reconstruction logic locally and in release CI; a raw substring check can fail on a legal line wrap, while a permissive check can miss a split selector.

## Full semantics-preserving optimization companion

When the owner asks for the *full* optimization set while preserving gameplay, do not equate a conservative subset release with completion. First freeze the complete optimization history and classify every changed hunk/file as `SAFE_PURE`, `REQUIRES_PROOF`, `BEHAVIOR_DRIFT`, `DEADLOCK_OR_SAFETY`, `COMPATIBILITY`, or `NOT_MIXIN_FEASIBLE`. The deliverable is a standalone companion only; it must not ship upstream implementation classes/resources or become a fork/replacement.

Define “no gameplay change” explicitly before implementation: preserve AI timing/cadence, RNG consumption, state/lifecycle transitions, target selection, spawning/worldgen, combat/progression/taming, network protocol/packet behavior, and rendered output. Therefore exclude cadence throttles even when defaults are `1`; a configurable path that permits intervals above `1` is still a gameplay-affecting behavior change. Exclude deadlock fixes, compatibility adapters, UX changes, spawn-baseline/routing changes, and defensive protocol wrappers unless separately requested and reviewed.

Port the maximum proven-safe set, not merely the easiest family. Prefer exact descriptor-pinned `@Redirect`, `@ModifyArg`, `@ModifyVariable`, or narrow `@Inject` transformations for redundant calls, lookup reuse, allocation elimination, constant arithmetic, and renderer argument reuse. A broad method overwrite or a source-level port is not acceptable evidence of a companion optimization. If a transformation cannot be represented safely with Mixins or cannot be proven observationally equivalent, classify it as deferred rather than guessing.

The final report must distinguish: (a) full-history coverage and dispositions, (b) implemented companion scope, (c) package/runtime correctness, (d) behavioral-equivalence evidence, and (e) measured performance evidence. A partial release must be labeled partial and must not be promoted or described as the full optimization deliverable. See `references/full-optimization-companion-matrix.md` for the classification matrix and review packet.


For a new performance companion to an existing Minecraft mod, keep performance scope, deadlock/safety fixes, compatibility adapters, and upstream-version decisions as separate candidate dimensions. Do not copy an existing fix into the performance jar merely because it touches the same entity or tick path. First inspect the exact target bytecode and upstream release state; if the upstream mod is discontinued or a newer version exists, freeze the target version explicitly and re-audit before release.

Use a dedicated sibling workspace and artifact identity. The pin must include the exact Minecraft/Forge/Java/upstream-mod tuple, dependency hashes, complete new-file manifest, primary JAR path/size/SHA-256, packaged runtime copy hash, and the source/runtime evidence paths. A successful rebuild or a prior runtime log is stale after any source, metadata, documentation, or packaging edit; issue a successor pin and rerun the gates.

For cadence-throttling or scan-reduction patches, verify all of the following before independent review:

- interval `1` preserves upstream cadence and is tested explicitly;
- work is phase-staggered per entity rather than synchronized to one global tick;
- skipped activation clears every state field that upstream lifecycle code can later observe (`lookAt`, `partner`, and equivalents);
- continuation, start, stop, tick, navigation, and execution methods remain untouched unless the scope explicitly includes them;
- null, stale-state, subsequent-successful-activation, and completion paths have lifecycle coverage;
- metadata matches the exact supported loader/version/side boundary, rather than a broad range copied from upstream.

Separate three claims: package/runtime correctness, behavioral compatibility, and measured performance improvement. Compilation, mixin application, server readiness, and a deterministic cadence fixture prove none of the third claim. A performance candidate remains `BLOCKED` until repeated before/after runs use the same world, entity population, workload, warm-up, duration, hardware/JVM, and profiler/measurement method, with MSPT distributions and attribution for scan/query cost, allocations, and worst-tick behavior. Run the exact candidate under the pinned Java version; a host-default Java launch is not equivalent evidence.

The reusable Minecraft performance review matrix and phased-cadence/lifecycle checklist are in `references/minecraft-performance-candidate-gates.md`.

## Provenance and evidence-channel hardening

For reproducible release candidates, keep three identities explicit: the implementation/source/build commit that produced the pinned artifact, the later report/provenance commit, and the artifact path/size/SHA-256 tuple. A report must never call its own descendant commit the artifact source commit or embed its own full hash; verify report provenance externally with `git rev-parse` and retain the implementation commit separately. Documentation-only changes still invalidate a prior verifier pin when the acceptance report or release claims change, so issue a successor report identity and obtain a fresh verifier verdict without silently repinning the artifact.

Keep worker transcript logs separate from raw runtime evidence. A combined stdout capture containing worker prose, wrapper output, or orchestration text is disqualified as runtime evidence; preserve it for diagnosis, mark it invalid, and inspect fresh unmodified runtime logs instead. Parent-side acceptance requires direct read-back of the artifact hash/runtime-copy `cmp`, primary logs, process/port cleanup, and the final structured independent verdict. Sol acceptance applies only to the exact two-part commit identity and artifact bytes it reviewed; publication remains a separate owner effect.

## Pitfalls

- Hashing only tracked diff content while leaving new files unbound.
- Treating a report's embedded full-file hash as stable when the report hashes itself; use a non-self-referential canonical digest and keep the external full SHA as a separate pin.
- Treating a successful owner-authorized file copy as activation without proving a new service/process lineage; verify fresh PID/start time and child process identity.
- Attempting to restart the gateway from inside that gateway and treating the self-restart guard as a deployment failure; use a separate operator-shell path, then verify fresh state.

- Reusing a worker's test log as independent verification.
- Running one broad multi-loader build when isolation is required.
- Treating a primary-artifact directory listing as a release manifest.
- Closing an audit batch after dispatch submission rather than confirmed completion.
- Counting rows before permission filtering.
- Calling an in-memory dead-letter list durable.
- Redacting after persistence.
- Treating service-active, source-present, or build-green as live user-path proof.

## References

Use `references/public-multi-artifact-worker-gates.md` for delegated public HTML/Markdown or other multi-artifact worker updates, exact Grok Build Routera-backend continuation, and filesystem read-back gates.

- `references/dirty-tree-candidate-pinning.md` — candidate identity and untracked-file hashing.
- `references/acceptance-boundary-negative-cases.md` — reusable negative-case review matrix.
- `references/vonixguardian-remediation-negative-cases.md` — multi-loader rollback/query/queue/redaction/package negative cases.
- `references/packaged-artifact-user-path-gates.md` — separate source-set boot, packaged-artifact boot, and unchanged-client/user-path acceptance gates.
- `references/isolated-1182-c2me-pack-test.md` — isolated Claws of Berk 1.18.2 + C2ME pack-test and existing-world gates.
