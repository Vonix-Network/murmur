# Porting a C/C++ codebase to Rust, oracle-first

Use when the directive is "port this whole codebase 1:1 to Rust, preserving behaviour, optimising only where measured", or any large wave where an authoritative C implementation must stay the reference while Rust replaces it incrementally.

## The non-negotiables

- **The C source is the oracle, and it stays in the tree until a deletion gate closes.** Rust compiling is not a port. A crate that models a primitive and has never been called by a production path is a candidate, not a replacement. Delete the C only after: complete replacement, migrated callers, differential and failure-path parity, a real application/user path, the platform matrix, and exact-candidate review all pass. Upstream availability is never a reason to delete.
- **Only behaviour-preserving optimisation, and only with measurements.** Any change that alters save bytes, frame output, input timing, or on-disk format is out of bounds until parity is proven; an optimisation lands with before/after numbers on the same workload.
- **Never add assets.** ROMs, disc images, extracted textures, and real save files are user-supplied at test time or synthesized in code. A worker that writes a fixture from a real commercial asset has contaminated the repo.

## Layout

One crate per oracle subsystem, each declaring its non-goals in the crate doc. A crate that claims no gaps is either complete or lying; require an explicit gap list (`CoreGap`, a `NOT_IMPLEMENTED` section) and treat a shrinking gap list as the real progress signal.

## Writing a lane brief for an oracle port

State, in this order:

1. The exact oracle files and their line counts, and the instruction to read them fully before writing.
2. The behaviour to port, enumerated by the C symbol names — not by prose description. `pc_save_scan_gci_dir`, `mCD_save_data_aram_to_main`, `ppuCycle`, `ppuSetDotType`. A symbol list is what lets the worker find the code and lets you audit the result.
3. The design rules: typed errors instead of panics, no `unwrap` on untrusted input, filesystem behind a narrow trait or injected paths so tests build synthetic trees, `#![forbid(unsafe_code)]`, existing public API extended not broken, upstream attribution and per-file licence headers preserved.
4. A mandatory **mutation check** per claimed behaviour, with the failing assertion reported.
5. An explicit `NOT_PORTED` section in the handoff naming the C symbol that remains the oracle.
6. The prohibition list: no push, no deploy, no C/C++ edits or deletions, no assets, no credentials.

Require the handoff to name what the tests cannot reach. A port lane's most useful output is the gap list, not the test count.

## Parent-side integration for a port lane

Workers cannot commit into a linked worktree whose git metadata is read-only, and a worker's commit objects live only in its own object store, so `git cat-file` in the canonical repo fails with `not a valid object name`. Do not try to cherry-pick. Export a patch under an isolated index:

```bash
GIT_INDEX_FILE=$SCRATCH/$lane.index git -C $WT read-tree $BASE
GIT_INDEX_FILE=$SCRATCH/$lane.index git -C $WT add -A -- $ALLOWED_ROOTS
GIT_INDEX_FILE=$SCRATCH/$lane.index git -C $WT diff --cached --binary --full-index $BASE -- $ALLOWED_ROOTS > $SCRATCH/$lane.patch
```

Keep the index file outside the worktree (an in-tree `GIT_INDEX_FILE` fails with a hard error). Then in canonical: `git apply --check` → `git apply --index` → `git diff --cached --check` → run gates on the staged tree → commit.

Before exporting, scan the lane worktree for generated artifacts the brief forbade — `rust/target`, a nested `Cargo.lock`, `*.orig`, `*.rej`, ROM/save fixtures — and delete only those proven newly generated.

## Verifying a port candidate

- Gate the exact staged tree, not the worktree: `cargo fmt --check`, `cargo test --locked --workspace --all-targets`, `cargo clippy -- -D warnings`, `RUSTDOCFLAGS='-D warnings' cargo doc --workspace`, plus the repo's own oracle harnesses (bswap parity, arena parity, FFI check-count harness).
- **Make lease and clock tests derive their wait from the contract window, not a tiny absolute sleep.** Use a deliberately sufficient lease (for example, a one-second fixture window) and wait `lease + a small margin`, then run the test repeatedly with default workspace threading. A short fixed delay can expire during filesystem setup or parallel load and turn a correct test into a false red; switching the acceptance gate to serial threading hides the timing defect instead of making the fixture robust.
- **A successful filtered test command that ran zero tests is not evidence.** `--exact` requires the fully qualified test name and can silently filter everything; inspect the `running N tests`/`N passed` lines, then rerun with the correct filter or without `--exact` before recording a verdict. Never let `exit 0` from a zero-test invocation satisfy a mutation or parity gate.

