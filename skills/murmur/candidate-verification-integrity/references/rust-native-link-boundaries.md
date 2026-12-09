# Rust native link boundaries

Use this when a Rust crate is linked into a C/C++ host that may already contain Rust code through a prebuilt library, plugin, or generated object.

## Procedure

1. **Inventory the link graph before editing.** Identify every Rust archive/shared object and inspect the host response file or link command. Search the relevant inputs for runtime symbols such as `rust_eh_personality`; a Cargo crate type alone does not show whether the final executable has duplicate runtime ownership.
2. **Choose one runtime boundary.** Keep `rlib`/`staticlib` for Rust-side tests when useful, but use a `cdylib`/shared imported target for a production ABI that would otherwise pull a second Rust standard runtime into the executable. Do not use `--allow-multiple-definition`, weak aliases, linker suppression, or symbol deletion.
3. **Wire the exact image.** Make the build system depend on the Cargo-produced shared image, link that imported target, copy the exact image beside the executable, and set a relative runtime search path (`$ORIGIN` on ELF or the platform equivalent). The source/header ABI must remain unchanged and every required export must come from the real Rust implementation.
4. **Run the complete native gate.** Reconfigure the exact candidate, build the route assertion and executable, and preserve the untruncated log. A successful Cargo build or route assertion without the final executable link is incomplete evidence.
5. **Read back the artifacts independently.** Run commands equivalent to:

   ```sh
   file build/bin/App build/bin/libcomponent.so
   ldd build/bin/App | grep -E 'component|runtime|not found'
   readelf -d build/bin/App | grep -E 'NEEDED|RPATH|RUNPATH'
   nm -D --defined-only build/bin/libcomponent.so | grep -E 'ABI_EXPORT|component_'
   nm -D --defined-only build/bin/libcomponent.so | grep rust_eh_personality
   ```

   The shared image must resolve from the intended directory, required ABI exports must be present, and the shared image must not add a duplicate runtime personality. Record the exact executable and library paths plus hashes in the candidate evidence.
6. **Re-run after every material link or Cargo metadata change.** Changing crate type, Cargo.lock, CMake target wiring, RPATH, or the Rust ABI creates a successor candidate and invalidates the predecessor's native link evidence.

## C header and C-linkage seams that break the host TU

Two build defects appear only at the native gate: the Rust workspace is green, Cargo is green, and the crate's own tests prove the logic, because the lane's tests never compile the host translation unit that integrates it. The first real build is the first time the seam is compiled, so treat both as *evidence the integration is unproven yet*, not as a broken candidate.

- **A C header that declares the console entry point breaks every C++ host TU that includes it.** `include/main.h` carrying `void main(void);` is legal only while the build renames the symbol for C translation units (`set_source_files_properties(... COMPILE_DEFINITIONS "main=ac_entry")`). A `.cpp` adapter that includes it untouched fails at the declaration with `'::main' must return 'int'`. Fix the adapter, never the header: wrap the include in the same documented rename the existing host already uses.

  ```cpp
  #define main acgc_legacy_main
  #include "main.h"
  #undef main
  ```

  Keep the macro to one include; a leaked `#define main` silently renames every later `main` in that TU and the error moves rather than clears.
- **An anonymous-namespace helper that reuses an exported C symbol's name is a C-linkage collision, not a local shadow.** `namespace { void graph_setup_double_buffer(RuntimeHost*); }` beside `extern void graph_setup_double_buffer(GRAPH*)` from a header yields `conflicting C language linkage declaration`. Rename the helper (e.g. `apply_double_buffer_setup`) and leave the C symbol, its declaration and its call sites untouched. Do not "fix" it by moving the helper into the header's namespace, and do not rename the exported symbol: that one is ABI.

Fix both in the host adapter and re-run the full native gate. Neither is a reason to touch an oracle source, a test, or an assertion.

## A fresh worktree has no submodules

`git worktree add --detach` does not populate submodules. The first configure then fails early with `include could not find requested file: extern/<dep>/cmake/DetectVersion.cmake` and `Unknown CMake command "<fn>"`, which reads like a missing CMake module rather than an uninitialized submodule.

Run `git -C <worktree> submodule update --init --recursive` before the first configure and print `submodule status --recursive` into the evidence. Every later native gate on that worktree depends on the pinned submodule SHAs, not on the parent commit alone.

## Verify the gate wrapper before citing its gates

The runner that produces the evidence is itself unaudited code. `bash -n` it, then read its per-gate exit lines from the log rather than trusting the aggregate summary. Three shapes print a confident PASS while running the wrong command or none:

- a stray token after an assignment corrupts the variable or the line (`log=$RUN/x.log branch_guard`), so the log is never written where the reader looks;
- a fail-path that is itself broken (`cd "$dir" || exit  terr`) cannot short-circuit, and the gate runs in whatever directory the shell already had;
- a flag placed after the `--` separator goes to the compiler, not to Cargo (`cargo clippy -- -D warnings -j 2`), so the intended parallelism or setting never applies.

Record the resolved path and the per-gate exit codes in the evidence, and require each gate to echo its own name so an absent line is visibly absent.

## Two probe tiers: binary start versus presented frame

`bin/App --help` proves the executable runs, resolves its shared images and parses arguments, returning 0 with no display attached. Launching with arguments and no `--help` on a host without a video device aborts inside SDL (`No available video device` → window-init fatal → `SIGABRT`, observed exit 134 = 128 + SIGABRT). Report those as two separate gates and never let the `--help` pass stand in for the runtime one; a linked binary and a frame on screen are different claims.

## Stop conditions

STOP if the host link still has duplicate Rust runtime definitions, an ABI export is missing, the loader reports `not found`, the shared image is not the exact Cargo output, or the route can only be made green through linker suppression. Report the native gate as unavailable or failed rather than accepting a partial archive/build result.
