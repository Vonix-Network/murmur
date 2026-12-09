# Ultracode Dispatch Template — Pre-Loaded Surgical Fan-Out

This is the concrete template for the "ultracode" pattern documented in SKILL.md.
Use it when the user invokes `$ultracode` / "fan out" / "use a fleet" / asks for
Claude-Code-ultracode-shaped parallel work.

## Pre-dispatch checklist (main thread)

Before writing a single `delegate_task` call, the parent does ALL of these:

1. **Gap matrix / partition done.** You know exactly what each subagent will own.
2. **Reference cell exists and is committed.** One canonical implementation lives
   on disk that the fleet ports from. Without this, every subagent re-invents
   the same diff and they drift.
3. **Reference files staged at a known read-only path.** Copy the reference cell's
   files to `/tmp/wave2-ref-<file>.<ext>` so subagents can `read_file` them as
   immutable sources of truth. This isolates them from your in-flight edits.
4. **Per-subagent surgical context written.** Not "explore and figure it out" —
   "your file is X, mechanical replacement is Y → Z, API drift is documented as Q."
5. **Hard verification gate named.** Every dispatch ends with a deterministic
   pass/fail check (`gradle compileJava` must show BUILD SUCCESSFUL, test count
   must equal N, smoke endpoint must return 200).
6. **Commit message pre-written.** Subagents commit with the message you supplied,
   verbatim. Don't let them invent commit messages.

## Per-subagent context shape (the actual template)

Paste this structure for every dispatch in the wave. Fill in the bracketed bits.

```
[REPOSITORY + ENVIRONMENT BLOCK]
Repo: /root/DEV/<project> on branch <branch-name>
Toolchain: <Java 17 / Node 20 / Rust 1.81 / whatever> at <path>
Env: <JAVA_HOME=... / source venv / set $RUSTUP_HOME>

[REFERENCE FILES BLOCK]
REFERENCE FILES (READ-ONLY, your source of truth):
  - /tmp/<wave>-ref-<file1> (<N lines>) — <what it is>
  - /tmp/<wave>-ref-<file2> (<N lines>) — <what it is>

[ASSIGNMENT BLOCK]
YOUR CELL: <cell-name>
  Package: <fully.qualified.package>
  Existing file to REPLACE: <path>
  New file to CREATE: <path>

[OWNERSHIP BLOCK — pitfall #7 / #9 prevention]
FILES YOU OWN (only these):
  - <path1>
  - <path2>

DO NOT TOUCH:
  - <sister cell paths>
  - <build.gradle / Cargo.toml / package.json — parent owns versioning>
  - <reference files at /tmp — read-only>
  - <central registry files — parent wires those between waves>

[SURGICAL TASK BLOCK — deterministic instructions]
1. read_file the reference files in full.
2. read_file the existing target file (to understand local API surface).
3. write_file the target files as ports of the reference, adjusting ONLY for:
   - [mechanical replacement 1: e.g. package v1_20_1 → v1_18_2]
   - [API drift item 1: e.g. ServerPlayer.level is FIELD in 1.18.2, not method]
   - [API drift item 2: e.g. ResourceLocation constructor deprecated in 1.21.1 →
     use ResourceLocation.fromNamespaceAndPath(ns, path)]

KNOWN API DRIFT (research this on main thread BEFORE dispatch, paste here):
  - <signature 1 changed between version X and version Y>
  - <deprecation in newer version>
  - <import path moved>

DO NOT change LOGIC. If a logic change is required to compile, STOP and report —
do not push a divergent workaround.

[VERIFICATION GATE]
END-STATE VERIFICATION (you must hit this before reporting done):
  cd <repo> && <env-setup> && <build-command> 2>&1 | tail -20
  Expected output: BUILD SUCCESSFUL (or equivalent green signal).

IF compile fails: fix the specific drift error documented above. If it requires
deviating from the reference's logic, STOP and report.

[COMMIT BLOCK]
COMMIT:
  git add <paths-you-own>
  git commit -m '<pre-written message — copy verbatim>'
  DO NOT push.

[REPORT BLOCK]
REPORT (terse): compile result, commit SHA, any API drift fixes beyond what
was documented above. NO summary, NO retrospective — just the facts.
```

