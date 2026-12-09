# Cross-compiling a CMake C/C++ + Rust project to Windows (MinGW-w64)

Use when a project that currently builds on Linux must produce a native Windows
executable, especially a decomp/port tree where CMake drives both C/C++ and
Cargo-built Rust images. The goal is a real cross-build on the Linux host, not a
later native build the owner has to babysit.

## The governing rule: `WIN32` is not `MSVC`

Almost every Windows-specific block in a CMake tree written during MSVC-only
development is wrong for MinGW-w64, because the author meant "on Windows" but
wrote something only MSVC provides. Audit every `if (WIN32)` for MSVC-only
content before touching anything else:

| Construct | MSVC-only | MinGW-w64 equivalent |
|---|---|---|
| `$<TARGET_PDB_FILE:t>` | yes | none; MinGW puts DWARF inside the PE |
| Import library naming | `foo.dll.lib` | `libfoo.dll.a` |
| `<alloca.h>` | absent; use `<malloc.h>` | absent; use `<malloc.h>` |
| C++20 module scan | available | reports support, CMake cannot drive it |

Gate on `MSVC` for the MSVC-only construct and give a `WIN32` branch for the
rest. A generator-expression error like `TARGET_PDB_FILE is not supported by the
target linker` is this bug, not a toolchain bug.

## Toolchain

```bash
rustup target add x86_64-pc-windows-gnu
sudo apt-get install -y --no-install-recommends \
    mingw-w64 g++-mingw-w64-x86-64 protobuf-compiler libz-mingw-w64-dev
```

`protoc` matters whenever a vendored dependency generates code at configure time
(Chromium-lineage projects fetch and build it). Its absence surfaces as
`When cross-compiling, you must specify a host protoc via -DPROTOC_EXECUTABLE`.
`libz-mingw-w64-dev` supplies a **target** zlib; the host one passes detection and
then fails to link.

## Toolchain file: two settings that silently mis-target

```cmake
set(CMAKE_SYSTEM_NAME Windows)
set(CMAKE_SYSTEM_PROCESSOR AMD64)          # NOT x86_64
set(CMAKE_C_COMPILER /usr/bin/x86_64-w64-mingw32-gcc-posix)
set(CMAKE_CXX_COMPILER /usr/bin/x86_64-w64-mingw32-g++-posix)
set(CMAKE_RC_COMPILER /usr/bin/x86_64-w64-mingw32-windres)
# Do NOT set CMAKE_C_COMPILER_TARGET here -- see below.
set(CMAKE_FIND_ROOT_PATH /usr/x86_64-w64-mingw32)
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
```

- **`CMAKE_SYSTEM_PROCESSOR AMD64`**: dependency resolvers commonly key Windows
  packages off the Windows spelling and report "no prebuilt package available for
  Windows/x86_64" when given `x86_64`.
- **`-posix`, not the default `-win32` GCC variant.** Ubuntu ships two MinGW
  x86_64 builds with independently-compiled GCC and libstdc++; the `-win32` one
  ICE-segfaults on large C++20 template expansions in Chromium-lineage
  dependencies. Point both C and C++ at the `-posix` binaries. See the ICE
  section below.
- **Do NOT use `CMAKE_C_COMPILER_TARGET` to drive a Cargo target triple.** CMake
  emits it as a literal `--target=<triple>` argument on the C compiler command
  line, and MinGW's GCC rejects that outright
  (`error: unrecognized command-line option '--target=x86_64-pc-windows-gnu'`).
  The failure surfaces *later*, as a Rust link failure inside a crate, because the
  first thing that breaks is a `cargo` build whose linker wrapper inherited the
  bad flag — so it misdirects you to the Rust side of the tree. Drive the Rust
  triple with an explicit project variable instead
  (`-DNOOKERY_RUNTIME_RUST_TARGET=x86_64-pc-windows-gnu` or whatever the tree
  names it), and confirm with:

```bash
grep -n 'Rust Target' <configure log>          # expect the triple
grep -c '\-\-target=' build-win/build.ninja     # only cargo --target=, never gcc
```

- **Too few cores is not a reason to reduce parallelism the owner asked for.** If
  the owner has sanctioned oversubscription, keep the lane count and only cap the
  individual build's `-j`. Reduce concurrency solely on a crash attributable to
  load.

