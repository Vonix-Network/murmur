---
name: nookery-rs
description: Use for Nookery-RS port work or its Windows build.
license: MIT
author: Oro / Vonix
version: 1.2.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/nookery-rs sha256:555cc78841670658; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Nookery-RS — port and build

Fork of `flyngmt/Nookery` (ACGC / Animal Crossing PC decomp) being ported 1:1 to Rust.

## When to Use

Load this for any Nookery-RS work: porting a C/C++ slice to Rust, deciding which files are actually portable, freezing or pushing a `pure-rust/*` lane, or building the tree for Windows with MinGW-w64.

## Locations and lineage

- Canonical clone: `/home/vibegonex/DEV/Nookery-RS`, remote `Vonix-Network/Nookery-RS`.
- Canonical `master` has stayed at `f68ca4cb`; **all port work lives on `pure-rust/*` branches** and in scratch worktrees under `~/.hermes/profiles/oro/cache/scratch/nookery-rs-*`.
- Freeze a lane with `git add <whitelist> && write-tree && commit-tree -p <base>` from the worktree, push, then confirm with `ls-remote` — a local push success is not read-back.
- Pushing a branch is neither acceptance nor deployment.

## Owner's standing directives

- End state: a **full pure-Rust port** — every C/C++ file ported, nothing left in C, no FFI interim stopping point. A data slice, or a build that still leans on leftover C, is a milestone and not finished.
- **Keep GitHub pushed continuously** while working; commit each accepted chunk.
- **Once the owner puts the project on "autonomous finish", do not stop at a checkpoint and do not wait to be re-asked.** Walk the checklist through — merge, re-derive, next family, repeat — and post each landed chunk with its commit hash and gate status. Silence between steps is read as a stall, not as diligence. If a step turns out to be blocked rather than merely paused, say exactly what blocks it in one line so the owner can clear it; a paused step is not a blocker and must not be reported as one.
- Keep status/changelog docs and the plan checklist current with every change, not batched at the end.
- The tree must build and run on Windows so the owner can try it.
- **Owner supersedes routing directives often; check for the latest before dispatching.** The current standing shape is decided per wave and has changed more than once (solo → five DeepSeek/OMP lanes → fifteen GPT-5.6 Luna/Codex lanes). Do not carry a previous wave's route forward by habit: confirm the model and the launcher in the most recent owner instruction, and if two instructions conflict, the later one wins.
- Current shape when last recorded: **fifteen lanes on GPT-5.6 Luna launched through Codex**, coordinator keeps integration and gates. Earlier forms (solo until game-code, five side agents on DeepSeek V4.1 Flash via OMP) were explicitly retracted — do not reintroduce them.
- **Oversubscription is sanctioned; do not throttle lane count to the core count.** Launch all assigned lanes even when there are far more lanes than cores. Only pull a lane back if something actually crashes because of load — absence of a crash is not evidence the concurrency was too high.
- Poll lanes every 5 minutes on small work, 15 at most on larger. Completions do not surface on their own — collect results yourself instead of waiting on notifications.

## Hardware-boundary policy (owner decision)

**Thin Rust wrappers over N64 hardware-boundary C count as ported, for now.** For files whose observable behaviour is defined by the N64 target ABI, Dolphin hardware/services, debugger transport, or shared audio/render device state: the original C stays **untouched** and a Rust wrapper is written over it, so the rest of the tree calls Rust. The owner knows the emulator/N64 edge remains C underneath and accepts it as the only practical route at present.

State the boundary explicitly whenever applying it, because the loophole is wide:

- A wrapper **must call the real C**. A Rust function returning a plausible constant where the C did hardware work is a fake, not a wrapper. The distinction is testable: a wrapper can be differentially tested against calling the C directly because the symbol still exists with the same contract; a stub cannot.
- It covers **the hardware edge only**. Logic, data tables, math and state machines still have to be genuinely reimplemented. A unit that holds both an edge and ordinary logic is **split** — edge wrapped, logic ported — never wrapped wholesale.
- A `WRAPPED` unit is **never deletion-eligible** while it is the wrapped edge: deleting the retained C would destroy the wrapper's own behaviour. Only `PORTED` units can ever reach the ledger.

