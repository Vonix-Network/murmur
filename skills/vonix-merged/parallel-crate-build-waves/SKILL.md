---
name: parallel-crate-build-waves
description: Fan out parallel workers across a Rust workspace.
license: MIT
author: Venix Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/parallel-crate-build-waves sha256:9bc241ea43582325; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Parallel crate build waves (Rust workspace)

## When to Use

- A Rust workspace needs several new crates built out at once by external CLI
  workers (Grok/Codex/Claude), and you are the orchestrator.
- You are porting or rebuilding a multi-crate system and want real parallelism
  without merge chaos.
- A single-crate task, or work with no shared interfaces, does not need this —
  use a single worker.

## The shape

**Freeze → isolate → dispatch → gate → merge.** Each phase is separately
verifiable. Never skip the gate because a worker self-reported success.

### 1. Freeze the interfaces before dispatching anyone

The single highest-leverage step. Write the trait definitions and struct shapes
that ALL workers will code against, commit them, and put that commit in every
brief. Then the workers' crates compile together instead of drifting.

- Put the frozen skeleton in the crates themselves, not a doc. A brief that
  describes a trait in prose invites each worker to invent its own variant.
- Verify the skeleton **compiles** before dispatch. A broken shared contract
  wastes the entire wave.
- Keep the frozen signatures listed verbatim in each brief under a heading like
  `Frozen interface — do NOT change these signatures`.
- Let workers ADD public items; forbid CHANGING or REMOVING the frozen ones.

### 2. One `git worktree` per worker, off one pinned base

```bash
BASE=$(git rev-parse HEAD)
git worktree add <dir> -b wave/<name> "$BASE"
```

Then preflight it before dispatch — `scripts/preflight-worktree.sh <dir> <crate>`
checks the toolchain override, the resolved host triple, a real link smoke test, a
clean tree, and whether a worker is already live in that tree. It exits non-zero
and refuses the dispatch on failure.

Keep every brief, log, and result file OUTSIDE the worktrees.

**Trap:** a worktree created BEFORE a merge does not contain that merge. When a
consumer crate needs a sibling that another worker just landed, reset the branch
to the new base, or dispatch a successor brief — do not assume the consumer can
see it.

**Trap:** deleting a worktree directory by hand leaves stale admin entries.
Always `git worktree prune` after a manual `rm -rf`, and reuse the branch with
`git worktree add <dir> <existing-branch>` rather than re-creating it.

### 3. Dispatch with a per-crate ownership boundary

Every brief must name:

- the exact workspace path and base commit;
- the files/crates it OWNS;
- the files/crates it must NOT touch (siblings, root `Cargo.toml`, `Cargo.lock`,
  `rust-toolchain.toml`, `.cargo/**`);
- the exact build command with `-p <crate>` so it never rebuilds or reformats a
  sibling another worker is editing;
- a durable JSON result path and schema;
- the instruction: **if a premise does not match the real code, STOP and report**
  rather than working around it.

### 4. Parent-owned gates, on a frozen candidate

After a worker stops, pin its revision and run YOUR OWN gates:

```bash
cargo test   -p <crate>                  # on a FRESH target dir where possible
cargo fmt    -p <crate> -- --check
cargo clippy -p <crate> --all-targets --no-deps -- -D warnings
```

- **Rebuild into a fresh target dir** so you are not inheriting the worker's
  build cache or its workarounds. If a platform policy blocks execution there,
  say so and rerun where it does run.
- **Small mechanical lint/fmt fixes are parent work.** Fix them directly with
  `cargo fmt -p <crate>` and `cargo clippy --fix`, then RE-RUN the tests — a
  repair invalidates the prior green result until re-proven.
- **Never suppress a lint to make a gate pass.** Convert the code (e.g. a
  many-argument helper becomes a small struct) and re-run the tests.
- A worker's `candidate_complete` is a claim. The parent's re-run is the evidence.
- **`cargo test` passing is not proof the new code is in the build.** A worker can
  write 1,000 lines into files that are never declared (`mod x;` missing from
  `lib.rs`) or into a crate that is not a workspace member. The suite stays green
  because it is running the OLD code. Before trusting a green run, prove the new
  code is reachable: `grep -c 'todo!'` in the worker's own file must be 0, and
  `cargo test -p <crate> <module>::` must execute a non-zero number of tests.
- **`#![deny(clippy::unwrap_used)]` at crate level also applies to `#[cfg(test)]`.**
  Test assertions legitimately use `unwrap`/`unwrap_err` — a panic IS the failure
  signal there. Put `#[allow(clippy::unwrap_used, clippy::expect_used)]` on the
  `mod tests` block, not on the crate. Never delete the crate-level deny.