## Rust images: static on Windows, and say so in the crate type

A PE DLL cannot carry unresolved imports, while ELF `.so` can and resolves them
at load time. Any Rust image that calls back into the host (an audio seam, a
callback table, a platform adapter) therefore **cannot be a DLL** on Windows; it
must be a static archive linked into the executable. Do this with real linkage,
never `--allow-multiple-definition`, weak symbols, or stubs.

Two mechanics bite:

1. **`crate-type = ["cdylib", "rlib", "staticlib"]` makes `cargo build` always
   attempt the cdylib**, so the lane fails on Windows even though the archive you
   want is fine. Build only what you need with
   `cargo rustc --release --lib --crate-type staticlib`. Note `cargo rustc`
   rejects `--locked`; drop it there rather than dropping the lock elsewhere.
2. **The imported target must match the artifact kind.** A `.a` declared
   `add_library(x SHARED IMPORTED)` makes CMake hunt for an import library that
   does not exist. Branch the declaration on the platform.

If a custom command has one `OUTPUT` but the toolchain also produces a sibling
artifact, list the sibling in `BYPRODUCTS` or Ninja fails with
`missing and no known rule to make it`. Derive byproduct and import-library paths
from the already-resolved artifact path with `get_filename_component(... DIRECTORY)`
rather than re-deriving the directory from a base variable — the re-derivation
drops the target-triple subdirectory on cross builds and produces the same
missing-file error with a path that looks plausible.

Also gate any `POST_BUILD` copy or RPATH block that assumes a shared image: on
Windows the artifact is an archive and copying it beside the executable is
meaningless.

## Configure flags for vendored graphics stacks

- **Force source builds for anything with only MSVC prebuilt packages.** A
  dependency whose Windows release ships `.lib` import libraries cannot be
  consumed by MinGW; `=vendor` is the only working provider.