**Classify by rule, not by directory.** Applying the policy by directory is its own most likely failure: `src/static/libultra/gu` sits inside a hardware tree but is 11 geometry-math units (`guScale`, `guRotate`, `guMtxF2L`, `sins`), so the math clause makes them `PORTED`. Put a file in the wrapper bucket only when its behaviour is defined by the N64 ABI / Dolphin services / debugger transport / shared device state — never because of where it lives. Measured on the tree: **155 `WRAPPED`**, **564 `PORTED`**, **11 `libultra/gu` math `PORTED`**.
- It does **not** make `pure-rust-production-gate.py` pass, and must not be allowed to: that gate still fails while `${GAME_C_SOURCES}` compiles.

Have every lane classify each file it touched as `PORTED` (genuinely reimplemented), `WRAPPED` (Rust wrapper over retained C, naming the C symbol), or `GENERATED_FROM_DISC`. Without that three-way split a wave cannot tell a wrapper from a stub by reading its own reports, and "ported" degrades into "has a Rust file with that name".

`src/static` is the clearest case: measured, **176 of 178** portable files sit in hardware/shim families (MSL_C 38, libultra 33, jaudio_NES 61, TRK_MINNOW_DOLPHIN 22, libc64 7, libforest 5, libu64 4, Runtime.PPCEABI.H 5, GBA2 1); only 2 top-level files are game code. Prefer the measured 176 over any earlier ~165 estimate — understating the boundary understates how much C remains underneath. Expect the same concentration in the DSP and OS threading/alarm families.

## Deletion rule

C/C++ may be deleted only per `docs/PORT_CLEANUP_LEDGER.md`, which requires all six conditions: the whole surface mapped to Rust, all callers migrated, differential/failure-path gates passing, exercised through the real application path, the platform matrix passing, and the deletion reviewed against the exact candidate commit. Upstream availability alone never justifies deleting a file.

The honest production gate is `tools/pure-rust-production-gate.py`. It fails while `${GAME_C_SOURCES}` remains in `CMakeLists.txt`. That failure is the ledger row, not a regression — never weaken or bypass it.

## Sizing a slice from the source tree

- ~4,670 `src/**/*.c`, of which ~1,631 contain function definitions. The rest are literal tables.
- **Many data files are not portable as constants.** 2,540 of 4,670 carry `#include "assets/*.inc"`, and those `.inc` payloads are generated from the disc image by `configure.py` and are not checked in. Counting files without checking for payload includes badly overstates the work: `src/data/field` looks like 456 files but is really 1; `src/data/model` is 2,076 files with only ~188 free of payloads. Filter on the include first.
- `src/data/scene` (51 files) has zero payload includes — that is why it ported cleanly as a separate family; note that the crate *named* `nookery-scene-data` shipped furniture only for several waves before the scene files were merged into it, so confirm a data crate actually contains the family its name claims.
- **Measure the portable data remainder by expanding payload includes, not by grepping for `#include "assets/`.** After field/model/npc/item/scene/furniture, ~28 units remained spread across eight owning directories, and they carry **four** distinct declaration shapes that must each be preserved: initializer lists, scalar constants (`f32 X = 32028.5f;`), uninitialised storage (`u8 tex[0x11000];`, recorded as `values: None` because C zero-fills), and **fragments** (`{ ... },` rows in `*_anime.c` with no declaration head at all, `#include`d into a parent initializer — give them a rows representation, never an invented symbol name).
- **A payload `#include "../src/..."` must be resolved against the include root, not the including file.** File-relative resolution points at `src/<dir>/src/...`, finds nothing, and yields a crate that compiles with **zero data while every test passes**. Try file-relative then repo-root candidates, and abort on an unresolvable payload rather than skipping it. Applying this also re-classified six units that had measured as data-only (`ac_fallS`, `ac_fallSESW`, `ac_npc`, `ac_npc2`, `bg_police_item`, `game64`) — their payloads contain real functions, so they belong to a code wave.
- **A function detector that requires `{` on the declaration line misses `void guScale(...) {` one-liners and every file whose body uses a next-line brace.** Both false negatives inflate the data-only count. Check `return`/`if (`/`for (` first, then a declarator line ending in `)` with or without a brace.
- A mutation control must **not** copy `target/`: a prebuilt test binary bakes `CARGO_MANIFEST_DIR` in via `env!()` and will read the *real* repository, passing regardless of the fixture's contents. Build the fixture fresh with an isolated `CARGO_TARGET_DIR`, and write a minimal workspace root rather than copying the real one (which names ~29 absent siblings).
- **A numeric list silently skipping its values is the classic green-but-wrong gate.** A `continue` after checking only `entry_count` let `9`→`10` pass. Every branch in a parity test must compare values, including the "not a token list" branch.
- `tools/pure-rust-production-gate.py` was reported by several wave records but **never committed**; it lived in a pruned scratch dir. Rewrite it from its contract and commit it under `tools/`, and separate exit code 1 (C still on the production path — the ledger row) from exit code 2 (gate could not evaluate), so a gate that cannot run can never report success. The "27 `${GAME_C_SOURCES}` refs" figure decomposes into 27 lines referencing the variable and 2 interpolating it into a build rule.
- `HARDWARE-BOUNDARY-POLICY.md` was cited by briefs for several waves but existed nowhere — not in the tree, not in git history; the decision survived only in status notes. It is now committed at `docs/HARDWARE-BOUNDARY-POLICY.md`. `docs/PORT_CLEANUP_LEDGER.md` remains the separate policy governing *deletion*, and it forbids deleting any C while the port is unproven. A policy doc a brief names but the repo lacks is a blocker to report, not a file to invent: ask the owner to confirm the wording, then commit it dated and attributed as *recorded* rather than newly decided.
- `pc/lib/fixnes` (59 files) is vendored MIT third-party code (FIX94); preserve its licence headers.