- **Independently reproduce the worker's mutation claims.** Do not accept "mutation reached the target and the test failed" from the handoff. Re-run each mutation in a disposable copy and require a named failing assertion. Expect a fraction of them to be inert — a mutation that silently declines to apply (anchor mismatch) or that still computes the original value — and report those as unproven rather than banked.
- Re-derive the counts: Rust files and lines from `git ls-files` excluding `Cargo.lock`, per-crate test totals parsed by pairing each `test result:` with its `Running …` line, and the remaining C/C++ file and line count. Update the port docs (measurements, per-crate test counts, gap lists, phase table) in the same commit as the code, then re-scan the docs for stale figures before committing.

## Porting literal data tables (generated Rust from C initializers)

A large share of a decomp repo's "files" are not code — they are literal initializer tables. They port cheaply and safely *once you filter the scope honestly*, and they are the easiest place to build a parity gate that looks rigorous and proves nothing.

### Scope first: payload includes decide whether a file is portable at all

```bash
grep -rl '#include "assets/' src/data/<family> --include='*.c' | wc -l   # payload NOT in tree
find src/data/<family> -name '*.c' | wc -l                              # apparent scope
```

A file shaped `u8 NAME[] = { #include "assets/NAME.inc" };` has **no byte payload in the tree** — the `.inc` is generated from the disc at build time. It cannot be literal-parity ported; the most you can honestly emit is a zero-initialised object of the declared size. Measured on one family: of ~3,100 "data-only" files, 2,540 were payload includes, so the real text-portable scope was about one sixth of the apparent file count. **Report total / payload-include / literal before promising a wave size** — a file count quoted without that split overstates the work by an order of magnitude and then expires every lane you size from it.

Under `#ifdef TARGET_PC` such a file gives you the declaration and the length (`u8 NAME[0x6000];`) — emit exactly that, and record `payload_in_tree = false` in the manifest so zeros are never mistaken for recovered assets.

### Enum names, not integers

C data tables spell `mAc_PROFILE_PLAYER`, not `0`. An independent reader that collects "integer tokens" therefore sees **zero** tokens, and a `count > 0` assertion on an empty vector is vacuous. Resolve names by evaluating the positional enum out of the header text (honour any explicit `= value`), and assert a non-zero token count so the vacuity is caught rather than banked.

**Do not try to compile a constants dumper against the repo's own headers.** Decomp headers commonly shadow host libc (`conflicting types for fpos_t / wchar_t / FILE`) and carry ABI static asserts (`N64Mtx must remain 64 bytes`), so a host TU that includes `m_scene.h` fails for reasons unrelated to your work. Parse the enum blocks out of the header source instead, and record the header path next to the values in the manifest.

### A count comparison is not a parity gate

Observed failure: a generated table was tampered with and the parity gate **passed**, because it compared only counts and symbol presence. Counting rows and values proves the shape; it says nothing about the bytes. The gate must compare **value vectors element by element** and print the first differing index with both values, plus totals.

**Then prove the gate can fail, before you believe its green.** Tamper one emitted value → require a failing assertion naming the differing index → restore → require green. Re-run that control on the *final formatted* tree, not the scratch one: formatting and generator fixes land after the first green, and a gate re-verified only against the pre-format bytes is unproven for what you actually ship.

### Text-scanning C initializers

- **Split on commas at brace AND paren depth zero.** Macro entries such as `mSc_DATA_SOUND(0, 0)` carry commas inside parentheses; brace-only splitting tears them apart and yields a confusing "unsupported entry" abort on a construct you do handle.
- **Track brace depth to find the end of an initializer.** Stopping at the first line that begins with `}` truncates every multi-row table at row one, so the gate compares one row and passes. Terminate on `};` (or depth < 0), not on a depth-0 `},`.
- **Strip comments before scanning, but keep the reader structurally independent of the generator.** A shared parser cannot catch a generator defect: it will reproduce it. Two different implementations (regex/AST-ish vs line-scanner) disagreeing is the evidence.

### Generated code versus `cargo fmt --check`

If the emitter's layout differs from rustfmt, `cargo fmt --check` is permanently red and the generator's own `--check` (staleness) goes stale the moment anyone runs `cargo fmt`. Pick one and state it in the generator docstring: put `#[rustfmt::skip]` on the `#[path = "..."] mod` include that pulls in the generated file, or emit rustfmt-shaped output. Leaving it unspecified produces two gates that cannot both be green.

**Keep a data crate out of the workspace.** Give it its own empty `[workspace]` table so the root `Cargo.toml`/`Cargo.lock` are untouched — no lockfile churn, no workspace-wide lint surface change, and the crate can be gated on its own `CARGO_TARGET_DIR`.

