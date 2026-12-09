---
name: orchestrated-grok-coding
description: Use when Oro delegates substantial Vonix builds to Grok CLI.
license: MIT
author: Oro / Vonix
version: 1.2.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/orchestrated-grok-coding sha256:79d41a8b03bacde5; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Orchestrated Grok coding

> **The authenticated Grok CLI is the owner's PRIORITY candidate-worker route whenever subscription capacity is available — not a fallback of last resort.** Default to it for substantive candidate work and fan it out as parallel workers across genuinely disjoint cells; reach for another mechanism only when the Grok route is actually blocked (quota/entitlement/provider failure), and then only with explicit owner direction. Builds stay serialized regardless of worker count — see the fan-out sizing pitfall below. Recheck live capability, task fit, data class, risk, cost, context, and verifier needs per dispatch; owner direction and fresh evidence override the default.
>
> **Pin the model id from the live catalog every time — the id is not durable.** The CLI's default tracks the shipped generation and standing notes lag it (a `grok-4.7` default was observed where the notes still said `grok-4.6`), and the catalog carries several generations at once. Run `grok --version` and `grok models` at dispatch, use the owner-named id when the owner names one, otherwise the catalog default, and record the id in the brief, the launch command, and the report. When the owner says "let it decide", that is latitude over *design*, not over the route — still pin an explicit id rather than leaving the model implicit.

Use this skill when the owner asks Oro to build, redesign, review, or operate a Vonix repository through the authenticated Grok CLI. Oro is the orchestrator and owner-facing control plane. Grok is a bounded worker using an exact model id pinned from the live catalog; it does not become the planner-of-record, acceptance authority, independent verifier, or owner-facing operator.

### Owner-locked direct Grok subscription lane

When the owner names the direct Grok subscription route and explicitly excludes Sonnet from implementation, treat that as a binding implementation constraint: dispatch the real Grok CLI, do not wait for Sonnet to recover, and do not route the worker through a Sonnet classifier or Routera/G0I substitute. For explicitly source-only, non-sensitive R3 work, record a human-owner state owner in the risk preflight with sanitized inputs, exact allow/deny paths, candidate-only authority, parent deterministic gates, and one independent Terra read-only verifier; this exception never admits protected payloads or bypasses a genuine authority decision.

Resolve the canonical project before dispatch. If the manager registry lacks the project but the live checkout remote, source root, and prior owner-confirmed lineage agree, create a bounded project-registration candidate, obtain one independent read-only advisory on the exact delta, apply only that reviewed delta, and read back the registry hash. Treat conflicting repository `AGENTS.md` identity text as advisory until reconciled against the live Git remote; preserve it rather than silently rewriting it. Record the requested Grok alias and the backend reported by the completed CLI separately—`grok-4.7` may resolve to `grok-4.7-build`—so route identity is never overstated.

### Owner-selected planner-only mode

When the owner explicitly says Oro is **planner/coordinator only** and the named Grok CLI model must execute all implementation, treat that as a route constraint: do not patch substantive project files in Hermes, do not substitute `delegate_task`, and do not silently switch to Routera/G0I or another model. Oro still owns the brief, candidate pin, scope reconciliation, deterministic gates, independent verification, acceptance record, and effect-authority boundary. A worker startup, progress sentence, or clean exit never waives those parent-owned gates.

### Review findings are implementation input, not a release verdict

When the owner asks Grok to begin a candidate after an audit, treat the audit as the evidence-backed implementation backlog. Distinguish these states explicitly: `REVIEW_COMPLETE`, `CANDIDATE_IN_PROGRESS`, `CANDIDATE_ACCEPTED`, and `RELEASE_READY`. Do not answer an implementation request with only “2.1.1 is not ready” unless a candidate has actually been built and a named gate established that state. Create the candidate pin, isolated worktree, full-scope brief, and direct Grok dispatch immediately; keep acceptance, publication, deployment, and release readiness separate.

### Do not dispatch implementation while the audit you ordered is still running

Owner requests often arrive as two messages: *"review this in detail"* then *"fix it."* The second does not cancel the first, and dispatching on the second while the first is still in flight means the worker spends its budget on the priority order you invented before the evidence existed.

- **Sequence it: audit → brief → dispatch.** If the audit is running, wait for its reports before pinning scope. If the owner has already demanded dispatch, dispatch a brief built on your own verified findings but say plainly that the audit is still running and the brief may need a successor.
- **If you already dispatched, correct it properly.** A running worker editing the wrong priority is worse than a restart. Check `git rev-list --count <base>..HEAD` and `git status --porcelain` first: zero commits and zero dirty files means there is nothing to preserve, so stop it and relaunch with the corrected brief. Source edits already present means preserve them and issue a successor rather than launching an overlapping worker.
- **Restart with the correction at the TOP of the brief**, not appended. A correction section buried 200 lines below an aesthetic mandate gets skimmed by the same workers you are trying to steer.
- **Never `delegate_task`-steer a direct CLI worker.** `delegate_task action='list'` returning no children tells you the Grok process is not a delegation child and there is no steering channel — kill by resolved PID and relaunch. Use `ps -eo pid,args | grep '[B]RIEF-NAME' | awk '{print $1}'` so the pattern cannot match your own shell.

### Establish the baseline gate before the worker touches anything

Run the project's own test suite on the pinned base commit and record the exact counts **before** dispatch. This is not paperwork:

```bash
./gradlew -PbuildProfile=<profile> :<module>:test --no-daemon
# then reconcile the JUnit XML, not the console summary
python3 - <<'PY'
import glob, xml.etree.ElementTree as ET
t = f = e = 0
bad = []
for p in glob.glob('<module>/build/test-results/test/*.xml'):
    r = ET.parse(p).getroot()
    t += int(r.get('tests', 0)); f += int(r.get('failures', 0))
    e += int(r.get('errors', 0))
    if int(r.get('failures', 0)) + int(r.get('errors', 0)):
        bad.append((r.get('name'), r.get('failures'), r.get('errors')))
print(f'tests={t} failures={f} errors={e}')
print('failing suites:', bad or 'none')
PY
```

Three things it buys you:

1. **A pre-existing failure is separated from a worker regression.** A suite that has been red on `main` unattended means "all tests pass" was never true, and without the baseline you will either blame the worker for it or let the worker quietly "fix" it by weakening an assertion.
2. **You can state the baseline in the brief**, so the worker knows which failure is its own and is explicitly told to explain rather than paper over the inherited one.
3. **The delta becomes the acceptance evidence.** "1245 tests / 1 pre-existing failure → 1260 tests / 0 failures" is a verifiable claim; "tests pass" is not.

A red test found this way is itself a finding about the repository's gates, worth reporting even when it is out of scope: a gate nobody reads has been passing nothing.

### A worker's commits are candidates until you run its tests

When the worker returns `candidate_complete`, do not put its fixes on a public surface on that basis. Read the diff of the specific commit, then run the tests it added:

```bash
git log --oneline <base>..HEAD
git show --stat <sha>                      # did it add a test at all?
./gradlew ... :<module>:test --tests '*TheNewTest' --no-daemon
```

Then read the result XML for that test class rather than the console line — partial
Gradle runs report `FROM-CACHE` and `BUILD SUCCESSFUL` even when the filter matched
nothing:

```bash
ls <module>/build/test-results/test/*TheNewTest*.xml   # absent = did not run
```

A fix with no test is `NEEDS TEST`, not `FIXED`, on any public surface. A fix whose test you have not run is `NEEDS TEST` too — the worker's own "tests pass" is a claim about a tree you did not build. Partial Gradle runs can also report `FROM-CACHE`; read the XML result rather than the console line.

### An enumerated brief caps a capable worker at your imagination — give the bar, not the list

**The same rule governs how the answer must look, not only what to ask for.** Do not
dictate the order of work, the exact output wording, or new command/file/API names for
capabilities you merely diagnosed — naming is design. Give the defect and the invariant,
withhold the mechanism. Owner phrasing: "use it as consideration", not a work order.
A worker handed only the invariant invented a recovery semantic the parent had not
specified; one handed a parent-authored mock returns the mock. Full partition, the
three-part way to state a defect without designing its fix, and the recovery sequence:
`references/brief-shape-and-worker-latitude.md`.

When the owner asks for a whole-codebase review-and-fix, or to make a product release-ready, **do not hand over your findings as the scope.** Anything you enumerate came from a method that only finds what it was pointed at — a keyword scan, a diff against reference implementations, one live review pass. A strong model will faithfully complete that list and stop there, which means the product ships against *your* inventory of what might be wrong rather than against what is actually wrong. The gaps nobody named are the ones worth the most, and only a worker with real context on the product can see them.

Give three things instead:

1. **The bar**, stated as failure modes rather than features — for an operator product: *a stranger could be given this and it would not lie to them, lose their work, or expose them.* Failure modes are generative; feature lists are finite.
2. **Hard constraints** — which gates must stay honest and at what baseline, what must not regress (design language, a specific surface's behaviour, licences), what is out of scope (sibling repositories), and that the parent deploys rather than the worker.
3. **Permission to remove and to disagree** — say explicitly that deleting dead code, unreachable controls, or features that promise more than they deliver is a valid and often correct move, and that if something on your list is not actually a problem the worker should say so and explain why. Without that permission a release pass degenerates into additions.

Your enumerations can still go in the brief, but label them as **examples of the shape of the concern, not a checklist** — and say that finishing that list is not finishing the job. When the owner sends examples before a mandate, that is the signal: they are illustrating, not scoping.

A worker given an open mandate should be asked first for **its own release assessment in writing** — its bar, a severity-ranked blocker table with evidence, what it considers defensible to leave out, and what it cannot verify without an owner action. That assessment is the deliverable that tells you whether the worker understood, and it catches the case where the real blocker is something nobody in the conversation mentioned.

Corollary: **a capable worker will correct the parent's factual claims, and that is the behaviour you want.** A measured live value beats a default read out of source; when the worker's evidence contradicts the brief, adopt the measurement and record that the parent was wrong rather than restating the original figure.

### Hunt "declared but never wired" — the defect class a gap analysis cannot see

A missing capability is visible to a scan. A capability that is **advertised and silently refuses** is invisible to one, and it is the worse defect: the model is told it has a tool, plans around it, and every call fails closed. Nothing crashes, every gate passes, and the feature has never worked.

Two shapes, one rule — **a declaration requires a production constructor, not only a test one:**

- **A tool with a configured/scoped/unconfigured pair.** Production registers the unbound variant while the tests call the bound one, so the tool advertises itself in the catalogue and refuses every real call. Grep for the constructor and read where it is invoked:
  ```sh
  grep -rn '::scoped(\|::configured(\|::unconfigured(\|::new_unbound' crates/ --include=*.rs \
    | grep -v '/tests\|_tests\.rs\|/test_'
  ```
  A constructor whose only call sites are tests is an unwired tool.
- **A module with an event enum and a runner but no producer.** An event type defined with a handler and a timeout, and zero construction sites outside its own file, is dead machinery — a plugin or hook author can declare an event that will never fire. Verify by counting uses of each variant from outside the defining module:
  ```sh
  for v in <Variant>...; do echo "$v: $(grep -rn "<Enum>::$v" crates/ --include=*.rs | grep -v '<module>.rs' | wc -l)"; done
  ```

Removing such a tool fails registry-count checks, so the honest fix is binding it, not deleting it — and the same bug often recurs in a sibling tool, so when you find one, audit every tool that has the same constructor shape before reporting. Say in the report which of the two shapes you found, since "wire it" and "delete it" are different owner decisions.

### Full-scope corrections and successor dispatch

Interpret owner language such as “all changes” as all evidence-backed repairs in the pinned review across every enumerated compatibility cell, not merely the first P0 slice. If a live worker has not changed source and the owner broadens the scope, inspect its state, stop it, verify the worktree is still at the pinned base, issue a successor pin/brief, and restart one worker on the corrected scope. If source changes already exist, preserve them, reconcile the changed paths, and continue or issue a successor rather than launching an overlapping worker. Never leave two implementation workers competing for one candidate tree. When a worker returns `candidate_complete` but its own gaps leave required cells or runtime paths unprobed, preserve that result as immutable predecessor evidence and stage a successor snapshot before continuing. Do not continue in a copied tree that shares a `.git` worktree admin/index with the predecessor; use a real new worktree or an independent source snapshot, verify inherited bytes and the base tree, and commit the snapshot before dispatch. Keep validation-only successors distinct even when source bytes are unchanged because the runtime/evidence identity changed.

### Evidence-gap continuation and copied-worktree snapshots

Treat `candidate_complete` with named runtime or coverage gaps as a **candidate provenance state**, not as acceptance or a reason to restart from scratch. Freeze the predecessor result, artifact hash, scope, and evidence first; continue only the explicit gaps in one successor phase, and keep the prior candidate immutable.

Before creating that successor, inspect the candidate's `.git` entry and worktree metadata. If a copied tree's `.git` file points at another worktree's administrative directory, do not copy it again or let two roots share an index. Create an independent source snapshot with a persistent layout, for example:

```bash
rsync -a --exclude='.git' --exclude='build' --exclude='run' --exclude='.gradle' --exclude='dist' <predecessor>/ <successor>/
git -C <successor> init
git -C <successor> config user.name 'Hermes Candidate Freeze'
git -C <successor> config user.email 'hermes-candidate@vonix.invalid'
git -C <successor> add -A
git -C <successor> commit -m 'Freeze successor candidate base'
```

Pin the successor commit and tree together with the predecessor result/artifact hashes. Excluding generated build/runtime/output trees prevents stale artifacts from masquerading as source identity; preserve required evidence and source files explicitly. Reconcile the copied tree before dispatch, including tracked deletions and untracked candidate files.

For a substantive continuation on the same Grok lineage, use a forked resume against the successor root only after the live catalog, exact marker probe, and candidate pin pass:

```bash
grok --resume <session-id> --fork-session --prompt-file <brief> \
  -m <live-model-id> --reasoning-effort high --cwd <successor> \
  --always-approve --no-subagents --output-format json \
  > <raw-result>.json 2> <stderr>.log
```

A forked resume preserves useful context without allowing the predecessor tree to be edited. With JSON output, the redirected result can remain zero bytes until the worker finishes; inspect the process/stderr once for launch validity, then gate completion on quiescence plus the structured result and exact candidate identity—not output-file growth or worker self-report.

Runtime coverage must be enumerated at the same granularity as the contract: one successful table/endpoint/cell does not close a required set of eight, and a finite zero-hit negative control is only a bounded observation. Require per-target evidence, exact artifact identity, and explicit residual gaps before allowing the candidate to advance.

### Multiversion loader cells are independent deliverables

For multiloader/multiversion Minecraft work, enumerate every requested cell in the candidate pin and brief. Treat each NeoForge generation as an independent compatibility contract with its own source/adapters, metadata ranges, build/package checks, and runtime evidence. Never infer 26.x support from 21.x, widen a loader range without matching evidence, or accept shared-core reuse as proof of parity.

**Enumerate the loader's real releases before pinning the lane matrix — never map the version pattern the owner names onto cells.** Owners speak in families ("26.1.x", "all 26.x.x") but loaders publish per-dist builds, and a patch family routinely collapses to one or two real dists. Query the authoritative version list for the loader AND for Minecraft, then derive cells from what actually exists. A family can be pre-release-only at some patch levels (e.g. some patch versions exist only as `-alpha`/`-beta` builds with no stable release), which means the named cell has no stable artifact to target and must either be dropped or explicitly pinned to a pre-release. State the collapse to the owner with the evidence, because it changes the deliverable count.

**A closed dependency range is the reason a version is unsupported — not a missing feature.** Before proposing to "just widen the range", read the cell's declared ranges in its mod metadata. Bounds like a loader range capped at the next minor and a Minecraft range capped below the next dist will make a server **refuse** rather than warn. Widening alone converts a load-time refusal into a runtime failure, because per-version API drift (`Identifier` vs `ResourceLocation`, permission types, NBT input/output types, entity-processor types, regrouped packages) is baked into the compiled descriptors. Support for a new version requires a cell compiled against that version's mappings with its own declared range plus boot evidence — say so instead of offering a range bump.

**Mark pre-release loader pins as pre-release everywhere.** When a cell targets a loader that has only beta builds, pin the exact beta, mark the artifact pre-release/beta in its metadata, and publish it on the beta channel rather than stable — and record in the report that the pin must be re-cut when the loader ships stable.

Deriving the cell matrix from upstream release lists, and sizing each cell as a clone-cell versus a new-loader-cell before promising effort or workers, is in `references/version-lane-and-cell-matrix.md`.

**Boot every ported loader cell; a green build proves nothing about mixin bindings.** Compilation only checks a handler's own parameter types — it cannot tell you whether the injection will bind to the real target class. Three defect classes survive a clean build and are caught only by booting a server: callback type mismatched to the target's return (`CallbackInfo` where `CallbackInfoReturnable<T>` is required), descriptor arity/order drift on the target method, and the silent class — `require = 0` hiding a target that no longer exists, so the injection never applies, no error is logged, and the audit feature is simply dead on a server that boots clean and looks healthy. Treat `BUILD_VERIFIED` and `BOOT_VERIFIED` as separate states, audit **every** injection in a cell rather than just the one that crashed (a crash aborts startup before the rest are transformed), and raise `require = 0` to `1` on every bytecode-verified site so a future mapping change fails loudly instead of silently. Run boot tests from local disk — a slow network filesystem times out the loader's own server-bundling step and produces a failure that looks like a port defect. Full defect taxonomy, bytecode-verification commands, the nested-jar extraction trap that produces false "method does not exist" results, and the boot-harness checklist are in `references/mixin-port-runtime-gates.md`.

## Merging parallel cell worktrees onto one branch

When per-cell workers each carry a copy of a shared module (a common-code monorepo), the merge is real work, not a formality. Expect every cell to have touched the same few shared files — the build-profile manifest, the version catalog, the docs, and the shared module itself — and expect those to conflict.

- **Conflict blocks in shared metadata are usually additive, not contradictory**: each cell inserted its own profile/entry. Resolve to the union, then re-read the result as a whole rather than trusting the union blindly.
- **A naive union of a key/value catalog produces DUPLICATE KEYS and breaks every build.** When two cells each add the same key, or add different keys under one section, a line-wise union can emit the same key twice. Prove the file parses before building: for TOML/JSON/YAML run the real parser (`python3 -c "import tomllib; tomllib.load(open('<file>','rb'))"`) and scan for repeated keys. A syntactically invalid version catalog fails every downstream build with a confusing error.
- **Resolve doc conflicts by merging meaning, not by concatenating both sides.** Where two cells documented mutually exclusive facts ("there is no Fabric cell" vs "26.3 Fabric uses Loom") the correct output is the single true statement covering what now exists, not both sentences.
- **Verify the merge actually builds before pushing it.** Run at least one cell's full build (including its tests and any production-mapping check) from the merged tree.
- **Scan the whole tree for leftover conflict markers after resolving, including files you did not expect** — a marker surviving in a build-profile file is a broken build, and a marker committed by accident means the merge was pushed unverified.
- Leave the unrelated shared trees alone: two workers owning the same logical module is the reason the trees were separate, so collapse them deliberately at merge time and report the duplication you reconciled.

For legacy-lane port cells, verify the packaged artifact matches its target runtime and is a real lifestyle adapter, not a repackaged stub:
- **Bytecode level must equal the native server JVM**: check `javap -v <class> | grep 'major version'` (61=Java 17, 65=Java 21). A clean compile on the toolchain JVM is not proof the jar loads on an older-MC server — a major-65 jar throws `UnsupportedClassVersionError` on a Java-17 server.
- **Loader event APIs drift across MC versions**: e.g. Forge `PlayerEvent.getPlayer()` (1.18.2) vs `getEntity()` (1.19.2+/1.20.1). Build and compile per lane so `compileJava` catches it, and verify `javap`/`@SubscribeEvent` shows real lifecycle wiring rather than an `init(null)` stub.

For VSU Architectury template builds (per-lane directories, Java version matrix, version bump across 6 files, artifact collection), see `references/vsu-architectury-multilane-build.md`.

For implementing a large multi-module / multi-lane mod fast with many parallel subagents — contract-spec-first fan-out, disjoint package ownership on a shared common tree, lane-parallel workspace trees, incremental-write briefs, and re-testing transient FS slowness before relocating the canonical tree — see `references/parallel-mod-implementation-fanout.md`.

For a build spanning MULTIPLE separate production repos with dirty live trees (mod + backend + website) run in parallel via Hermes subagents — one git worktree per lane off the pinned base, self-contained brief-to-disk, then ONE final Grok review after all lanes land — see `references/cross-repo-parallel-lane-isolation.md`. That reference also covers recovering a lane that dies on a transport timeout: reconcile its actual git state before trusting its `candidate_complete` claim, re-dispatch EMPTY lanes with pre-pinned anchors, continue PARTIAL lanes via a successor that inherits the surviving files, and split oversized backend route modules into small single-deliverable units.

## Canonical workspace gate

Resolve the exact Vonix project before dispatch: Home `/var/www/VonixNetworkHome-v13-work`, Venary `/var/www/VenaryService`, and Social are separate. Pin one folder, one GitHub lineage, and one rollback checkpoint; forbid sibling/historical trees and cross-project writes.

### New-project and runtime-only source gate

When the requested product path resolves to an installed runtime, a symlink, or a tree without a Git checkout, treat it as a **read-only runtime reference**, not an authoring repository. Create a persistent, source-controlled candidate workspace outside the live root; initialize Git, make a minimal bootstrap commit, record that commit in the pin, and keep evidence/log files outside the submission tree. If no canonical remote exists, state `NEW_LOCAL_CANDIDATE_NO_REMOTE` rather than inventing a repository or binding an unrelated remote. Forbid edits, restarts, credential access, Discord effects, deployment, and publication against the runtime reference unless separately authorized.

### A brief's premises are claims — read the call site before asserting them

A brief states the interfaces and contracts the worker must build against. If one is wrong, the worker
builds correctly against a false premise and the output is wasted; the failure only surfaces at
integration, after the full spend.

- **Open the code that implements a contract before writing it into a brief.** "The server sends X",
  "the client triggers Y", "the menu is registered on both loaders" are claims about specific call sites.
  A premise copied from an earlier summary, a comment, or your own memory reads as authoritative to the
  worker and is the most expensive kind of brief error.
- **Trace who triggers each side of a protocol; an interface existing is not something calling it.** If a
  capability gate depends on a handshake, find the sender. If the sender lives in the component being
  removed or replaced, the new component must take over that responsibility or the feature silently
  degrades to the fallback path while every test passes.
- **State required behaviour as a verifiable property, not an instruction.** "Send the handshake" is not
  testable; "the server routes the menu to this client" is. A property lets the worker report a broken
  premise instead of silently adapting to it.
- **Give the worker an explicit negative-result contract.** Tell it to stop and report when a premise does
  not hold rather than working around it to keep the task moving — a silent workaround produces something
  that passes its own tests and fails in reality.
- **Re-verify the premise when the brief is amended mid-flight.** Two versions in circulation means a
  worker reading the original built against the superseded premise; stop and restate rather than appending.
- **Do not let a green intermediate build stand in for the contract.** A build that compiles against
  fabricated or invented shapes satisfies the compiler and fails at the production call site; define the
  published contract's exact shape and hold the worker to it.
- **Keep the project's own terminology and real paths.** Invented unit names, ledger names, or routes the
  router does not define force the worker to guess, and the guesses surface only as inconsistent behaviour
  at integration.
- **Deliver on the channel the operator asked for.** A brief naming artifact, destination, and channel
  still requires the deliverable to arrive there; a local build with no handoff does not satisfy a request
  to send it.
- **Expect the worker to correct your contract when it disagrees with live state — that is correct
  behaviour.** A worker that obeys a wrong count instead has fabricated data to please you, and one that
  reports "your premise does not hold" has saved the run.

### Subscription entitlement versus headless SDK gate

A consumer model subscription or interactive agent login does not by itself prove that a headless Python SDK or daemon can consume the same entitlement. Keep app/CLI sign-in, SDK/API-key authentication, quota, billing, and service-account routes distinct. Never copy browser sessions or credential-bearing files into a server. Run one fixed, non-sensitive probe through the exact headless route intended for the candidate; if subscription reuse is unproven, keep the provider behind an adapter, provide offline fake-model tests, and record live authentication/quota as an explicit integration gate rather than assuming it works.

### SDK-backed provider completeness gate

For agents built around a newly discovered or lightly documented SDK, separate four claims that workers commonly collapse into one: (1) the package installs, (2) public symbols/signatures import, (3) the candidate's provider calls the SDK and returns a response under deterministic fakes, and (4) authenticated live model execution works. Only the first three are suitable for credential-free parent gates; the fourth requires a separately authorized, protected-data-aware live probe.

Before accepting an SDK adapter, use a disposable environment with credential variables removed to inspect the exact constructor, async/sync boundary, response extraction method, and bounded tool/config enums. Then test the candidate's actual provider method with fake SDK objects or monkeypatches. A config factory that builds `AgentConfig`, or an adapter that always raises `AdapterUnavailableError`, proves architecture/fallback behavior—not a usable provider. If the SDK exposes an async `chat()` while the application contract is synchronous, explicitly test execution both outside and inside an active event loop; use a bounded bridge rather than allowing `asyncio.run()` to crash nested callers. Keep live-auth, quota, Discord connection, and production readiness as named unavailable gates until exercised independently.

The reusable SDK candidate procedure and evidence vocabulary are in `references/sdk-backed-provider-candidate-gates.md`.

## Owner-first lifecycle

### Decide open low-stakes questions yourself; do not gate dispatch on them

The owner has delegated the orchestration judgment to Oro. When a decision has an obvious defensible default — where to stage a candidate, whether to commit work before starting, which of two reversible targets to use — **make the call, state it in one line with the reason, and proceed**. Presenting such questions as blockers stalls a multi-hour build on something the owner has not thought about and expects you to handle; a terse "just do as you normally would" or a one-word "Deployed?" is the signal that you have been narrating instead of executing.

Reserve genuine questions for decisions that are **material and cannot be defaulted**: a new public hostname or cutover, deletion of tracked data, or an ambiguity that changes the deliverable's identity. When a question is genuinely needed, ask it **in parallel with work proceeding** — never as a stop-the-line gate — and keep it to the single fact you cannot determine yourself.

When a correction arrives mid-run, absorb it and keep executing; do not re-litigate the earlier framing or restate the plan at length. Report owner-facing output as decisions, exact evidence, blockers, and the next gate — not as a walkthrough of the reasoning that produced them.

1. Inspect the live workspace, repository guidance, current route/feature inventory, dirty state, toolchain, and available disk space.
2. Classify and pin workspace, base identity, allowed paths, exclusions, data class, server/effect authority, gates, artifact directory, and stop conditions.
3. Write a worker brief naming mission, ownership, no-touch boundaries, requirements, commands, output schema, and forbidden effects.
4. Verify Grok CLI availability and exact model identity with current launcher help/model inventory. Never place credential values in briefs or logs.
5. Dispatch Grok through the real CLI. Preserve the durable brief, worker output, candidate result, and screenshots/artifacts.
6. Reconcile worker output against filesystem state: changed paths, candidate identity, artifact existence/hashes, process state, and real command output.
7. Run Oro-owned deterministic gates independently of worker prose. A worker exit code, screenshot claim, or `candidate_complete` status is not acceptance.
8. Use an independent read-only verifier when risk or acceptance policy requires it. Never use the same Grok lineage as its own verifier.
9. Keep acceptance separate from deployment, publication, restart, DNS, credential, destructive, billing, migration, and retirement authority. Even when the owner permits Grok server management, Oro pins the exact action, target, rollback, forbidden effects, and verification gates.
10. Report disposition, exact evidence, changed paths, residuals, unavailable gates, and owner actions.

## Mechanism separation: direct Grok implementation versus Hermes delegation

### Resolve the child route before diagnosing any child failure

`delegation.model` and `delegation.provider` are **separate settings from `model.default`/`model.provider`**. A child does **not** inherit the orchestrator's provider. Read the resolved delegation route before concluding anything about billing or capability:

```bash
hermes config get delegation.provider
hermes config get delegation.model
```

Then confirm that provider actually serves that model id — a provider's configured `models:` list is authoritative, and a model id belonging to a different provider fails even when the provider is healthy and funded.

**A working parent session proves the PARENT route is funded and says nothing about the child route.** If the orchestrator keeps answering while every child fails, suspect route mismatch before billing. Separate the two signatures:

- `403 Insufficient account balance` → wrong or funded-out route; check provider mismatch first.
- `Model '<x>' encountered an error` after the route accepted the call → that provider does not serve that exact id. Read its `models:` list and use one from it.

**Fix through the CLI, never by hand-editing the config.** The Hermes config is write-protected against direct agent writes and will refuse a patch or `write_file`. Use `hermes config set delegation.provider <p>` / `hermes config set delegation.model <id>` after backing the file up, then read the block back from disk and re-probe with one bounded child. When the owner names a provider, confirming it serves the requested model is still your job — do not set it and discover the mismatch from a failed run.

`delegation.max_concurrent_children` caps the **real** parallel child count. Do not assume it matches an owner-requested worker number: report the cap and map the remainder onto a different mechanism (separate CLI processes are not delegation children) rather than silently running fewer workers than the owner asked for.

Probe a suspect child route with a **minimal prompt and NO output schema**. A schema-constrained probe reports `output_schema` failure and masks the real transport error, which sends you hunting the wrong fault; ask for plain command output plus a marker line instead.

When the owner selects the authenticated Grok CLI, substantive implementation and verifier-directed repair must run through the real direct CLI route with an exact live-pinned model id; do not silently replace that mechanism with `delegate_task`. If the owner specifies the subscription route, invoke the authenticated grok.com CLI with `-m <live-pinned-id>`; verify `grok --version`, `grok models`, and a fixed-marker probe, and do not substitute a Routera variant or another provider's id. Before a new run, inspect existing Grok processes/sessions and their cwd/mission; preserve unrelated active work and never resume or attach to a session unless its exact candidate, scope, and lineage match. Exception: a very small, low-risk, clearly scoped repair with an obvious deterministic check may be performed directly by Luna in Hermes. `process` owns lifecycle control for direct CLI workers. `delegate_task` is reserved for a separately justified Hermes child—typically one bounded independent advisory review or explicit orchestration task—not for launching, repairing, or repeatedly polling the direct Grok worker.

### Do not run a substantive review with a CLI whose artifacts-and-linger behavior you have not checked

A direct CLI worker may write its durable artifacts and then **remain resident** instead of exiting, so process-exit is not a usable completion signal for it. Treat the **artifact on disk** as the completion evidence and reconcile that; never gate a notification, a merge, or a downstream dispatch on "no worker process is running".

This also invalidates process-pattern polling in both directions: an unscoped `pgrep grok` matches unrelated long-lived sessions that never exit and suppresses completion forever, while a path-scoped pattern matches the orchestrator's **own** shells because the scope string appears in the command line. Gate on the artifact plus a quiescence window plus a dedupe state file — not on process presence. See `references/completion-watcher-patterns.md`.

### Do not delegate a whole-repository strategic review to a leaf subagent

A leaf child inherits one non-streaming API call per turn with a fixed response timeout, and every turn RESENDS its accumulated context. A ground-up repo review spends dozens of turns reading sources, diffs, and a 200KB bytecode/text inventory, so the child both approaches its per-call timeout and pays quadratically for its own evidence. It then dies before emitting anything durable, leaving zero report for a multi-hour spend. Use the direct CLI worker (`grok --prompt-file ... --reasoning-effort high`) against a dedicated read-only worktree for any review whose scope is "the whole repository" or that will read more than a couple of large files; reserve leaf children for bounded, single-deliverable tasks. Check `delegation.max_iterations` and `agent.max_turns` before a long corrective loop rather than discovering the ceiling mid-run.

When a child fails this way (non-streaming timeout, 0 durable output), inspect its live transcript before re-dispatching: it may already have concluded the substantive analysis and only failed on the final write. Preserve the transcript as superseded provenance, then rerun the retained conclusion as a fresh bounded worker with unique evidence paths—never re-claim the dead child's unrecovered reasoning as an independent verdict.

Every review brief must name its output paths AND state that both files must exist with the exact candidate identity before the worker may claim completion. Without durable paths the worker has no obligation to write anything, and a run that dies at the last step leaves the parent with nothing to reconcile.

See `references/delegation-vs-direct-worker-selection.md`.

### Owner-authorized alternate CLI after provider exhaustion

If direct Grok returns a substantive quota, balance, entitlement, or provider failure, classify the worker as route-blocked, freeze the partial candidate, preserve its log/result, and do not blindly replay the same request. Continue only after the owner explicitly names the alternate mechanism and exact model/selector. Do not infer alternate-route authority from a general request to use Grok, standing permission to delegate, or the need to keep the task moving; until the owner names the fallback, do not substitute `delegate_task`, direct Hermes edits, or another provider. Create a successor pin, record the superseded Grok route, and label every brief/result with the new mechanism and model; never report the alternate worker as if Grok completed the work.

**A batch launched with one uniform mechanism dies uniformly.** When N workers of the same kind are fanned out and the provider rejects the batch, every member fails identically within seconds and no member does real work — so a pre-authorized fallback is worth more than the fan-out width. Dispatch one fixed-marker probe through the intended route before the batch, and read each worker's own log for the provider error rather than trusting the launch's exit status: `402`/quota/entitlement text in the log is the signal to switch mechanism, not to retry.

When switching mid-project, keep the owner's stated ordering intact where it still applies (for a subscription-exhausted CLI, the pre-authorized fallback is the delegation route). Re-check the fallback route's own concurrency cap and raise it deliberately via `hermes config set delegation.max_concurrent_children <n>` before widening, then re-dispatch the same briefs unchanged — the briefs name paths and contracts, not the transport.

### Owner says WAIT for the route to recover — park it staged and self-firing

There is a third outcome beyond "switch mechanism" and "give up": the owner elects to **hold for the blocked route to be restored** (top up the balance, wait out the quota window). Treat this as a first-class owner decision with its own procedure, because the two obvious responses — idle-polling in the session, or silently falling back — are both wrong. A fallback violates the route contract; manual polling burns turns until the session ends, at which point the staged work is lost.

The correct closure is: **do all the work the blocked route does not need, so that recovery is a single unattended action.**

1. **Freeze everything as if dispatching.** Write the complete worker brief to a durable path — including the owner's answered scope/deliverable decisions — so recovery needs no new judgment from anyone. A brief that still says "TBD on scope" wastes the recovery.
2. **Pin every input hash while you are blocked.** The artifacts you hashed during triage are the candidate identity; record them in the handoff so the eventual worker's findings can be reconciled against the exact bytes that were pinned. This is free work that would otherwise be redone.
3. **Record the blocker as a handoff file, not just a chat message.** Persist route, model, the exact provider error text, the reproductions that ruled out a wrong model id, the owner's decisions, and the expected output paths. A chat report is not durable across the wait.
4. **Write a launcher script that gates on its own probe and refuses to fall back.** It must run the marker probe, dispatch the real worker only on a genuine pass, and **exit blocked with a distinct code when the probe fails** — never proceed to another mechanism. Keep the refusal explicit in the script so a future reader cannot mistake it for an oversight.
5. **Register a route-recovery watcher as a silent scheduled job.** This is a DIFFERENT watcher from the worker-artifact completion watcher: it probes the route, compares against a persisted state file, and **emits output only on a state transition**, so it is silent for the entire wait and speaks exactly once when the route returns or the run completes. On the `blocked -> ready` transition it dispatches the launcher in the background and reports; on `complete` it reports the terminal status.
6. **Test every watcher state before trusting it**, including the two silent ones: first-run-armed emits once, repeat-while-blocked emits **nothing**, ready dispatches, complete reports. A watcher that re-announces its blocked state every tick is spam, and one that never fires is worse.
7. **Never let the launcher's clean exit stand in for completion.** Have it reconcile the expected artifacts on disk and report `ARTIFACT_MISSING` explicitly, so a probe that passes against a still-drained or misconfigured route cannot masquerade as a finished investigation.

Distinguish the failure classes when writing the blocker, because they route differently: a provider-level balance/quota error (`402`-style, reproduced with the catalog default as well as an explicit id) is a **route** blocker awaiting the owner; an error that only appears with one specific id is a **pinning** error you must fix yourself before escalating.

`references/route-blocked-hold-and-recovery.md` carries the launcher/watcher pattern, the state machine, and the handoff schema.

For an AGY/Gemini code candidate, prove the live selector with `agy --help`, `agy models`, and an exact-marker probe such as `agy -p 'Return exactly AGY_ROUTE_OK and nothing else.' --model <exact-selector> --output-format text --print-timeout 90s --disable-slash-commands`. Launch the bounded candidate with the same exact `--model`, pinned candidate root, and read-only reference directories. For Grok CLI single-turn dispatch, use `-p <prompt>` for the prompt and `--always-approve` for non-interactive tool execution; do not use `--mode accept-edits` or any `--mode` flag, which does not exist in the Grok CLI and causes immediate argument-parse failure. During execution, read the live process arguments and require the exact selector and candidate root; a successful marker proves route reachability, while process arguments prove the selected invocation, not acceptance or semantic quality. Parent gates and independent verification remain mandatory.

Keep the route split explicit in every brief and final report: implementation mechanism, verifier mechanism, and any delegation purpose. If an independent R3/R4 verifier route is explicitly specified (for example direct Routera Sol), use that fresh read-only CLI rather than adding a redundant Hermes reviewer. `delegate_task list`/`steer` controls an already-live child; it is not implementation evidence and must not become repetitive progress traffic. Do not create overlapping reviewers after the owner changes the route; stop or let an already-dispatched bounded child finish as appropriate, then use the selected replacement route once.

The reusable dispatch/review checklist is in `references/direct-grok-vs-hermes-delegation.md`. For CLI session reservation, provider-capacity recovery, and separation of route/substantive/completion proofs, use `references/grok-cli-session-recovery-and-capacity.md`.

For owner-requested multi-model audits, keep the phases strictly sequential and candidate-only:

1. Pin the exact workspace/commit, scope, forbidden effects, and report schema before dispatch. If the owner requests elevated Grok reasoning, invoke and record the live CLI effort flag (for example `--reasoning-effort xhigh`); model ID alone does not prove effort.
2. Run one bounded Grok analysis and require a complete durable report with evidence paths, stable issue IDs, fixes, uncertainty labels, and a no-effects statement. A zero exit, startup sentence, PID, or partial output is not completion.
3. If output is partial, inspect the exact Grok session/lineage and launcher state before retrying. Resume that lineage or run a bounded successor phase; do not launch Sol or duplicate reviews against incomplete evidence.
4. After the complete Grok report is read back, run exactly one independent read-only Sol review against the pinned candidate plus the exact Grok report. Repeat only after a material candidate change or independently verified transport/evidence failure.
5. Pass Sol's exact output—not a paraphrase—to the original Grok lineage for final synthesis. Revalidate lineage, workspace, pin, route, and effort setting. Require explicit accepted/rejected/unresolved dispositions; no code or external effect occurs without separate authority.
6. Parent Hermes verifies all three durable artifacts and records model, effort, route, and lineage identifiers. Redundant or superseded runs are process waste, not evidence.

## Grok-as-final-reviewer (parallel Hermes implementation)

For owner-requested reviews of a **deployed, running product** rather than a candidate tree — live UI review, the streaming-auth trap (`EventSource` cannot send `Authorization`, so a turn is `202` and its stream is `401`), the "UI lies" defect class, rate-limit pacing, and cleaning up orphaned headless browser processes — see `references/live-ui-review-of-a-running-product.md`.

When the owner runs implementation through parallel Hermes subagents and assigns Grok 4.6 as the FINAL reviewer, the role split is inverted from Grok-as-implementer and the standing VEco preference governs: Grok does ONE large full-codebase review AFTER all implementation units land — no incremental per-lane Grok reviews, and do not dispatch the Grok second eye until every lane/module/config-pack lands and parent gates pass. A live Grok review against a still-moving or partially-landed tree wastes the single review and can bless an unfinished candidate. Keep each lane's candidate, acceptance record, and effect authority separate; Grok's verdict inspects the exact frozen candidates and is review-only.

## Verifier-rejection repair routing

When an independent verifier rejects a Grok-built candidate with actionable findings, route a substantive or coherent repair back through the exact Grok worker lineage by default. Exception: a very small, low-risk, clearly scoped repair with an obvious deterministic check may be patched directly by Luna in Hermes; do not delegate that small repair solely to avoid parent editing. A verifier rejection is a candidate-state transition (`REJECTED -> ASSIGNED`), not permission to self-accept or authorize effects.

Before resuming, reconcile the live workspace and worker state: pin the current candidate/base identity, preserve unrelated dirty work, inventory any parent edits already made, and confirm the same exact Grok session, model, workspace, scope, data class, and authority contract. Write a compact repair brief containing the verifier's concrete findings, independently checked source locations, the acceptance gates that failed, required regression tests, and the original allow/deny/effect boundaries. Resume the existing lineage for substantive or coherent repairs instead of launching a duplicate worker; for a very small Luna-safe repair, patch directly in Hermes. If the lineage or route is unavailable, record the provider blocker and use only an explicitly authorized same-contract fallback, subject to that small-repair exception.

The Grok worker remains candidate-only. After repair, Oro/Luna must read back the changed paths and durable report, rerun deterministic gates independently, refresh candidate-bound artifacts, and obtain a fresh independent verification against the changed candidate. Do not reuse the rejected verdict as acceptance, treat the worker's repair claim as proof, or claim acceptance from a clean worker exit. Owner effect authority remains separate.

## Async control-plane race closure

For R3/R4 control-plane candidates that perform delayed or irreversible actions, do not treat one happy-path race test as sufficient. Review the whole state machine at every asynchronous boundary between reading an operation, awaiting a dependency/client, transitioning phase, cancellation, and dispatching the first irreversible command.

Require a database compare-and-swap for each authority transition that precedes an effect, with the complementary cancellation predicate. Generic status updates must never reopen `CANCELLED`, terminal, or irreversible rows. Add deterministic regressions for cancellation after the operation row is read, after any client/settings await, immediately before the initial running/announcing transition, immediately before the first irreversible claim, and after the irreversible boundary. Assert both persisted state and the complete no-effect command/power matrix.

If an independent verifier finds two defects in the same cancellation/state-transition family, escalate repair from a single-case patch to a complete state-machine/ordering audit. Each repair creates a successor pin, reruns all deterministic gates, and obtains a fresh independent review; never reuse the prior race verdict.

## Bounded direct-Grok dispatch, optional subagents, and quota closure

When the owner says “proceed with all changes,” do not send one unbounded, multi-domain prompt with a large turn ceiling. Split the work into sequential, candidate-bound phases: bounded inspection, implementation wave, parent-owned gates, and verifier-directed repair. Prefer a compact brief plus durable artifact paths over injecting whole reports or trees. Set a practical turn/time budget per phase and stop a worker that is looping, fanning out without need, or consuming the budget without producing the requested durable result.

Use one direct Grok worker by default. If the owner explicitly permits Grok to delegate subagents, say so in the brief and constrain them to disjoint, non-sensitive inspection or narrowly named candidate tasks; cap their count, forbid deployment/credentials/effect authority, and require the parent to reconcile every changed path. Subagent use is optional, not a reason to fan out. Never let a Grok subagent become the independent verifier or acceptance authority.

For multiversion Minecraft releases, separate the Grok work into candidate-bound phases: source repair first, then serial per-cell builds/tests, then artifact inspection/reporting. Do not combine nine-cell implementation, long builds, artifact verification, and final JSON reporting in one oversized request; long-running build work can consume the worker turn budget before it produces a durable result, leaving an incomplete candidate with no usable report.

A fixed-marker route probe proves only launcher reachability. It does not prove substantive model entitlement, token balance, context capacity, or durable final output. Treat a substantive 402/quota failure, non-zero exit, partial report, or missing structured result as `BLOCKED`/no candidate completion. Do not blindly rerun the same oversized prompt. Freeze the partial candidate, preserve the worker log/report, issue a successor pin for any parent repair, and use only an explicitly authorized same-contract fallback; acceptance still requires the exact independent verifier.

**Run the marker probe before the long worker, and gate it on `stopReason` plus the exact sentinel — never on exit code.** With `--output-format json` the CLI buffers the entire envelope and flushes only at completion, so a prompt-file worker's log stays at **0 bytes for its whole runtime**: you cannot tell a working run from a wedged one, and a wrong/unavailable model id is discovered only after the full budget is spent. The bare-`-p` marker probe is seconds of cost and turns that into an immediate failure. Gate on `stopReason == end_turn` AND the sentinel text being byte-exact; a zero exit with narration-only text and `stopReason: cancelled` is the permission-mode defect, not a pass. Keep the probe's `--cwd` on a scratch directory so it does not seed session state inside the candidate tree.

For dirty source trees, make the Grok worktree from the pinned base and apply the owner's pre-existing tracked diff into it. Hash that inherited patch and include every new/untracked candidate file in the identity packet; plain `git diff` alone omits untracked files. Parent edits after a worker failure create a successor candidate and invalidate downstream evidence.

See `references/grok-bounded-dispatch-and-quota.md` for the reusable phase ledger, subagent contract, quota-failure recovery, and dirty-worktree identity recipe.

## Visual background candidate and atomic public-overlay closure

When an owner supplies an enhanced final frame or still image and asks Grok to animate it into a product background, treat the visual source and the animation behavior as separate candidate properties. Preserve the supplied source byte-identically, pin its hash, distinguish the canonical shipped frame from alternate visual references, and keep generated/procedural motion local unless the owner explicitly selects a different media artifact. Require the candidate to prove that ordinary arrival rendering does not call `play()` or otherwise enable audible playback; only the trusted sound-control gesture may unmute and invoke playback. Add negative tests for initial play-call count, sound rejection, mute reversal, reduced motion, Skip, timing, and zero unexpected network requests. A verifier rejection on any one of these properties invalidates the candidate pin; preserve the rejected tree and issue a successor rather than editing accepted/rejected evidence in place.

For an accepted static UI candidate served from an existing release root, use a new release directory copied from the verified active release and overlay only the allowlisted built public artifacts. Compare the inherited server/data/dependency tree against the prior release, verify service-user readability, back up the exact pre-effect public tree and relevant proxy configuration, switch the `current` symlink atomically, restart only the named service, and read back readiness, exact edge asset hashes, the real browser path, and rollback retention. A transient restart-race response is a deployment residual to diagnose and recheck after readiness, not a pass or rollback decision by itself. Record Hermes acceptance, owner effect authority, deployment effect, and residuals separately.

The reusable source-to-motion and static-overlay pattern is in `references/visual-background-candidate-and-atomic-overlay.md`.

## Worker server lifecycle closure

A dev/preview server, watcher, browser host, or other long-lived child process is an inspection aid, not the worker's deliverable. Do not let a bounded Grok worker end in a foreground server command that prevents its structured result from being written. If a server is needed, run it with a known candidate-owned port and bounded/background lifecycle, record its PID or process handle, perform parent-owned health/HTTP checks against the exact candidate artifact, then terminate only that process and verify the port is closed.

When a result artifact is missing or a worker appears hung, inspect the worker log, process state, child tree, and candidate-owned ports before retrying. Distinguish a healthy long-lived preview process from a model/tool loop or incomplete implementation. Never treat an open port, HTTP 200, or zero exit as completion evidence, and never use a broad kill pattern that could touch unrelated services. Any parent repair still creates a successor pin and requires fresh gates plus independent review.

Use `references/worker-server-lifecycle.md` for the reusable launch, recovery, cleanup, and reporting pattern.

## Grok 4.6 long-context cost gate

Keep every Grok 4.6 request safely below **200,000 tokens**. At or above that threshold, the entire request is billed at the long-context rate, not only the overflow. Before dispatch and every continuation, estimate the complete prompt envelope—including the worker brief, injected files, prior transcript/context, tool output, and requested attachments—not merely the hand-written instruction. Split large work into bounded stages and resume the same verified lineage with a compact handoff when needed. Prefer durable artifact paths plus concise digests/summaries over pasting generated files or long logs. A byte count is not a token proof; if the envelope is near the threshold, repack and split before dispatch.

The pricing prompt budget and the CLI's effective runtime context window are separate properties. When the CLI displays a provider/catalog value such as `500000`, use the supported `context_window` model override, preserve a backup, start a fresh session, and verify the new session's displayed or recorded `contextWindowTokens`/`context_window_tokens`. Config read-back, model listing, and a successful one-turn probe do not prove the effective session window; old sessions may retain their original value. See `references/context-window-configuration.md` for the exact safe sequence and reporting contract.

A zero exit code, startup message, or worker self-report is not completion evidence. Reconcile the live workspace, durable candidate report, changed paths, and exact Grok lineage. If the worker stopped before producing the requested candidate/result, continue the same lineage with a compact prompt rather than launching a duplicate worker. Revalidate the pin, scope, risk, data class, route/model, and prompt budget before continuation.

## Ground-up rebuild gate

Treat “from the ground up,” “full redesign,” or “rebuild the website and its features” as a product architecture task, not a styling pass.

Before dispatch, require:

- a public route/feature inventory;
- a new shared shell and design-system direction;
- materially changed information architecture across multiple public routes;
- interaction requirements, responsive/mobile behavior, loading/error/empty states, and accessibility expectations;
- explicit live-data contracts and clearly labeled preview/example data;
- a candidate-wide build and browser-check matrix;
- a hard rejection rule: homepage-only change, one added section, or an old information architecture with cosmetic polish is incomplete even if the build passes.

For gaming-network products, inspect the result as a product surface: dashboard/control-surface hierarchy, world/server discovery, ranks/leaderboards, social bridge, network/status destinations, identity/account states, and real navigation between them. Visual polish alone is not feature completion.

### "Let it decide" grants design latitude, never factual latitude

When the owner grants design freedom ("from its own knowledge", "I want to see how good it comes out", "begin from scratch"), split the instruction in two and say so to the owner in one sentence: the worker owns **design** unconditionally (design system, IA, component vocabulary, motion, asset direction, the feature set), while the **facts** about the product are fenced. A capable worker left fully unsteered invents the network's substance to make layouts look complete — server names, counts, uptime, testimonials, capabilities — and a page describing a product that does not exist is a defect, not a showcase. The owner's actual question is answered by the design half, so nothing is lost by fencing the other.

Probe the live API yourself and hand over the real response shapes, including the endpoints that 404 so the worker does not code against a remembered route. Expect the worker to **correct your own contract** when your brief's summary of live state disagrees with the real payload — that is the correct behavior, and a worker that obeys a wrong count instead has fabricated data to please you. Gate the result with a parent-owned suite: own typecheck and clean build, dead-link scan over built HTML, fabricated-content and dead-endpoint greps, fixture-label count, and an independent re-fetch of the live API so the worker's evidence trail is reproduced rather than trusted.

Full brief template, gate suite, tracked-contamination check, and the residuals an unsteered worker cannot close (undeclared units, no-browser evidence) are in `references/ground-up-rebuild-fact-fence.md`. That reference also carries the repair trap — a repair that removes the fabricated *strings* while leaving the dishonest branch reachable — and the rule that a repair invalidates the prior verdict and needs a fresh verifier tasked with the regression question the repair worker cannot answer about itself.

Close the browser residual yourself rather than carrying it to the owner as an open gate: run `scripts/multiviewport-capture.py <dist_dir> [out_dir] [routes...]` for real Chromium captures at every route x viewport with horizontal-overflow and console-error detection. It resolves the Chromium binary explicitly, which is required when the installed playwright package and the on-disk chromium build are versioned apart (`launch()` fails with a misleading "playwright install" banner while a good binary sits in `~/.cache/ms-playwright` — locate it, do not re-download). Expect CORS console errors when serving from a local origin; they are the API allowlist working, and they mean the local gate shows only unavailable/empty states, so re-run the same gate on the real preview host for live data.

### Owner chooses the hosting target last, not first

When the owner commissions a rebuild and says "let it decide", the open question — where it will live, and whether the preview runs against real data — is a **staging decision, not a dispatch blocker**. For a product that starts from its own knowledge, the hosting path is a function of what gets built, so opening with it inverts the order and stalls the build on a question the owner has not thought about yet.

Start the worker on the architecture while the hosting questions are still open, then resolve the target when the candidate is near landing. Surface open decisions compactly **and let work proceed in parallel** — do not present the decision as gating the dispatch.

## Persistent workspace and disk recovery

Long-running UI candidates, screenshot suites, and builds should use a persistent location such as `/var/tmp/<candidate>` or an approved project workspace rather than a small `/tmp` tmpfs. Before copying:

- check `df -h` and `df -i`;
- exclude `node_modules`, generated `dist`, `.astro`, caches, browser profiles, and prior workflow output;
- link or reuse a verified dependency tree when safe; for Next/Turbopack, do not use a `node_modules` symlink that points outside the candidate filesystem root because Turbopack rejects it; use a candidate-local materialized dependency tree or a clean lockfile install;
- decide and test the dependency strategy before parent gates, and keep dependencies outside the candidate manifest/allowlist;
- record candidate path and dependency strategy;
- keep headroom for builds, screenshots, and browser artifacts.

If copying fails with `ENOSPC`, treat it as workspace-layout failure, not a worker design result. Preserve the brief and useful partial artifacts, stop the failed worker/process, remove only the failed candidate and directly owned preview artifacts, recreate outside the constrained tmpfs without dependencies, and resume deliberately. Never blindly rerun a long worker against the same full-copy recipe.

See `references/persistent-workspace-recovery.md` for the reusable recovery sequence, the dirty-live-tree two-step staging recipe (pristine baseline commit → copy the committed baseline into the worker workspace), and the case for working within a deliberately near-full host.

## Owner-requested completion notification

When the owner asks to be told when long-running work finishes, build a **completion watcher** rather than promising to report it. Gate on the artifact on disk plus a quiescence window plus a dedupe state file — never on process presence, because a CLI worker can finish its work and stay resident, and loose process patterns match unrelated long-lived sessions or the orchestrator's own shells. Register it as a `--no-agent` scheduled job so empty output is silent and one terminal result is delivered. Test all four states (in progress / settling / finished / repeat) before trusting it. Full procedure, wiring, and the silent-failure pitfalls are in `references/completion-watcher-patterns.md`.

When the owner asks for **periodic status so no agent is lost** across a fan-out, that is the same file's agent-liveness variant: track per-worker transcript byte-growth to separate progress from a hang, match workers by `/proc/<pid>/cwd` rather than cmdline, bound the history window or every finished job reports as stalled, and emit on state change rather than once.

A **route-recovery** watcher — waiting for a blocked provider route to come back, rather than for a
worker to finish — is a third, distinct pattern. Do not reuse the completion watcher for it: it
probes the route, holds a one-word state file, and dispatches the pinned launcher on the recovery
transition. See `references/route-blocked-hold-and-recovery.md`.

## Static Minecraft dashboard deployment closure

When an owner requests deployment of a Minecraft-area dashboard while the backend monitor or automation is incomplete, close the UI candidate and static effect without implying that the backend feature is active. Keep UI and backend candidate identities, pins, acceptance records, and effect records separate. Require the UI to show unavailable telemetry/control and keep live actions disabled until the backend contract is independently implemented and accepted. A pending backend task does not justify reviving an incomplete worker draft or reusing UI acceptance.

For an accepted static UI effect, build and gate the exact pinned candidate in an isolated staging root, capture the live root's pre-effect index/manifest hashes and rollback copy, verify the backup, and use a reversible same-filesystem atomic exchange only after checking that the host supports the chosen mechanism. Afterward independently read back nginx syntax, service state, the named public route, the expected hashed asset, and the edge-served asset SHA-256/byte count against the active file. Record candidate markers and security headers. Browser visual/interaction proof is a separate gate: when no supported browser/display exists, record the residual rather than claiming a visual pass. HTTP 200, an active process, an asset hash, or build success proves only its corresponding layer.

Report exact changed paths, candidate/acceptance/verifier identities, active and rollback roots, pre/post hashes, route result, browser residuals, backend enabled/disabled state, and `NOT_PERFORMED` for backend/Minecraft effects that did not occur. The reusable procedure and evidence pattern are in `references/minecraft-dashboard-deployment-closure.md`.

Verifying a route was removed is not an HTTP check: on a static host with `index index.html; try_files $uri $uri/ $uri.html =404;`, a **missing page still returns 200** via the fallback (and 301 on a trailing-slash redirect to `/<route>/`). After a deploy that deletes a route, confirm the deletion at the file layer (`[ -d dist/network ]` absent) AND follow redirects to the final code, not a bare status; a stale tracked page re-shipping from a fresh build is a real regression that HTTP fluff hides.

## Serving a candidate on its own preview host

When the owner asks for a candidate to be reachable on a non-production hostname so it can be evaluated against real data, `/assets/`-style asset paths are a **build-time brief requirement**, not a deployment detail: a default Vite build emits hashed bundles at the dist root, where they collide with the vhost's reserved single-segment locations (a regex/prefix matcher for a word like `admin` also catches `/admin-<hash>.js` and `/admin-<hash>.css`). All of the worker's own gates pass on a dist the host cannot serve, so the constraint has to be stated up front.

Equally, a hostname resolving in DNS proves nothing: a `default_server` catchall returns HTTP 200 for any unknown host and `try_files … /index.html` swallows unknown routes, so **body-verify against the catchall page** rather than trusting a status code, and treat a vhost parked under `sites-available/_retired/` as inactive however the DNS looks. When the owner names a preview host that differs from the project's own configured name, surface both and get an explicit choice instead of picking one.

The full build-constraint, verification matrix, certificate-reuse, read-only-preview, and rollback-tree-hygiene checklist is in `references/static-app-preview-vhost.md`.

## Discord theme candidate gates

When the candidate is a BetterDiscord/Vencord CSS theme, use the dedicated page-by-page matrix and source-only packaging procedure in `references/discord-theme-candidate-gates.md`. The short version is mandatory:

- Pin the exact public source commit and keep the worker worktree immutable for evidence. At packaging time, create a fresh worktree from the pinned base and apply only the allow-listed theme/source diff; keep worker prompts, reports, logs, and gate artifacts outside the submission tree unless the repository explicitly requires them.
- Preserve the source files' existing encoding and line-ending convention. Do not normalize an entire CRLF file to LF merely to silence `git diff --check`; use a CR-at-EOL-aware whitespace check and separately reject real added trailing whitespace. Any cleanup or source change after a report creates a successor candidate identity.
- Parse the active import graph after removing comments. Documentation examples such as `url(...)`, ellipses, or commented addon imports are not active imports. Resolve relative imports against the candidate file's directory and verify the eventual published/hosted path separately.
- Review at least Home/Friends, DM list/Message Requests, guild text, forum/announcement, voice/PIP, member list, profile/popouts, settings/shop/discover, light/dark, narrow-window, reduced-motion, and focus states. Prefer semantic hooks (`href`, `role`, `data-*`) and treat hashed class selectors as fallbacks. Inspect selector blast radius and specificity; a broad `!important` containment rule can fix one page while breaking an overlay or another surface.
- Require two distinct results: static candidate gates and live visual acceptance. A browser login page, source grep, parser pass, worker screenshot claim, or static `position` check is not a BetterDiscord/Vencord render. If no compatible client/profile is available, record `PASS_STATIC_BLOCKED_VISUAL` (or `BLOCKED` where required) and never call the theme release-ready.
- The maintainer PR draft must name the exact base/candidate identity, source-only changed paths, page/state test matrix, real screenshot/runtime evidence, residual Discord hash assumptions, and owner actions. Do not push or open the PR until separately authorized.

## Live preview and backend evidence

A static build proves generated output only. For UI candidates:

- serve the exact candidate `dist` from a known preview root and verify every named route returns 200;
- capture real desktop/mobile screenshots with candidate paths and byte sizes;
- exercise navigation, filters/tabs, keyboard search, mobile navigation, and meaningful empty/error states;
- probe actual read-only backend endpoints with intended production Origin and record status plus response shape only;
- distinguish browser CORS from backend health. A local-origin CORS failure may be expected when the API allowlist permits only production; do not spoof application CORS just to make a screenshot green;
- never fabricate live counts, users, servers, friends, events, or ranks. Mark synthetic content Example/Preview.

## Prompt budget and phase boundaries

Keep every Grok request strictly below 200,000 input tokens. Crossing that boundary bills the entire request at the long-context rate. Use compact briefs, durable artifact paths, and bounded inspect/build/repair/verify phases; do not attach full trees, repeated logs, or every screenshot. Resume the exact lineage only after revalidating workspace, candidate, scope, risk, and route. Use `agent-prompt-budgeting` for the reusable threshold and continuation procedure.

## Companion-product truth

If the Vonix product has a separately hosted live companion app such as Social, inspect that domain directly and bridge to its real URLs/surfaces. Do not present a fake local feed as the live product; explicitly label local Example/Preview content and identify the external handoff.

## Visual composition closure for console and radial UIs

Automated browser gates that pass clipping, overflow, navigation, and interaction do **not** establish that a console/carousel composition looks intentional. Treat an owner screenshot or direct visual correction as first-class evidence, not as a preference to defer until after deployment.

Before accepting a console-style candidate, run a state-aware visual review after entering the intended scene (for example, dismiss the arrival chamber before measuring `#world`). Capture real screenshots and computed geometry at desktop, tablet, and narrow mobile viewports. Inspect the screenshot for hierarchy and measure the rendered rectangles for the top bar, brand, presence capsule, route rail, rotator/card ring, side/bottom controls, central plaque, primary CTA, and fixed HUD. Record both visual findings and numeric intersections.

Required visual contracts for a console rotator:

- A one-line top console bar remains one line at desktop/tablet widths. If the route set cannot fit, use an intentional no-wrap rail with bounded horizontal reachability; do not allow accidental flex wrapping to create a second row.
- The route rail must be visually separated from the brand and local-preview presence capsule. A no-overflow result is insufficient if the rail is crowded, wrapped, or visually collides with the top corners.
- Rotate controls frame the rotator from the sides or sit clearly outside the outer card ring at desktop/tablet widths. Do not place them beneath the central hero when that makes the buttons compete with the plaque, CTA, or focal artwork.
- Mobile may use a compact bottom/side control treatment, but controls must remain thumb-reachable, focusable, and outside the card/CTA composition; never trade visual separation for tiny text or clipped focus states.
- Preserve the central district/hero as the focal point. Passing rectangle-intersection checks for only the viewport edges does not prove this hierarchy.

When the owner reports that the layout is clearly broken, stop defending an earlier acceptance result. Freeze the current candidate/deployment state, preserve the screenshot and audit, create a successor pin for the visual repair, and rerun deterministic gates plus one fresh independent review. A visual correction that changes the composition is material candidate work even when the application behavior and backend boundary are unchanged.

The reusable state-aware geometry and screenshot checklist is in `references/visual-composition-review.md`.

## Mobile Edition gate

When desktop direction is approved but the owner asks for a stronger mobile experience, preserve the desktop candidate and create a separate successor workspace. Treat 390x844 and 430x932 as first-class targets with a compact app bar, thumb-reachable navigation, safe-area/content clearance, 44px touch targets, keyboard/focus access, reduced-motion handling, usable filter/search/menu sheets, honest loading/error/empty states, and no horizontal overflow. Fixed bottom navigation must not cover the last card or action row. Keep desktop regression screenshots and interactions in the same candidate packet.

Require a structured durable result containing status `candidate_complete|blocked|needs_escalation|failed`, workspace/source reference, changed paths, route inventory, exact commands/probes and outcomes, screenshot/artifact paths, backend status/shapes, assumptions, unresolved issues, and no-external-effects statement or exact effect evidence.

Oro reads the result back and compares it to filesystem state. Missing, malformed, stale, scope-mismatched, or candidate-mismatched results fail closed.

## Skill maintenance closure

After a non-trivial Grok, candidate, deployment, or recovery session, actively capture at least one durable class-level lesson when a verified technique, boundary, or correction emerged. Prefer extending this umbrella or adding a concise `references/` file over creating a one-session skill. Do not encode unresolved failed attempts as reliable procedure; if the only new information is an unverified failure, preserve no workflow claim. A routine pass with a reusable deployment or evidence lesson should not end with no skill update.

### Advisory-opinion delegation contract

When delegating to a worker with explicit instructions that the parent review is "opinion, not proof," structure the brief so the worker cannot silently adopt the parent's conclusions:

1.  Place the advisory opinion at a named file path and require the worker to read it first.
2.  State explicitly in the brief header: "This document is an OPINION, NOT PROOF. You are authorized and expected to form your own evidence-backed conclusions, disagree with any finding if your investigation produces contrary evidence, and implement what YOU believe is correct."
3.  Require the worker's output report to contain an explicit agree/disagree table comparing its independent findings against each advisory claim, with evidence citations for every disagreement.
4.  Require the worker to produce its own artifact hashes, evidence commands, and changed-file inventory — never inherit the parent's evidence as the worker's own.
5.  The worker's candidate stands on its own evidence trail; parent reconciliation verifies artifact existence and hash match, not semantic agreement with the advisory.

This pattern prevents the worker from treating the parent review as ground truth and producing a confirmation-biased candidate. It is required whenever the owner says the review is advisory, opinion-based, or not proof.

## Pitfalls

- **Never conclude "the target method does not exist" from a failed extraction.** A modern Minecraft server jar can be a bundler wrapper holding the real classes inside a nested `META-INF/versions/<ver>/server-<ver>.jar`. A `javap` (or a `javap | grep -q`) run against the outer jar finds nothing and reports the method absent for entirely the wrong reason. Confirm the `.class` file landed on disk (`ls -la <path>`) before trusting any negative result, then re-run the test properly — a defect claim built on a failed extraction is invalid evidence and will be retracted.
- **Do not report a version/port defect in a lane you have only read statically.** Compile-green and source-present are not binding evidence. Boot the exact artifact, or label the finding unverified.
- **A repair invalidates every prior boot verification for that cell.** Re-run your own boot against the repaired artifact hash before accepting it; never carry a pre-repair readiness line forward, and never let the worker's post-repair boot log substitute for the parent's re-run.
- **Never publish while a proven defect sits in the release line.** When a pre-release push is requested but you hold evidence of an unfixed defect — especially in an already-shipped lane — surface the conflict and the options instead of pushing silently. Publishing is a separate authority from building, and "the owner said push" does not resolve which commits or version the push should carry.
- **Check the target branch/tag namespace before pushing.** A version tag may already exist and already point at the pinned base commit the new work branched from, so a naive push collides with a real release or mislabels a pre-release. Read the remote tags and the branch's ahead/behind state first, and never overwrite a historical tag.
- **Do not `git add -A` a dirty production tree to "make sure latest is on GitHub".** That instruction means the *lineage* is current, not that every uncommitted byte deserves a commit. On a live service tree the working directory typically holds three unrelated populations: in-flight source edits, generated build output that must stay out of the repo, and superseded rollback trees. A blanket add commits half-finished work as if it were a release and sweeps build artifacts into history. Separate them, then present the actual choice — push only the already-committed unpushed work, or additionally checkpoint the source edits as an explicitly labelled WIP commit — instead of deciding unilaterally.
- **Reconcile the whole ref graph, not just the branch you are on.** Before answering "is the latest on GitHub", resolve each local branch against its remote ref with `git fetch <remote> <branch>` followed by `git rev-list --left-right --count <remote>/<branch>...<branch>` (left = behind, right = ahead). A local branch can be ahead of its own remote while having **diverged from the repository's default branch**, so the tree is neither fully pushed nor mergeable, and pushing it does not make the default branch current. Report the divergence explicitly; it is a material fact the owner needs before choosing a target.
- **Resolve the local branch name to the remote it actually tracks.** A repository carrying more than one remote can have the same conceptual branch on each (an old host and a current host), so a branch name plus "origin" is not proof of which remote is authoritative. Read `git remote -v` and the explicit `ls-remote` heads for each remote before asserting where content is or is not.
- **Set a git identity in every fresh worktree before committing.** A clean checkout has no `user.email`, so the first commit fails with `unable to auto-detect email address`. Set repo-local `user.name`/`user.email` in each worktree before the commit step, not after the failure.
- Do not let “use Grok” silently transfer orchestration to Grok; Oro plans, scopes, integrates, and reports.
- **An explicit owner instruction to do the work yourself (e.g. "no Grok, do the 3D models yourself") overrides the standing Grok-first route.** Stop any Grok dispatch preparation, acknowledge in one line, and build in-house; do not re-offer Grok or fan out workers for that deliverable. For procedural Minecraft model/texture work see `minecraft-asset-candidate-workflow` -> `skill_view(name='minecraft-asset-candidate-workflow', file_path='references/geckolib-entity-variant-generation.md')`.
- Do not accept a polished homepage as a ground-up product rebuild.
- Do not copy dependencies into constrained tmpfs when persistent storage or a verified shared install is available.
- Do not treat HTTP 200, process-active state, build pass, or screenshot as proof of live user-path health.
- Do not treat worker self-report as independent verification. A worker's report can assert a specific compliance claim that its own diff disproves — "the chrome adds no sample perks" while the fallback array sits untouched in the shipped bundle. Task the verifier with re-checking the report's *compliance sentences* against the diff, not only with reviewing the code, and treat a disproved claim in the report as a finding about the report's trustworthiness for every other claim in it.
- **A repair that only removes the literal strings is not a fix.** Confirm the dishonest value is now derived from the live payload and the dishonest branch is gone rather than merely guarded behind a flag; greps prove a string is absent, not that the behavior is honest. Gate the mechanism, then obtain a fresh verifier on the repaired commit — a repair invalidates the prior verdict, and only an independent reviewer can answer whether fixing the findings broke anything that previously passed.
- Do not re-run a worker's own build and adopt its artifact hash: a rebuild in a different working tree/order yields a different `MANIFEST.MF` timestamp and therefore a different SHA-256 for identical source. The parent's post-worker rebuild supersedes the worker's hash, and every artifact-bound evidence record (runtime logs, review packets, changelog hash lines) must be re-pinned to the parent hash. Reconcile the first build with a per-entry hash comparison to confirm only manifest/timestamp bytes differ before treating the worker artifact as the same code.
- A subagent that aborts on a non-streaming API timeout can still emit `candidate_complete` with zero work committed — verify the lane's `git log`/`git status` and durable RESULT file, never the final status line.
- After `git worktree add <base>` from a dirty live tree, files deleted in the working tree but still tracked at the base commit silently reappear in the fresh worktree and re-ship in the build. `git` checks out the committed tree; `rsync`-only sources can miss the deletion if the source lacks it too. After syncing live->worktree, diff `src/pages` (or the owned tree) against live for phantom tracked deletions and remove them, and verify the final build's output routes before publishing — do not trust that a deleted route stayed deleted just because you removed it once.
- Do not expose credentials to Grok, logs, prompts, screenshots, or reports; use names/paths/structural metadata only.
- When the owner requests a specific number of parallel agents, size the fan-out to the **real seams** in the code, not the requested count, and say why in the reply. Offer the smaller number that maps to genuinely disjoint file sets (with the split named) rather than silently obeying a count that would put multiple writers on one shared path. A brief that gives three workers one query/state file produces merge conflicts and duplicated logic, which is slower than doing it once.
- **Give each parallel cell its own worktree off one pinned base — never point two writers at one tree.** When the owner asks for per-cell parallel workers on a common-code monorepo, create one `git worktree add <dir> -b feat/<cell> <pinned-base>` per cell before dispatching, and name the sibling worktrees in every brief as no-touch. Workers sharing one tree collide on the shared common module; the worktree split is what makes the parallelism real. Keep every brief and evidence path OUTSIDE the worktrees, and when cells legitimately need the same shared source tree, have each worker carry its own copy and flag the duplication in its report so the parent reconciles to one tree at merge.
- **Size the fan-out to the host, and say which resource bounds it.** Before promising an owner-requested worker count, check cores, available RAM, and free disk. Many parallel **writers** is cheap; many simultaneous **builds** is not — a Gradle/JVM build wants gigabytes of heap, so N builds on a small host OOM-kill each other mid-write and destroy in-flight work. Run writers wide and **serialize builds through a bounded queue** (2-3 concurrent), and report the resource that sets the ceiling rather than quietly running fewer workers than asked.
- Do not pass an owner's literal packaging instruction through to a code worker. "Output a .jar" is a build-time artifact, not a worker deliverable; restructure such a brief into "workers write source in isolated trees → parent merges and runs the build → parent hands over the jar", or the worker burns its run attempting packaging.
- Do not deploy merely because a candidate build passes; acceptance and effect authority are separate.
- Do not treat a Grok/Sol/Terra `PASS` verdict, clean exit, or startup sentence as proof the independent verifier actually reviewed — the model can emit a verdict from a boundary/stopped session. To confirm it ran read the verifier's own log for real tool-call output (e.g. lines from `javap`/`sha256sum`/`curl`/`unzip` it executed) plus a matching final verdict and a non-timeout exit; a verdict with no supporting tool-execution lines is unverified.
- Do not use `--mode accept-edits` or any `--mode` flag with the Grok CLI; the correct flags for single-turn non-interactive dispatch are `-p <prompt>` and `--always-approve`. Verify with `grok --help` before every new dispatch pattern because CLI flags change across versions.
- Do not run substantive Grok work with `--no-alt-screen` piped to a file redirect (`> log 2>&1`); this combination produces empty logs and immediate silent exit. Use PTY mode (`pty=true`) for multi-turn implementation work, or omit `--no-alt-screen` when redirecting output. The `--no-alt-screen` flag is only safe for single-turn marker probes.
- **`--output-format json` makes a redirected worker log 0 bytes for the worker's ENTIRE runtime**, because the CLI buffers the whole envelope and flushes only at completion. Never monitor or gate dispatch on log growth when using JSON output — a fully working run and a wedged one look identical. This is why the pre-dispatch marker probe is non-negotiable: it is the only cheap signal available before the budget is spent. Use `streaming-json` when you genuinely need incremental evidence from a long run.
- **`hermes cron create` takes a POSITIONAL schedule, and `--script` resolves under `~/.hermes/scripts/`.** There is no `--schedule` or `--command` flag; passing them fails at argument parse. Stage the script into `~/.hermes/scripts/` first, then `hermes cron create "*/10 * * * *" --name <n> --script <file>.sh --no-agent --deliver origin`. Re-run `hermes cron create --help` rather than assuming a remembered flag shape — the interface differs from other schedulers.
- **Give the blocked-route watcher its own state file and make silence the default.** A watchdog that re-emits its blocked status every tick trains the owner to ignore it, and then the one message that matters is lost. Emit on state TRANSITION only, and evaluate the completed-artifact case before spending a probe.
- **Verify a resumed session actually advanced before assuming its context carried.** `--resume <id>` combined with `--prompt-file` can exit without error and without appending a single event, leaving you believing an oriented session is continuing while the work has silently stopped. After any resume, read the session's event/entry count or the tree's commit count and confirm it moved; if it did not, start a fresh run with the correction as its opening prompt rather than re-resuming into the same no-op.
- **Create a detached worker's log directory BEFORE launching it.** `nohup cmd > logdir/log 2>&1 &` with a missing `logdir` fails the redirect, so the worker exits instantly with no visible error and no log file — the launch looks successful while nothing ran. `mkdir -p` first, then confirm the worker is actually alive and its log is non-empty before reporting it dispatched.
- **Treat "the agent is working" as unproven until it has committed.** Watching CPU, elapsed time, or file-count growth is watching activity, not progress, and it will read as healthy right up until the run ends with everything uncommitted and unreviewable. The only unambiguous progress signal is a new commit; the second is a build that still compiles. Gate your own check-ins on commits, and when a run produces a coherent compiling increment with no commit, interrupt and require it rather than waiting for the turn limit — a smaller committed increment beats a large uncommitted one every time. Do not ask an agent to commit "at the end" when the work is multi-hour; ask for a commit per item, and verify the commits exist rather than reading a completion sentence.
- **Add `--no-session` for probe runs** so verification does not leave sessions behind, and **`--cwd` on a scratch directory** so tool tests cannot edit the repo under review.
- Do not report a set of workers as dispatched until each one has been individually confirmed alive with a non-empty log. A batch launch that silently lost half its members is indistinguishable from a running batch unless you enumerate the processes.
- Prefer the CLI's real non-interactive output flag over a remembered one: `--output-format` accepts `plain|json|streaming-json|streaming-messages-json`, and `text` is rejected. Re-run `--help` when a new dispatch pattern fails at argument parse.

## Verification checklist

- [ ] Oro-owned scope/workspace pin exists, and the model id in the brief and launch command came from the live `grok models` catalog.
- [ ] A bare-`-p` marker probe returned the exact sentinel with `stopReason: end_turn` before the long worker was dispatched.
- [ ] If the route was blocked and the owner chose to hold: the brief, handoff, and probe-gated launcher are staged on disk, the route-recovery watcher is registered as a silent `--no-agent` job, and all four watcher states were tested.
- [ ] For a candidate served on a preview host, the build was required to emit assets under a directory prefix, and the host was body-verified against the catchall rather than status-checked.
- [ ] Exact Grok CLI/model route was freshly proven.
- [ ] For ported loader cells: every cell was BOOT-verified against its exact artifact hash (not just built), and every soft-required (`require = 0`) injection was bytecode-checked against the real target class.
- [ ] Merged cell branches parse as valid metadata (version catalog/JSON/YAML), contain no leftover conflict markers anywhere, and at least one cell builds from the merged tree.
- [ ] Remote tag namespace and branch ahead/behind state were read before any push; no historical tag touched.
- [ ] Every Grok prompt/continuation stays safely below the 200,000-token threshold; large context is split into bounded phases.
- [ ] Candidate workspace is persistent or has verified headroom.
- [ ] Ground-up scope changed multiple public routes/shared primitives.
- [ ] Candidate result and changed paths were read back independently.
- [ ] Any worker-owned server/watcher had a bounded lifecycle, candidate-owned port, and verified cleanup.
- [ ] Build/typecheck distinguish candidate defects from inherited failures.
- [ ] Desktop/mobile screenshots are real, readable, and candidate-bound.
- [ ] Browser route and interaction checks were rerun by Oro (`scripts/multiviewport-capture.py`), and the run was repeated on the real preview host origin so live data actually populates rather than showing only CORS-blocked empty states.
- [ ] For a fact-fenced rebuild: the verifier re-checked the worker report's own compliance sentences against the diff, and any disproved claim was treated as a finding about the whole report.
- [ ] After a repair: the dishonest branch is gone (not merely guarded), and a fresh independent verifier reviewed the repaired commit including the regression question.
- [ ] Backend probes use intended origin and are read-only.
- [ ] Acceptance, deployment, and other effects remain separately authorized.