## Windows cross-build recipe

Toolchain, once per host:

```bash
rustup target add x86_64-pc-windows-gnu
sudo apt-get install -y --no-install-recommends \
  mingw-w64 g++-mingw-w64-x86-64 protobuf-compiler libz-mingw-w64-dev
```

**Use the `-posix` compiler variant, not the default `-win32` one.** Ubuntu ships two
separate MinGW x86_64 builds with independently-built GCC and libstdc++:
`x86_64-w64-mingw32-g++` (symlink to `-win32`) and `x86_64-w64-mingw32-g++-posix`.
The `-win32` variant **ICE-segfaults** on several large C++20 template expansions in
Dawn and abseil. Point the toolchain file at the `-posix` binaries for both C and C++.
Leaving the default in place produces intermittent `internal compiler error:
Segmentation fault` reports in unrelated files that look like code defects.

Configure:

```bash
cmake -S . -B build-win -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE=cmake/toolchain-mingw-w64.cmake \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DAURORA_DAWN_PROVIDER=vendor -DAURORA_SDL3_PROVIDER=vendor \
  -DAURORA_NOD_PROVIDER=vendor \
  -DPROTOC_EXECUTABLE=/usr/bin/protoc \
  -DZLIB_LIBRARY=/usr/x86_64-w64-mingw32/lib/libz.a \
  -DZLIB_INCLUDE_DIR=/usr/x86_64-w64-mingw32/include \
  -DDAWN_SUPPORTS_CXX_MODULES=OFF \
  -DDAWN_USE_WINDOWS_UI=OFF
```

Every flag is load-bearing; `BUILDING_WINDOWS.md` in the tree carries the full rationale. The non-obvious ones:

- `CMAKE_SYSTEM_PROCESSOR` must be **`AMD64`**, not `x86_64`. Aurora's packaged dependency resolution keys off the Windows spelling and otherwise reports "no prebuilt package for Windows/x86_64".
- **Do NOT set `CMAKE_C_COMPILER_TARGET` to drive the Rust triple.** CMake turns it into a literal `--target=<triple>` argument, and MinGW's GCC rejects that (`unrecognized command-line option '--target=x86_64-pc-windows-gnu'`); the failure surfaces later as a Rust link error in a crate, which misdirects you to the Rust side. Pass `-DNOOKERY_RUNTIME_RUST_TARGET=x86_64-pc-windows-gnu` on the cmake line instead — it drives both `nookery-runtime` and `nookery-audio` without touching the C compiler invocation. Confirm with `grep -n 'Rust Target' <configure log>` (expect the triple) and `grep -c '\-\-target=' build.ninja` (expect only `cargo --target=`, never a gcc one).
- `AURORA_NOD_PROVIDER=vendor` is required: the published nod Windows packages are MSVC-built with `.lib` import libraries MinGW cannot consume.
- `DAWN_SUPPORTS_CXX_MODULES=OFF` is required: MinGW's GCC advertises C++20 module support CMake cannot drive (no import-graph scanner).
- `DAWN_USE_WINDOWS_UI=OFF` is required: Dawn defaults it **on** for Windows, which pulls in C++/WinRT (UWP) headers with no MinGW equivalent.
- `DAWN_ENABLE_D3D11=OFF -DDAWN_ENABLE_D3D12=OFF` for the cross-build. Even with the headers resolved, the D3D path drags in MinGW's COM headers, which are a heavy source of ICEs. The port renders through **Vulkan** on Windows (`AuroraBackend` has `BACKEND_VULKAN`; Dawn's Vulkan backend builds fine). Verify the swap in the rule: `grep -c DAWN_ENABLE_BACKEND_D3D build.ninja` should be 0.
  **State this trade-off plainly to the owner** — the cross-built Windows binary is a Vulkan/NULL build, not a D3D12 build, and an MSVC + Windows SDK build keeps D3D12 enabled. These are configure-time flags; the checked-in CMake defaults are untouched.
