# "Did we build X?" status-check procedure

When the owner asks whether a build, port, or feature is complete:

## Wave sequencing: never dispatch a consumer before its dependency lands

Before fanning out parallel workers on a multi-crate build, draw the real
dependency graph and dispatch in topological order. A worker whose brief names a
sibling API that does not exist yet will — correctly — refuse.

- **Symptom:** a worker returns `status: blocked` with `changed_paths: []` minutes
after dispatch, and its report lists every missing symbol. That is the negative-result
contract working. Treat it as a sequencing defect in YOUR dispatch, not a worker failure,
and do not re-run the same brief unchanged.
- **Evidence to capture:** the worker's premise-correction list is a free audit of your
own brief. Read it before rewriting anything; it usually names the exact symbols and the
exact base commit where they are absent.
- **Fix:** land the dependency (or merge it into the consumer's worktree base), confirm
the symbols exist with a real `grep` on the consumer's own tree, then dispatch a successor
brief whose Step 0 is a premise check that must pass before any edit.
- **Corollary for briefs:** when a brief says "sibling crate X is landed and building",
verify that against the consumer's base commit — not against your integration branch.
A worktree created before a merge does NOT contain the merge.

Do not build the missing piece inside the consumer crate as a workaround; that
duplicates the sibling's job and produces two divergent implementations.

## Procedure

1. **Find the source tree** — search common locations:
   - `~/DEV/` for Vonix projects
   - `git log --oneline` for commit history
   - README for declared phase/completeness status

2. **Distinguish "exists" from "finished"** — read the README/phase docs and last commit date:
   - Look for explicit "not yet parity", "minimal slice", "vertical slice", "Phase 0"
   - Count source files and lines to estimate completeness
   - Check for stalled work (last commit >7 days ago on active project)

3. **Report honestly with sections**:
   - **What exists** — structure, file count, last commit date
   - **What's missing** — explicitly list gaps (README's "not yet" section, missing integrations, external calls not wired)
   - **Bottom line** — percentage estimate or phase number, build status if testable

4. **For Rust ports specifically**:
   - Count crates: a 6-crate workspace is a scaffold, not parity. Look for an echo/test provider standing in for the real transport, and for declared-but-unwired modules.
   - Try the real gate — `cargo test --workspace` — and report what it actually returns. **Distinguish "no toolchain on this host" from "the code does not compile":** the first is an environment gap you can often close (see below), the second is a quality finding. Never infer code quality from a missing toolchain, and never report a build verdict you did not execute.
   - Read `.cargo/config.toml` and `rust-toolchain.toml` before building. A repo migrated off a Linux host commonly carries a `target-dir` and `linker` pointing at `/home/<user>/...` paths that cannot work on Windows; a stale `target-dir` makes even a successful build write somewhere unexpected.

## Finishing a stalled port (status check → build gate)

A "did we finish X" answer is the start of the work, not the end of it — expect the owner to say "finish it". Do the cheap enabling steps before reporting, so the report is a plan with a working build behind it:

1. **Resolve the environment gate first, because it blocks every later judgement.**
   On Windows, `cargo` may be absent, or present but unusable. Two distinct failures look alike and need different fixes:
   - *No `cargo` at all* → `winget install --id Rustlang.Rustup` (adds `%USERPROFILE%\.cargo\bin`; the current shell needs `export PATH="$HOME/.cargo/bin:$PATH"` before `cargo` resolves).
   - *`cargo` runs but every link step fails* → this is a **missing linker, not broken code**. On a host with no Visual Studio Build Tools and no Windows SDK, the Rust MSVC toolchain has no `link.exe`; worse, under git-bash a bare `link` resolves to `/usr/bin/link`, the MSYS `link` utility, which fails with `link: extra operand '<something>.o'`. Do not chase MSVC installs.
2. **Switch the toolchain to the self-contained GNU target instead**, which needs no SDK and no admin-elevated install:
   ```bash
   rustup toolchain install 1.99.1-x86_64-pc-windows-gnu --profile minimal
   rustup component add rustfmt clippy --toolchain 1.99.1-x86_64-pc-windows-gnu
   ```
   A repo with `rust-toolchain.toml` carries `channel = "<version>"`, which overrides `rustup default` — edit that file to `channel = "<version>-x86_64-pc-windows-gnu"` so the pin itself selects the working toolchain. Also delete any migrated `linker = "/home/..."` override from `.cargo/config.toml`; a stale linker flag defeats the new toolchain silently.
3. **Supply the GNU linker itself:** `winget install --id BrechtSanders.WinLibs.POSIX.UCRT` (a UCRT MinGW-w64 build). It installs under `%LOCALAPPDATA%\Microsoft\WinGet\Packages\`; find the `mingw64/bin` directory under that package dir and prepend it to `PATH` for every cargo invocation. Record the PATH prefix in the brief so workers run the same command.
4. **Only then report the build status** — with the exact command and its real result, and with the toolchain/PATH recipe included so the answer is actionable.

### Report a gate ladder, never a boolean

Compiling and executing are different gates, and a host can pass the first while refusing the second. Run them in this order and report which level each one reached:

```bash
cargo build --workspace                          # compiles
cargo check --workspace --all-targets            # typechecks test code, executes nothing
cargo test  --workspace --no-run                 # compiles AND links every test binary
cargo clippy --workspace --all-targets -- -D warnings
cargo test  --workspace                          # the only gate that proves behavior
```

The first four prove the code compiles and links — including every test — and they succeed on hosts whose security policy refuses to launch freshly built binaries, where only the last one fails. `--no-run` is the key flag: it does the full build of the test harness without executing it, so a host-policy block does not mask a real compile error.

If execute-level tests are refused, that is a **host policy owned by the operator** — do not chase Defender exclusions, registry edits, or signing workarounds, and do not treat it as a code defect. Report the four compile-level gates with their real output, name the execute gate as an explicitly unavailable residual, and state where it must be run instead (a Linux host or container, where the policy does not apply). Sweep per crate rather than assuming a whole-workspace verdict: the refusal is reproducible per binary but not uniform, so some crates' tests run while others are blocked, and "all tests pass" off a partial sweep overstates the evidence.

**Never report a green compile as "tests pass".** They are different claims, and the owner reads the difference.

**This is an environment fix, not a code verdict.** Do not fold it into a completeness judgement: a port that now compiles and passes its tests has proven exactly that, and still needs its missing features enumerated honestly.

## Answer format

```
# <Project name> — <verdict>

## What exists

- <structure>
- <file count> source files
- Last commit: <date>

## What's missing

- <explicit gaps from README>
- <missing integrations>

## Build status

<test result or blocker>

**Bottom line:** <phase/percentage/verdict>
```

## Pitfalls

- **Don't claim 1:1 parity without reading the README** — a project may say "clean-room Rust implementation candidate" and "minimal vertical slice" in the same file.
- **Stalled ≠ abandoned** — if the last commit is recent but the work is incomplete, say "in progress"; if it's weeks old, say "stalled".
- **Build failures are environment, not quality** — if Rust isn't installed on Windows, report the blocker; don't infer code quality from compile failure.
- **"Exists" is not "finished"** — a 5k-line scaffold with 6 crates and a test provider is ~10% done, not 90%.