## Real worked example (VonixGuardian Wave 2, 2026-06-30)

The CoreProtect 1:1 port had a reference cell at mc-1.20.1/forge. Seven sister
cells (mc-1.18.2/{forge,fabric}, mc-1.19.2/{forge,fabric}, mc-1.20.1/fabric,
mc-1.21.1/{neoforge,fabric}) needed the same surface ported. Dispatched all 7
in parallel using this template. Each dispatch was ~80 lines of context.

Key per-cell API drift docs the parent researched and pre-loaded:

- **mc-1.18.2 / mc-1.19.2**: `ServerPlayer.level` is a public FIELD, not a
  method. Reference uses `p.level()` (1.20.1 method); ports must use `p.level`.
- **mc-1.21.1**: `new ResourceLocation(ns, path)` is deprecated. If compile
  fails on it, switch to `ResourceLocation.fromNamespaceAndPath(ns, path)`.
- **Fabric loom 1.7.4 + Gradle 8.14**: known pre-existing incompatibility on
  `org.gradle.api.problems.Problems.forNamespace`. Tell subagent: "if you hit
  this, it's not your fault — report and stop, don't try to fix gradle plugin
  compat."
- **Sister-cell `common/` packages**: in some setups (this one), `common/` is
  literally shared between the forge and fabric sub-modules of the same MC
  version. Tell each fabric subagent to diff against the forge sibling first;
  if identical, skip the port and just verify.

## Anti-patterns this template prevents

- **"Explore and figure out how to add X"** — burns the entire subagent budget
  on rediscovery the parent already did. (Pitfall #2.)
- **Multiple subagents writing the same shared registry / enum / interface** —
  pitfall #7 / #7a / #9. The `DO NOT TOUCH` block forbids it; the parent wires
  between waves.
- **Subagent claims "all green" while tests fail under different invocation** —
  pitfall #4c. The `VERIFICATION GATE` forces the exact command the parent will
  re-run on the main thread, so any divergence is visible immediately.
- **Drift from reference under "Mojang API mismatch" cover** — bounded by the
  KNOWN API DRIFT list. Anything not in that list = STOP and report, not
  silently change logic.

## What the parent does between Wave 1 and Wave 2

In the same VonixGuardian session, when Wave 1 returned the parent had to:

1. Re-verify the "2 failing tests" the Task 1 subagent reported — they actually
   passed under the right build profile. Pitfall #4c live demonstration.
2. Flip `/co`-primary to `/vg`-primary (a per-user-preference correction the
   parent had to apply BEFORE freezing the reference cell, otherwise all 7
   Wave 2 ports would have shipped the wrong root command).
3. `cp` the corrected reference cell to `/tmp/wave2-ref-*.java` so the seven
   Wave 2 subagents see the post-correction version, not the in-flight version.
4. THEN dispatch the wave.

The 3-minute Wave-1-to-Wave-2 main-thread step (verify, correct, freeze
reference, copy to /tmp) is what makes the 7-way parallel dispatch work.
Skipping it means all 7 subagents ship the wrong thing in parallel.

## When NOT to use this template

- The work is genuinely heterogeneous (no reference cell exists, each subagent
  needs to design something different). Use the adversarial-verification or
  tournament-selection patterns from SKILL.md instead.
- The fleet is <3 subagents. The overhead of writing this template per
  subagent exceeds the throughput gain. Just write the diff yourself.
- The verification gate is fuzzy (no deterministic pass/fail). Without that,
  you can't trust subagent self-reports — and you'll re-do half the work
  yourself anyway.