- `PROTOC_EXECUTABLE` and the mingw zlib paths are needed because Dawn generates code with the host compiler while targeting Windows, and the host zlib is the wrong architecture.
- **A pkg-config- or `find_package`-discovered dependency can silently inject the *host's* `/usr/include` into a cross build.** Symptom: `fatal error: bits/libc-header-start.h: No such file or directory` while including something as ordinary as `<string.h>`. `pkg-config` reports host paths, so any optional feature that links a system library drags them in. Locate it in `CMakeCache.txt` (`ZSTD_INCLUDE_DIRS:INTERNAL=/usr/include`) and either point it at the mingw package (`/usr/x86_64-w64-mingw32/lib` and `.../include`) or disable the optional feature. Confirm with `grep -c 'usr/include' build.ninja` → must be 0. Disabling is right when the feature is optional and has no mingw package: cross-building an entire library to feed a cache is not worth the cycle.

### Windows source defects already found and fixed

Genuine portability bugs in repo-owned files (CMake link shape, headers, the
save-layout bitfield, the aligned allocator, the GUI entry point). The full
defect list with mechanisms and fixes is `references/windows-native-defects.md`.

The two that must never be treated as cosmetic:

- **A save/disk-layout `_Static_assert` that fires is a data-corruption
  finding.** Do not relax the assertion; prove the corrected struct with a
  compiled probe printing `offsetof` and `sizeof`.
- **When you change an allocation primitive, grep for its free counterpart.**
  `_aligned_malloc` with plain `free()` is heap corruption that shows only on
  first use.

Shipping is also in that reference: strip DWARF (`--strip-debug`), prove import
closure with `objdump -p | grep 'DLL Name'`, emit `SHA256SUMS`, and state plainly
that a linked exe is not a launched one.

### Vendored-dependency patches

These live in the fetched tree and therefore vanish on a clean reconfigure. Preserve each as a file under `cmake/patches/` and re-apply, or the build silently regresses. The full inventory and the re-apply procedure are in `references/windows-vendored-patches.md`, and a re-runnable applier (idempotent, marker-checked, refuses on a missing build dir) is `cmake/patches/apply-vendored-patches.sh`.

**Encode the patches as a script before you start a fresh build directory, not after.** Configuring a clean `build-*` produces a pristine fetch with none of the fixes; launching ninja straight into it re-fails on defects already solved. Run the applier, then `cmake <build-dir>` to pick up any vendored CMake edits, then build.

- `abseil-mingw-fopen.patch` — abseil's `time_zone_info.cc` gates its Windows `FOpen` on `_MSC_VER` only; extend to `__MINGW32__` (MinGW has `fopen_s` but no `O_NONBLOCK`).
- tint `crc32.h` — `std::to_array` over the 256-entry table trips the **`-win32`** GCC variant. Switching to `-posix` makes this compile unmodified; the plain `constexpr uint32_t[]` rewrite is the belt-and-braces fix if it recurs. Same data, same layout.
- **Case and split-header differences are two different fixes.** `Windows.h` → `windows.h` is a case problem; `shlobj_core.h` → `shlobj.h` is a *different filename* that a lowercase sweep will not fix, so guard it with `#if defined(__MINGW32__)`. And a missing Win32 API that MinGW never declares at all (`SetThreadDescription`, `FileRenameInfoEx` class constants) is resolved at runtime via `GetProcAddress` and called only when non-null — not stubbed, not deleted.

The per-defect inventory (abseil, tint, DXC, RenderDoc, `HRESULT`, import-library
spellings, WinRT, submodule patches) is in `references/windows-vendored-patches.md`.

After any CMake edit, **confirm the flag reached `build.ninja`**: `grep -c '<MACRO>' build.ninja`. A change can appear in configure output and never reach a compile rule — an INTERFACE target can override a `-D` (this happened with `DAWN_ENABLE_RENDERDOC`, where `-D...=OFF` still left 240 references).