### 5. Merge, then re-gate the whole workspace

```bash
git merge --no-ff wave/<name> -m "merge: <what>"
cargo build --workspace && cargo test --workspace
```

A crate that passed alone can still break the workspace after merging. Only the
post-merge workspace gate is the integration result.

## Dependency ordering (get this right the first time)

Draw the dependency graph before dispatching. A worker whose brief names a
sibling API that does not exist yet will refuse — and that refusal is correct
behaviour, not a worker failure.

Order: leaf contracts → transport/provider/tools → agent loop → server/CLI.
Anything that consumes a loop dispatches only AFTER that loop has landed and been
merged into the consumer's base.

## Result schema to require from every worker

```json
{
  "status": "candidate_complete|blocked|needs_escalation|failed",
  "base_commit": "...",
  "changed_paths": ["..."],
  "tests": { "command": "...", "passed": 0, "failed": 0, "ran": true, "evidence": "exact output" },
  "build": { "command": "...", "result": "pass|fail", "evidence": "exact output" },
  "premise_corrections": ["..."],
  "assumptions": ["..."],
  "unresolved": ["..."],
  "effects_performed": "NOT_PERFORMED"
}
```

`premise_corrections` is the highest-value field: it audits YOUR brief for free.
Read it before writing any successor brief.

## Pitfalls

- **Orphaned cargo builds from earlier attempts silently starve the one you are waiting on.** Each dispatch to a fresh `CARGO_TARGET_DIR` starts a new cargo process; a few abandoned retries leave four or more competing for the same cores and the current build crawls at a fraction of its speed while looking "stuck". Before diagnosing a slow build, enumerate them and kill everything that is not the build you actually want:

  ```bash
  ps aux | grep '[c]argo build' | awk '{print $2, $12, $13}'
  for p in $(ps aux | grep '[c]argo build' | awk '{print $2}'); do
    tr '\0' ' ' < /proc/$p/cmdline | grep -q '<the-target-dir-you-want>' || kill -TERM $p
  done
  ```

  Identify which target dir each PID owns via `/proc/<pid>/cmdline`; the PID from a background launch is usually the `bash -lic` wrapper, so the wrapper matching the target dir does NOT mean its cargo child is the right one.
- **Poll a long build with a progress counter, never a fixed sleep.** A blanket `sleep 300` followed by "still building" is both slow to react and reads to the owner as a stall. Check a monotonic artifact instead — dep rlibs climbing, then the phase change — and report the delta:

  ```bash
  T=$CARGO_TARGET_DIR/release
  find "$T/deps" -name '*.rlib' | wc -l        # climbs through the dependency phase
  ps aux | grep -c '[r]ustc'                   # >0 = compiling, 0 + no binary = linking
  ```

  Expect roughly 5 minutes of dependency compilation for a large workspace crate and a further multi-minute final link for the binary — the link step is where rustc count drops to a handful and the rlib count flattens. Sampling every 20–30s and quoting the counter answer "is it progressing" directly; a flat counter with live `rustc` means a genuinely different problem.
- **A background build that reports "still building" may have been killed by an earlier cleanup.** Re-check that the process for the target dir you want still exists before waiting on it again — a stale PID in an earlier `ps` line is not the current build.
- **Adding one field to a widely-constructed struct breaks every hand-built literal, and the compiler reports them ONE PER BUILD.** A field added to a config or agent struct cost three full build cycles because each `error[E0063]: missing field` names a single site. Before adding the field, enumerate every construction site in the whole workspace — not just the crate you are editing — and patch them in one pass:

  ```bash
  grep -rn 'StructName {' --include='*.rs' crates/ | grep -v 'pub struct'
  grep -rn 'StructName::new\|StructName {' --include='*.rs' crates/ | grep -v test
  ```

  Two traps in the fix. First, a regex that inserts before each matching `}` also matches **call sites** like `StructName::from_env()` and injects field initialisers into the following function body, producing syntax errors a rebuild later. Match real literals by brace balance from the opening line, and verify the count equals the grep count. Second, give every new field a backwards-compatible default (empty string, `None`, an `Unmetered` variant) so no existing deployment changes behaviour — then state that explicitly in the summary, because "new required field" and "new optional field" are very different claims to a reviewer.