### Record what you did not emit

Door/struct tables whose initializers disagree with the single header definition (`SCENE_FG` passed where the header declares `int next_scene_id`) need a per-version header audit. Omit them and say so in the crate README; an emulated guess at a struct layout is worse than an absent table, because it will be linked and silently wrong.

## Differential and activation evidence

Use the smallest trustworthy oracle first, then widen toward the real application:

### Verify the oracle before trusting a red differential

A differential failure is a claim about *one of two* implementations, and the oracle is the one nobody re-examines. When a freshly written oracle disagrees with a port that looks faithful, suspect the oracle's **build configuration** before editing either side.

Two failure shapes cost a full round each:

- **The oracle driver was written against an imagined API.** A driver calling `qrand(&seed)` when the shipped signature is `qrand(void)` with `sqrand(u32)` cannot compile against the real source, so it was never a differential at all. Before writing a driver, grep the header and the `.c` for the exact prototypes; then confirm the driver **builds against the real translation unit** before you run it. An oracle that has never compiled is not evidence of anything.
- **The oracle compiled but with the wrong widths.** Decomp headers map `u32` to the target's `unsigned long`. On a 64-bit host that is 64 bits, so an LCG recurrence (`idum * 0x19660D + 0x3C6EF35F`) silently stops wrapping at 32 bits and the "C output" diverges from the console's real arithmetic — the port is right and the oracle is wrong. The fix is a test-only shim directory pinning the console widths, placed **first** on the include path:

  ```bash
  gcc -std=c11 -O0 -DTARGET_PC=1 -I <crate>/parity/include -I include -I libs/dolphin/include ...
  ```

  Never edit the shipped `include/types.h` to make an oracle compare; the shim keeps the header untouched and the divergence documented.

Generalise: when a differential fails on the *first* record of the *first* case, read it as "the two sides do not share an arithmetic model" rather than "the port has a bug at index 0".

### A hardcoded literal in a lane's unit test is a claim, not a constant

A lane asserting `qrand()` returns `0x3C85_596C` after one step may have transcribed the value wrongly while the port itself is correct. When the real-C differential disagrees with a hand-written literal, the differential wins: recompute the value independently (a one-line expression, not a copy of either side), fix the literal, and record that the arithmetic is the authority. Do not bend a port to satisfy a transposed digit.

### Mixed-language link boundary

When a Rust production slice is linked into a C/C++ host that already contains another Rust-based static dependency, inspect the final link as part of activation. A duplicate `rust_eh_personality` or other Rust runtime definition means two independent Rust runtime owners were pulled from static archives; it is not a parity failure and must not be silenced with linker flags. Identify the defining archives with `nm -A`, choose one explicit Rust runtime boundary (shared Rust image or one unified Rust link), rebuild the exact candidate, and verify the resulting executable with `file`, `readelf -d`, and `nm`/`nm -D` for the required exported ABI symbols. A crate-level green run is insufficient while the real executable cannot link.


1. Extract the exact production C/C++ function and required helpers into a standalone oracle tool without cleaning up quirks; record source paths and line ranges so the reference is auditable.
2. Feed identical synthetic and legal user-supplied fixtures to C and Rust. Compare successful output byte-for-byte, including length and a reproducible digest, and compare each rejection class rather than only asserting that both calls failed.
3. Mutate every parity assertion and every production registration/activation hook in disposable copies. A mutation counts only when it actually applies and the named assertion fails; an anchor miss, a skipped mutation, or an unchanged result is unproven and must not be reported as coverage.
4. After crate gates, rebuild through the real application graph (`cmake --preset ...` followed by the project’s generator build, such as `ninja`), then exercise the real user path with an external asset kept outside Git. Source presence, a green isolated crate, a successful build, or a running process is not activation evidence by itself.
5. If a headless host needs a software/CPU rendering fallback, expose it as an explicit opt-in and leave normal adapter selection unchanged. If the host cannot provide a valid presentation or capture path, mark the visual gate unavailable; reaching the main loop or a frame callback is not a screenshot.

## What "done" is not

A phase table row reading "Candidate" means a primitive exists and passes its own tests. It does not mean the user path works. UI and boot/integration phases are usually last precisely because they couple everything, and until the application builds and runs, every gate above is crate-level parity. Say so plainly; the honest report is the gap list plus the exact counts.

## Record keeping

Keep a per-wave status doc and a per-phase ledger. Record the wave base commit, each lane's exported diff hash, the integrated commit and tree, the parent gate log hashes, the mutation controls with their observed failures, and an explicit `Effects: NOT_PERFORMED` when nothing was pushed, deployed, or deleted.