Expect to iterate: **each fix surfaces the next defect deeper in the same header or target chain**, not an unrelated one. That monotonic march (header not found → next header not found → SAL macro undefined → next header) is the signal a fix is landing. A failure that *repeats the same error after a CMake change* means the flag never reached the rule — re-check `build.ninja`, do not re-edit the same CMake line.

**Three `internal compiler error: Segmentation fault` reports in three unrelated
files is one broken compiler, not three bugs.** Before patching a third site, suspect
the toolchain: test the hypothesis cheaply by re-running the *exact failing compile
command* with a different compiler binary and output path
(`sed 's|…-g++|…-g++-posix|; s|-o [^ ]*\.obj|-o /tmp/test.obj|'`). A clean object file
proves the diagnosis in one command instead of a full reconfigure. Patching template
code to dodge an ICE is legitimate only as a fallback after the toolchain is ruled out —
otherwise you accumulate rewrites of vendored sources that were never the problem.

**When one capitalised Windows header fails, sweep the whole build once.**
`grep -rl '#include <[A-Z][A-Za-z0-9_]*\.h>'` over every vendored tree, every
submodule, and our own `pc/` and `include/`, rather than fixing the single file
the compiler named — Dawn, Aurora, borealis and our tree are separate codebases
carrying the same habit, and discovering them one build cycle at a time is the
slow path. Include `.hpp` in the sweep: one hidden there was found only at the
final link.

### Dispatching lanes

- **Prove the route before dispatching the wave, then prove it per lane.** A bounded probe ("reply with exactly PROBE_OK") confirms the model answers at all; it does not confirm each lane used it. A lane can silently fall back to a *different* provider when the requested model returns 404 or hits a quota, and it then looks healthy while producing nothing.
- **Verify model identity from the client's own session record, not the launch flags or the worker's prose.** Codex writes a rollout at `~/.codex/sessions/<date>/rollout-*.jsonl`; match it by the lane's `thread_id` from its transcript and require the expected model string in it:

```bash
tid=$(grep -oE '"thread_id":"[a-f0-9-]+"' runs/lane-$i/tr.jsonl | head -1 | sed 's/.*:"//;s/"//')
f=$(find ~/.codex/sessions -name "*${tid}*" | head -1)
grep -oE '"model":"[^"]*"' "$f" | sort -u
```

  Report the count confirmed vs wrong/missing, per lane. A wave reported "up" without this is a claim about shell launches.
- **A grep for `error` in a transcript matches the agent's own prose.** Three apparent errors were the worker discussing error codes. Distinguish real transport failures (`"type":"error"`, `turn.failed`, `usage_limit_reached`, `not available right now`) from the word appearing in generated text before reporting a lane as broken.
- **Allocate the split by *portable* file count, not raw file count.** Families differ by an order of magnitude after filtering payload includes (see Sizing above). Handing three workers a family that has 192 portable files while another single worker gets 682 is a lopsided wave that finishes unevenly. Measure each family first, then fill lanes to roughly equal portable weight, keeping the dependency-gating slice (the allocator) alone and first.
- Stagger lane starts a few seconds apart; fifteen simultaneous launches against one provider is avoidable pressure even when the owner sanctions oversubscription.
- **A lane process that exists is not a lane that is working.** A wrapper PID outlives its worker: one lane's transcript had not grown in 1h40m while its wrapper still showed running, because the worker had stalled mid-sentence asking for a sandbox write permission. Compare the transcript mtime against the wall clock — a freeze of many minutes on a lane that should be streaming means dead, not slow. Then check whether the dead lane left a **working** artifact before deciding what to do: its generator ran fine and produced the tables, so running it and gating the output in the parent took one step, where a fresh lane would have cost another full cycle. Finish a dead lane's near-complete slice in the parent when the artifact is there; re-dispatch only what is genuinely absent.

## Verifying a port against its C oracle

For a numeric/math family the harness is the deliverable: a compiled-C oracle, a per-test tolerance policy, and a mutation control. The full recipe — oracle shape, bit-exact vs epsilon classification, fixed-point truncation traps, exhaustive-domain checksumming, and the parallel-binary race — is `references/numerical-port-parity.md`.

Three rules belong in every session regardless:

- **Read the C body before writing the Rust, even when the function "obviously" follows a standard formula.** First drafts of `guPerspectiveF` and `guLookAtF` were both wrong from expectation: the perspective normalisation factor is computed from `near+far` and *not* extracted from the matrix, and look-at writes a **negated** look vector into columns rather than using a plain forward×up basis. Both compiled, both looked plausible, both were wrong; only the shipped body showed it.
- **A C numeric literal is part of the contract — never "improve" it to the language constant.** `3.1415926` is one ULP from `f32::consts::PI` (`0x40490fda` vs `0x40490fdb`), so substituting `PI` compiles, reads better, and perturbs every rotation and projection by a rounding step. Keep the source literal and allow the lint at that function with the reason in a comment (`#[allow(clippy::approx_constant)]`); silencing the warning is correct, "fixing" it is a parity regression.
- **A C float→integer cast truncates toward zero; `round()` does not.** `FTOFIX32` is `(long)(x * 65536.0f)`, so `-1.5` becomes `131069`, not `131072`. Rust `as` casts agree with C here; a `round`/`trunc` helper chosen loosely does not. Pin the edges with values whose scaled magnitude lands *between* integers, not values that divide evenly.

- **Compile the oracle against the real translation unit, never against your idea of its API.** A driver that calls a function with the wrong signature (a pointer seed where the real API takes `void` and seeds via a separate setter) is not a weaker oracle — it is fiction that cannot compile against the shipped source. If the brief or a worker hands you an oracle, read the real header first and confirm the signatures match.
- **A host-compiled oracle can have different integer widths than the console target.** The game's `include/types.h` maps `u32` to `unsigned long`, which is 64-bit on a Linux/macOS host, so a C recurrence that should wrap at 32 bits does not — and the port "diverges" for a reason that lives in the harness, not the code. Put the console-width shim directory (`parity/include/`) **first** on the oracle's include path, ahead of `include/`. When a differential fails, check the oracle's build flags and integer widths before doubting the port.
- A hardcoded literal in a unit test is a claim, not the authority. When it disagrees with the arithmetic that the real-C differential enforces, correct the literal — never bend the arithmetic to match a stale constant.
- **A parity test's own helper code is unaudited, and a broken digest compared against itself always passes.** One generated parity test carried a SHA-256 round-constant table declared `[u32; 64]` that actually held 63 entries — two constants missing, a third duplicated in their place — so it hashed both sides with a wrong algorithm and reported success. Verify any hand-copied constant table against its canonical values by count **and** element-wise before trusting a gate built on it, and repair it by regenerating the whole table rather than hand-patching rows: the first row-level repair dropped an entry from the following row and introduced a second defect. Then prove the gate can still fail by planting a mutation in the data it checks.

## Port generators must prove coverage

A generator that emits Rust from C sources is where a wave silently loses work: a
short output file still compiles, and its parity test still passes over the rows it
did emit. Green crate, half the family missing.

- **Count emitted rows against the portable source count, every time.** `490 of
  682` is a defect even though the crate is green. Derive both numbers from the
  tree — `grep -c '<record keyword>'` on the generated file, and a `search_files
  (target='files')` listing filtered on the payload include for sources — never
  from the lane's own report.
- **Grep the generator for a silent slice before believing any coverage figure.**
  A `[452:]` on the file glob means it iterated everything and discarded most of
  it; that lane's "my third of the family" was really the tail of a full pass.
  Check `\[[0-9]+:[0-9]*\]` in the generator source.
- **An abort on an unparsable form is correct; a skip is not.** A generator that
  raises gives you a work list. One that `continue`s past the form gives you a
  plausible, wrong coverage number with no record of what was dropped. Convert
  silent skipping into a named abort (or an explicit, counted skip list) before
  trying to raise coverage.
- **Histogram the variant space instead of fixing the file that aborted.** One
  measurement pass over all sources — profile field-count histogram (`{17: 607,
  18: 75}`), count of files carrying a preprocessor branch inside an initializer
  (`2`) — turns "unknown number of edge cases" into a fixed list of forms to
  handle, so the fix lands complete rather than one abort at a time.
- A preprocessor conditional **inside** a data initializer must be resolved
  against the version this build targets, and you must say which branch you took.
  Emitting both values for one field is not a port.
- When two arities of the same struct exist, accept both and validate the
  difference rather than pinning one: check that any trailing field beyond the
  modelled width is null everywhere, and fail loudly if it is not.
- **A trailing field that is non-`NULL` in some sources is a variant to model, not
  padding to reject.** A guard of the form "fail if the field past the modelled
  width is not null" looks like rigour and behaves like a silent filter: it
  discarded 189 furniture units whose last field was the `aFTR_func` interaction
  callback — precisely the units with stateful behaviour, which under the
  hardware-boundary policy are the ones that need wrappers. When a validation
  refuses data rather than malformation, check what set it is refusing before
  trusting it; record the field instead.