- **A `Vec`/`HashMap` in a store struct does not prove the data is lost on restart.** Check for a journal and a restore call on the boot path first; a cache layered over a durable append-only log is structurally identical to an in-memory one. Read the constructor and the recovery function before writing "in-memory, so it resets".
- **A rustc panic inside its own internals is not your code.** A SIGABRT or panic with a backtrace through `rustc_middle::dep_graph`, `try_mark_green`, or `process_didn't_exit_successfully` on a `--emit=link` step is a corrupt incremental cache, not a type error. Clear it and rebuild non-incrementally before touching a single source file:

  ```bash
  rm -rf "$CARGO_TARGET_DIR/debug/incremental"
  CARGO_INCREMENTAL=0 cargo build --offline -p <crate>
  ```

  Chasing this as a code defect wastes a long build cycle, and the error text is convincing enough that it feels like one.
- **Two workers in the same crate both edit `lib.rs` and conflict.** Freezing the
  interfaces reduces this but does not remove it: each worker still adds its own
  `mod` line and its own `pub use` block. Resolve by taking the UNION of both
  sides, then check for a duplicated declaration — a naive union can leave both
  `mod atomic;` and `pub mod atomic;`, which fails with `the name is defined
  multiple times`. Also re-read the merged doc comment: a unioned `//!` block
  typically ends up with two conflicting numbered lists. After resolving, run
  `cargo test -p <crate>` and confirm the test count equals the sum of both
  branches' counts — a lower number means a module was silently dropped.
- **A blocked worker with zero changed paths is often your sequencing bug.** Read
  its premise-correction list before re-dispatching the same brief unchanged.
- **Do not let a consumer build the missing sibling itself as a workaround.**
  That produces two divergent implementations of the same component.
- **`cargo build` passing is not `cargo test` running.** Report both separately,
  especially on a host with an execution policy that blocks fresh binaries.
- **A worker may build into the main repo's target dir to dodge an execution
  policy.** That is a legitimate workaround, but the parent must record which
  target dir produced the evidence.
- **Adding crate dependencies changes root `Cargo.lock`.** A worker forbidden
  from touching it will report the blocked `--locked` build. Treat the lockfile
  dependency-list update as a parent decision, verify no versions changed, and
  commit it yourself.
- **Pin the toolchain host-neutrally** in `rust-toolchain.toml`
  (`channel = "1.99.1"`, not a full target triple) so the same checkout builds on
  both Windows and Linux; use `rustup override set` for per-host differences.
- **A host-neutral pin means every worktree needs its own `rustup override`.**
  Overrides are per-checkout machine state — a worktree inherits nothing from the
  main tree. Without one, `channel = "1.99.1"` resolves to MSVC on a host with no
  MSVC linker and the build dies in `link.exe` (`icu_normalizer_data` / `zmij`
  build-script errors). That reads like broken code; a worker will burn its whole
  budget on it and exit 1 with zero edits. Run
  `harness/preflight-worktree.sh <path>` before every dispatch — it checks the
  override, the resolved host triple, a link smoke test, and a clean tree, and
  refuses the dispatch on failure.
- **Normalise paths when comparing against `rustup override list`.** rustup prints
  `C:\Users\...` while MSYS passes `/c/Users/...`; a naive `grep -F` reports FAIL
  on a correctly-configured tree and sends you chasing a phantom.
- **Never `git reset --hard` or `git clean` a worktree while a worker may still be
  live in it.** Check for the worker process first (`ps aux | grep <cli>`); a reset
  mid-write silently discards its work and the worker exits 1 looking like a code
  failure. Kill the process, then reset.
- **A new crate that declares its own `[workspace]` table breaks the parent
  workspace** with `multiple workspace roots found`. Workers add it so they can
  build standalone before registration. Remove the table and switch its
  dependencies to `workspace = true` as part of merging the crate in.

## Verification checklist

- [ ] Frozen interfaces committed and compiling before dispatch
- [ ] One worktree per worker off ONE pinned base
- [ ] Each brief owns a disjoint file set and names no-touch paths
- [ ] Dependency order respected (no consumer dispatched before its dependency)
- [ ] Parent re-ran build + tests + fmt + clippy on each frozen candidate
- [ ] Lint/format repairs done in code, not suppressed, and tests re-run after
- [ ] Post-merge workspace gate run and reported separately
- [ ] Every candidate pushed and the remote ref read back
- [ ] Zero `todo!()` left in every crate (`grep -rn 'todo!' crates/`)
- [ ] Every new module declared in its crate's `lib.rs` and every new crate in
      root `[workspace] members` — green tests on unwired code are meaningless
- [ ] `cargo build --release` succeeds and the binary is smoke-tested, not just
      the debug build
