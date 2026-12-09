# Porting a server plugin that already has a platform-agnostic core

Use when the target is "port product X to platform Y" and the repo already contains an engine module
that compiles with no host-platform imports (check with
`grep -rn "^import <host-package>" <engine>` — the engine may still mention host names in comments
and javadoc, which is not a dependency).

## 1. Port the adapter, not the engine

- Never fork or re-shade the engine into the new platform lane. Add one lane module
  (`<platform>/`) that depends on the engine and implements the engine's existing loader SPI
  (in a Minecraft-hosted product that is typically `WorldMutator`, an event submitter, a permission/
  op-level lookup, and a data dir + executor + thread factory passed to a single `boot(...)` call).
- Write the lane's build profile beside the host lanes (`settings.gradle` profile flag) so the shared
  engine keeps one lineage and one version number.
- Reuse the host lanes' adapters as reference implementations: read the newest lane's
  bootstrap/events/world-mutator/command classes before designing the new ones.

## 2. Freeze a small SPI before dispatching anyone

Parent writes and owns `spi/` (4 small types is usually enough: engine accessors, world read/write,
identity/permissions, immutable state snapshot). Workers implement against it and **never edit it**;
if a signature is genuinely wrong they report `PREMISES=` with the real one instead of changing it.
Keep `spi/` free of host types (string/UUID/records/`byte[]`) so every cell can compile alone.

Why: a frozen SPI is what lets 4 workers write in one tree without merge conflicts, and it is the
only artifact that is cheap to correct after the fact.

## 3. Split into disjoint packages, not by feature count

The real seams in an audit/rollback port:

| Cell | Package | Mission |
|---|---|---|
| capture | `capture/` | host events → engine actions (attribution, world-id resolution, gating, idempotence) |
| world I/O | `world/` | implement the SPI read/write + the engine's mutator SPI, read-back verification, clear-to-air semantics |
| commands | `command/` | command tree, permission matrix, destructive confirmation |
| platform | `platform/` | config load, identity/permission impl, logging bridge, executors |
| bootstrap | main class (parent) | lifecycle wiring, engine boot, drain/close, contained boot failure |

The parent writes the bootstrap after the cells land — it is the integration cell and depends on
all four signatures.

## 4. Give workers a compile gate that is not Gradle

Parallel writers must never run `gradle` in a shared tree (concurrent builds fight over `build/` and
`.gradle/`). Give them a per-cell `javac` gate writing to a private output dir:
`scripts/hytale-compile-check.sh` in this skill is the working version (classpath = API jar + the
parent's prebuilt bundled jar, `--release` matching the API bytecode, source roots expanded to files).

- Build the bundled jar **before** dispatch: the gate's classpath includes it, so parent must run a
  full build first.
- Parent writes ONE verified API-reference doc into the repo
  (`docs/<lane>/API-REFERENCE.md`) before dispatch and every brief cites it —
  the concrete mechanism behind the archaeology cap. Workers read one
  parent-verified doc instead of each burning its turn budget javap-ing the
  host jar, and their `EVIDENCE` can name the doc's facts plus at most a few
  probe signatures.
- Parent re-runs every cell's gate itself after workers exit; a worker's `COMPILE_GATE=PASS` line is a
  claim, not acceptance.
- Require a durable result file per cell (`docs/<lane>/results/<cell>.md`) in a fixed
  `STATUS / CANDIDATE / EVIDENCE / PREMISES / GAPS / EFFECTS` shape, and treat `PREMISES` as
  first-class output: workers correcting a wrong brief are doing the job right.

## 5. Expect these worker failure modes

- **Turn cap reached with code written and no result file.** The source is real and may well compile;
  reconcile it (`git status`, run the cell gate yourself) and dispatch a small bounded recovery worker
  that only audits existing files and writes the result doc — never re-implement from scratch.
- **Turn cap reached with nothing written.** The opposite failure, and it targets *repair* briefs: handed a
  defect backlog that cites `file:line`, the worker treats it as a research question, spends every turn
  bytecode-reading the host jar, and exits with an unchanged tree. Its log looks busy right to the end, so
  never infer progress from it. Check `git status --short` before believing "repairs are in progress", then
  re-brief with edits-first ordering and an explicit cap on host-API archaeology — the cited lines are the
  work list, not claims to re-derive from scratch. Raw transcript of every attempt:
  `.buildlogs/workers/<tag>.json` (streaming-json) plus the `.err` sibling; provenance only, not evidence.
- **Uniform batch death.** Fan-out members launched through one mechanism fail identically within
  seconds when the route is bad. Probe the route with a one-line sentinel before the batch and check
  the model id the CLI actually reports (a catalog default can resolve to a differently-named build).
- **Silent no-op registrations.** A worker (or the scaffold) can hand back code that compiles and never
  fires — see the ECS-event warning in SKILL.md. Require the event/API path to be named in `EVIDENCE`,
  not just `javac` success.

## 6. Gate ladder to report honestly

`BUILD_VERIFIED` (jar produced) → `MANIFEST_PARSE_VERIFIED` (a real host server logs
`<Group>:<Name> from path <jar>`) → `PLUGIN_LOAD_VERIFIED` (host actually instantiates the plugin and
`setup()`/`start()` run) → behavioural gates (live mutation round-trips, permissions, rollback).
Report each one separately and never let a lower gate stand in for a higher one; record the residual
in a parent gate file next to the workers' result files.

## 7. Resuming a staggered port: reconstruct what actually landed

For "find <port> and tell me what the last changes were", git history alone misleads — the newest work in
an active port is uncommitted. Build the picture from these sources and reconcile them:

1. **Tree state, not branch names.** `git log --oneline -10`, then `git status --short` and
   `git status --porcelain --untracked-files=all`. Detached HEAD + clean log + dirty tree is the normal
   mid-port shape; the work is in the diff. List untracked *directories* too — a cell's package arrives as
   untracked files and stays invisible to `git log` until the parent commits it.
2. **Timestamps to order the work.** `stat -c '%y %n'` on each modified file plus every file under
   `docs/<lane>/results/`. Result-doc order names the last cell that landed even when several share one
   commit, and it separates "written" from "committed".
3. **Worker logs for what was attempted but not kept.** Read the tail of `.buildlogs/workers/<tag>.json`
   and its `.err` sibling: they show whether a dispatch produced repairs or only investigation. Provenance,
   never acceptance.
4. **Artifact hashes per test root.** One plugin id can sit in several `mods/` directories at different
   builds; `sha256sum` each copy and the `build/libs` jar, and state which build each test server actually
   loaded. A boot log proves only the jar that was in *that* root.
5. **Open verdicts stay open.** An earlier `NOT_READY` report governs until its items are shown fixed in
   the current tree — re-check one or two cited items in source before repeating or retiring the verdict,
   and report unresolved blockers as unresolved.

Report resolved paths, newest commit, what is uncommitted, and the gate state. Never a narrative of the
search.