- **A generator filter keyed on an incidental identifier excludes the units the
  work is about.** `paths = [p for p in files if "aFTR_vtable_c" not in p.read_text()]`
  dropped 205 files because they *register* a callback vtable — the identifier was
  evidence the unit had behaviour, not evidence it was unportable. Count what any
  exclusion removes and ask whether that set is supposed to be empty; a filter is
  a claim about the data and needs the same proof as a gate.
- **The parser must accept every syntactic shape the sources actually use, and each dropped shape is silent.** A lazy type capture split `static u8` into a type of `static` and a name of `u8`; requiring an array suffix dropped 244 scalar declarations; requiring `= {` on the same line dropped a unit that put the brace on the next. Each produced a crate that compiled with a fraction of the data. Match on the whole declaration head and validate it, rather than layering lazy quantifiers, and check the emitted count against an independently counted source total every run.
- **The generator must format its own output, or `--check` and `cargo fmt --check` contradict each other on the same bytes.** A hand-chosen row layout loses to rustfmt every time, and whichever gate runs second always fails. Pipe the rendered text through `rustfmt --emit stdout` inside the generator so both agree by construction.
- **The generator and its parity reader must strip comments and resolve the same
  preprocessor branches, or the gate measures the difference between two readers
  rather than the data.** A `// clang-format off` marker left inside an initializer
  makes a field's text start with a comment; the generator stripped it and the
  test's own reader did not, so every such field compared unequal. Fix both sides
  in the same pass and in the same way — a reader that is "independent" in method
  must still agree on what counts as part of a value.

## Merging a lane wave

**Schema ownership is a dispatch-time decision, not a merge-time one.** N lanes set
loose on one family produce N *designs*, not N slices: three furniture lanes each
invented a different record type for the same `aFTR_PROFILE` initializers (`AssetRef`
+ `FurnitureRecord`, `Rig` + `FurnitureProfile`, a flat symbol-only `FurnitureProfile`),
so no mechanical merge existed at all and the family had to be re-derived from one
generator. Assign the crate and its types to exactly one lane per family in the brief;
later lanes extend that schema rather than defining a parallel one.

**Diagnose with cited sources, not file lists, before merging anything.** A file-path
overlap check says nothing about semantic duplication:

```bash
grep -ohE 'src/<family>/[A-Za-z0-9_]+\.c' <lane>/rust/*/src/generated*.rs | sort -u
```

Disjoint source sets plus different record shapes means *re-derivation*, not a merge —
union-merging them would ship three competing models of one table. Overlapping sources
with differing values is the case that needs the C read.

- **When two lanes disagree about one source, read the C and decide which one is
  faithful — both may be real symbols.** Two lanes recorded `ac_sum_kanabun` with
different rig names; both symbols existed, because one lane reproduced the profile's
own pointer (`&aSumKanabun_key_anime_data`) while the other resolved one level deeper
into the rig struct's skeleton field. The faithful record reproduces the initializer
as written; a deeper resolution is a different claim about the data.
- **A lane with no generator behind its output cannot be extended or re-derived** —
two furniture lanes reported 227 and 161 converted files with no generator in their
tree, so those numbers were unreproducible hand output. Check for the tool before
planning follow-up work on a lane's figures.

**Union-merge only lanes that own distinct crates — or, within one crate, disjoint
modules.** What must not overlap is the *schema*, not the crate name: two lanes can
legitimately write into the same crate when their `pub mod` lists do not intersect,
and that is a clean union rather than a re-derivation. Verify before copying anything:

```bash
comm -12 <(grep -oE '^pub mod \w+' lane-A/rust/<crate>/src/lib.rs | sort) \
         <(grep -oE '^pub mod \w+' lane-B/rust/<crate>/src/lib.rs | sort)   # expect empty
```

Empty means union and merge the two `lib.rs` headers by hand. Non-empty means the
two lanes disagree about one module and the crate is a re-derivation problem. Copy
by each lane's own changed-path list against the common base — never by copying a
tree or taking the newest lane:

```bash
for lane in $LANES; do
  git -C "$W/lane-$lane" status --short --untracked-files=all | awk '{print $NF}'
done | sort | uniq -d    # expect only the shared files below
```

Collisions are predictable and each needs its own handling: `rust/Cargo.toml` is the
union of every lane's members (keep only crates that exist in the merged tree),
`rust/Cargo.lock` is regenerated with `cargo generate-lockfile --offline` from the
merged manifests, and per-lane `RESULT.txt` is skipped rather than merged.