- **Disable C++20 module support** (`-DDAWN_SUPPORTS_CXX_MODULES=OFF` or the
  project's equivalent). MinGW's GCC advertises module capability that CMake
  cannot drive — no import-graph scanner — and the failure appears at *generate*
time in a vendored target, far from your own code.
- Pass the target zlib explicitly (`-DZLIB_LIBRARY=.../libz.a`,
  `-DZLIB_INCLUDE_DIR=.../include`).

## The Windows-native shader backend needs its own compiler, and its include path is wired to the wrong target

Dawn's D3D12 backend is the *native* Windows path and is worth keeping rather than
switching off, but MinGW ships no DirectX Shader Compiler. Two separate failures,
in this order:

1. `fatal error: dxcapi.h: No such file or directory` in `d3d/d3d_platform.h`.
   **Do not set `DAWN_USE_BUILT_DXC=ON`.** It appears to work and drags in several
   thousand build references of HLSL compiler to satisfy three header lines — a
   full compile cycle bought for headers alone. Dawn resolves `dxcompiler.dll` at
   **runtime** (`PlatformFunctionsD3D12.cpp` calls `dxCompilerLib.Open(...)`), so
   only the *headers* are needed at compile time. Fetch the DXC source for its
   headers (it arrives with the dependency tree) and wire
   `.../directx-shader-compiler/src/include/dxc` into the targets that compile
   against it. Keeping the shipped `dxcompiler.dll` in the package satisfies the
   runtime side.
2. The header is still invisible after fetching, because upstream wires the
   include directory **only into `dawn_native`**, while the failing
   `ProcTable.cpp` is compiled by the separate `dawn_native_objects` target. The
   header is on disk and still invisible. Propagate it to the objects target and
   add `.../directx-shader-compiler/src/include/dxc` (note the trailing `dxc`
   component: the header is included as `<dxcapi.h>` while it lives under
   `include/dxc/`). Wire it **independently of the built-DXC option** so the
   header path survives with `DAWN_USE_BUILT_DXC=OFF`.
3. `error: '_Maybenull_' does not name a type` inside `dxcapi.h` — the MSVC SAL
   annotations. `dxcapi.h` includes `WinAdapter.h` (which `#define`s those macros
   to nothing) **only on the non-`_WIN32` path**, but MinGW *does* define
   `_WIN32`, so it never gets them. Supply the missing macro for MinGW:
   `#if defined(__MINGW32__) && !defined(_Maybenull_)` / `#define _Maybenull_`.

General rule this exemplifies: when a vendored dependency reports a missing
header that you can see in its source tree, the fault is almost always the
**compile definition or include path attached to a different target than the one
that failed**. Check which target owns the failing object file before adding
anything — and before deciding to build a whole compiler for its headers.

## An unconditional SDK include is the next layer down, and the fix is a probe, not a deletion

Clearing `dxcapi.h` exposes the next include in the same header block:
`DXProgrammableCapture.h` — also a Windows-SDK header, never vendored (the
rendered tree shipped only `renderdoc_app.h`). It is included *unconditionally*,
but the symbols it provides (`IDXGraphicsAnalysis`) are used only inside the
`DAWN_ENABLE_RENDERDOC`-guarded D3D12 capture path.

Do **not** just delete the include: the guarded consumer relies on this header to
transitively provide that interface. Do **not** pass the project's disable flag
either — a vendored `INTERFACE` library can define the macro unconditionally, so
`-D<PROJECT>_ENABLE_RENDERDOC=OFF` appears in configure output while the macro
remains in every compile line. Make the macro conditional on the header actually
existing:

```cmake
include(CheckIncludeFileCXX)
check_include_file_cxx("DXProgrammableCapture.h" HAVE_IT)
if (HAVE_IT)
    target_compile_definitions(<dep> INTERFACE "DAWN_ENABLE_RENDERDOC")
endif ()
```

This keeps the feature **enabled** on a real MSVC/Windows-SDK build and compiles
it out only where the header is unreachable — strictly better than a blanket
disable, which would silently remove a capability from the native platform.

## Windows-UI (C++/WinRT) headers have no MinGW equivalent — and the flag is not yours

The next layer after the shader backend is often the WinUI surface path:

```
Surface.cpp:49:10: fatal error: windows.ui.xaml.controls.h: No such file or directory
```

`windows.ui.*` are **C++/WinRT** (UWP) headers. There is no MinGW implementation
and there never will be, so this is not a fixable gap like the SDK headers above
— the path must be compiled out. It is guarded on `DAWN_USE_WINDOWS_UI`, which
Dawn itself defaults **on** for Windows; the app's own build system usually does
not set it, so the default is what bites. Configure with
`-DDAWN_USE_WINDOWS_UI=OFF`.

Disabling it is correct rather than a loss whenever the app renders through its
own windowing layer (SDL/Aurora-style abstraction) rather than embedding a WinUI
surface — state that reason, so the next reader does not think a capability was
dropped. A native MSVC/UWP build of the same dependency still gets it.

## A CMake fix is not applied until it appears in `build.ninja`
Editing a `CMakeLists.txt` and seeing `RECFG=0` proves only that CMake accepted
the file. It does not prove the flag reached the compile line. Two ways this
bites, both observed on one build:

- **Wrong relative depth.** `${CMAKE_CURRENT_SOURCE_DIR}/../../third_party/...`
  from `src/dawn/native` lands in `src/`, not the repo root; the directory does
  not exist, CMake does not fail, and the include is simply absent. `ls` the
  resolved path before trusting any `../` count you typed.
- **The override lost to an unconditionally-set cache variable**, as above.

Verify at the generated build file, not the source:

```bash
grep -c '<the include dir or -D macro you added>' build-win/build.ninja
```

Zero means the fix is not applied no matter how green the configure looked; a
non-zero count is the evidence. Re-run the compile only after this reads
correctly, or the next failure reproduces the previous one and costs a full
build cycle to learn nothing new.

## Vendored dependency patches belong in the repo, not the build dir

Editing a file under `build/_deps/...` fixes today's build and vanishes on the
next configure or clean. Any such fix must land as a tracked patch file
(`cmake/patches/<dep>-<reason>.patch`) applied before the dependency is built, and
be named in the build doc. Generate the diff by writing the corrected copy and
diffing against the original, so the patch applies to the pristine fetch.

Typical shape: a portability guard that tests `_MSC_VER` but needs to cover
`__MINGW32__` too, because the MinGW branch is missing a POSIX-only constant
(`O_NONBLOCK`, `O_CLOEXEC`) that the author assumed only MSVC lacked.

## Two failure classes that look like your code and are not

Both of these appear deep in a vendored dependency and read as product defects. Neither is.

**1. `fatal error: Windows.h: No such file or directory` — a case-sensitivity bug in the dependency.**
Windows headers are written with a capital W in many Chromium-lineage projects. That resolves on
Windows and on case-*insensitive* macOS filesystems, but Linux cross-compiling resolves it against
MinGW's lowercase `windows.h` and fails. Sweep the whole dependency rather than fixing the one file
that broke — these arrive in clusters:

```bash
grep -rl '#include <Windows\.h>' . | while read -r f; do sed -i 's/#include <Windows\.h>/#include <windows.h>/g' "$f"; done
grep -rn '#include <Windows\.h>' . | wc -l     # must be 0
```

Expect an order of magnitude more hits than the single file that failed first (one sweep found 126).
Report it as an upstream portability bug, not a workaround.

**2. `internal compiler error: Segmentation fault` in a constexpr expansion — a compiler bug, not your code.**
MinGW's `13-win32` GCC segfaults expanding something like `std::to_array<uint32_t>({...256 entries...})`
in a `constexpr` context. Classify it correctly before touching anything: a real memory shortage looks
identical from the error text, so check `free -g` and OOM records first. If there is headroom, it is the
compiler.

**Diagnose the toolchain variant before rewriting any vendored code.** Ubuntu ships `-win32` and
`-posix` MinGW builds with independently-compiled GCC and libstdc++, and the `-win32` one is the one
that ICEs. Test the hypothesis in a single command instead of a reconfigure: take the exact failing
compile line from the log, swap the compiler binary and the output path, and run it.

```bash
CMD=$(grep -A2 'FAILED: .*<the failing .obj>' build.log | grep '^/usr/bin/x86' | head -1)
NEWCMD=$(printf '%s' "$CMD" | sed 's|-g++|-g++-posix|; s|-o [^ ]*\.obj|-o /tmp/test.obj|')
(cd <build-dir> && eval "$NEWCMD") && echo POSIX_OK
```

A clean object file proves it in one shot. Switching the toolchain file to `-posix` then fixed the
whole class at once — the earlier site I had already patched (replacing `std::to_array` with a plain
`constexpr T name[] = { ... };`) was **compensating for a broken compiler**, not fixing a real defect.
Three ICEs in three unrelated files is one broken toolchain, never three bugs; patch template code
only as a fallback after the variant is ruled out. Either way, never "fix" an ICE by changing the
data values or skipping the target.

Both belong in the tracked patch set (see below), not as edits to the build directory.

## Iterate one layer per cycle and expect several

A fresh cross-build fails as a sequence, one layer at a time: package provider →
host-tool discovery → cross zlib → generate step → dependency compile → Rust
artifact naming → Rust link → project compile → final link. Two layers commonly
sit inside "dependency compile" itself and appear only after hundreds of targets
have built: the shader-compiler/toolchain include wiring, then the dependency's
own portability bugs (case-sensitivity, ICEs). Each error names
exactly one layer; fix that one and re-run. Do not batch-guess downstream fixes
from an upstream error, and do not conclude the approach is unsound because the
sixth layer failed after the first five were fixed — progress is the error moving
deeper into the build.

Budget for the vendored compile: a graphics stack plus SPIRV tooling can be
several thousand ninja targets on a four-core host. Launch it tracked in the
background and poll progress lines (`[N/M]`) and `FAILED:` counts rather than
blocking a turn.

## Verification before claiming a Windows build

```bash
ninja -C build-win acgc
file build-win/bin/<App>.exe     # PE32+ executable (GUI) x86-64
```

Do not report a Windows build from a successful configure, a partial target
count, or the absence of errors so far. A configure pass proves only dependency
resolution. State the target count reached and whether an executable exists.
Capture the working command line, toolchain file, configure flags, every source
fix and every vendored patch in a `BUILDING_WINDOWS.md` in the repo — the next
reader must be able to reproduce it without re-deriving the eight failures.