**A crate-level lint is part of the shared contract, and a lane that predates it
will not satisfy it.** One lane's `lib.rs` carried `#![deny(missing_docs)]` while a
sibling writing separate modules into the same crate had emitted no doc comments at
all; each passed its own gates, and the merged crate failed to compile on 17
constants, 29 struct fields, 5 enum variants and an associated function. The lint
was right — documenting the items from their C source identities is the fix, and
deleting the `#![deny]` to reach green is the same error as weakening an assertion.
This is the crate-scoped twin of the shared-enum rule: the constraint lives with the
crate, so every lane writing into that crate inherits it whether or not its own brief
mentioned it. Apply lint levels at dispatch time, or expect to satisfy them at merge
time.

**Gate the merged workspace, not the sum of the lane gates.** Six green lane runs say
nothing about compiling together — a crate that passes alone can fail against a
sibling's types. Run `cargo fmt/test/clippy/doc` with `--workspace` on the merged tree
and treat that as the merge gate; also confirm `cargo check --workspace` before the
long suites so a type mismatch surfaces in one step. Report the merged test count
(binaries *and* tests), not the lane counts.

**Keep the gate scripts in the repo, not in scratch.** A production gate that lives
only under a scratch dir dies when the scratch is pruned, and the temptation is then
to report a result from a script that no longer exists. If you find it missing,
rewrite it from its documented contract and re-run it — do not quote a remembered
verdict — and put the replacement somewhere durable (`tools/` in the tree).

The honest gate still fails after a merge like this: `${GAME_C_SOURCES}` is still in
`CMakeLists.txt`, so C is still on the production path. Report that as the ledger row.

## Verifying a relative include path

Count the `../` segments against the filesystem with `search_files (target='files')` on the resolved path rather than against your reading of the directory tree. From `src/dawn/native`, reaching `<root>/third_party/...` needs **three** levels, not two, and a short path fails as "header not found" — indistinguishable from the header genuinely not existing. After adding an include path, prove it with `grep -c '<the path>' build.ninja` before rebuilding.

## Reading a failed link

A single link command for a large target easily exceeds 80 KB on one line, so the
truncated view of a log shows the command and not the diagnostic — and `grep
'undefined reference'` returns nothing because the real failure is a different
shape. Extract the short lines instead:

```bash
awk 'length($0) < 300' build.log | grep -iE 'cannot find|undefined|error:|ld:' | grep -v collect2
```

That surfaces `ld: cannot find -lonecore_apiset` in one pass. Do this before
re-running the build or doubting the code: the failure text exists, it is just
buried under an argument list.

**A completion notification identifies the job, not the step that ran.** A
background wrapper that runs `cmake …; ninja …` reports completion for the whole
chain, and a configure-only run looks identical to a build run from the notice
alone. Read the log for the actual progress marker (`[N/M]`) or the absence of
one, and relaunch the build explicitly after applying a fix — do not assume a
prior background task will pick up a change you made after it was dispatched.

## Verification notes

- The host has 4 cores, but **the owner has sanctioned oversubscription**: run as many lanes as the wave calls for. Use `-j 2`/`-j 3` for the *build* commands so one ninja does not alone saturate the box, but do not cap the lane count on core count. Pull back only on an actual crash attributable to load.
- A window or frame cannot be captured on this host — SDL aborts with `No available video device`. A successful link is not display evidence; say so instead of implying the game runs.
- No disc image may be committed or distributed; booting past window creation needs one supplied from outside the repo.
- Rust data-port crates that carry their own empty `[workspace]` table stay out of the root workspace, so the root `Cargo.toml`/`Cargo.lock` stay untouched. Prefer that for generated-table crates. **The consequence for gating: `cargo -p <crate>` cannot resolve them** — it fails with `package ID specification \`<crate>\` did not match any packages`, which reads exactly like a broken lane. Check `grep -c '<crate>' rust/Cargo.toml` first (0 means standalone) and gate such a crate from inside its own directory with plain `cargo fmt/test/clippy/doc`, no `-p`. A harness that fails a lane for not being a workspace member is a harness defect, and it will fail honest work.
- A parity test that only compares counts passes while a value is tampered. Compare values element-by-element, and prove the gate can fail by planting a mutation before trusting it. **A mutation anchor is a claim about the current source, not a permanent fact**: refactoring an index loop into an iterator makes `anchor appeared 0 times, expected 1` fire, and that is the control working. Re-point the anchor after a refactor rather than deleting the mutation.
