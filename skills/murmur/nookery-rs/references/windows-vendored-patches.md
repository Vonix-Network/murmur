# Re-applying the vendored patches

Every Dawn/abseil/DXC patch below lives in the **fetched** tree under
`build-win/_deps/…`, not in the repo. A clean reconfigure re-downloads and
re-extracts that tree, silently dropping all of them — the build then fails on a
defect that was already fixed, looking like a regression.

## The reliable procedure

1. Apply the fixes in the fetched tree as you discover them, and record each one
   immediately in `BUILDING_WINDOWS.md` (what file, what rule, why).
2. **Prove each fix reached the rule**, not just configure output:
   `grep -c '<the macro or path>' build.ninja`.
3. Before any `rm -rf build-win`, either re-apply from the notes or re-discover.
   Re-discovery costs a full 5,000-target rebuild cycle per missed patch.
4. A patch to vendored code is defensible only when it is a genuine upstream
   portability bug (wrong header case, MSVC-only macro, missing typedef). Never
   patch vendored code to hide a broken local toolchain — see the ICE rule in
   SKILL.md.

## Inventory

| Where | Defect | Fix |
|---|---|---|
| abseil `time_zone_info.cc` | `FOpen` gates the Windows branch on `_MSC_VER` only; otherwise uses `O_NONBLOCK`, absent in MinGW | extend guard to `__MINGW32__` |
| tint `utils/math/crc32.h` | `std::to_array` over 256 entries trips the `-win32` GCC variant | switch toolchain to `-posix`; if it recurs, use `constexpr uint32_t[]` |
| all of Dawn, ~126 sites | `#include <Windows.h>` with capital W resolves on Windows/macOS, not on Linux cross builds | lowercase to `<windows.h>` |
| `dxc/dxcapi.h` | pulls in `WinAdapter.h` (which defines `_Maybenull_`) only on the non-`_WIN32` path, but MinGW defines `_WIN32` | define `_Maybenull_` for `__MINGW32__` |
| `dxcapi.h` + `dawn/native/CMakeLists.txt` | DXC headers were reachable only through the built-DXC target | wire `third_party/directx-shader-compiler/src/include/dxc` into **both** `dawn_native` and `dawn_native_objects`, independent of `DAWN_USE_BUILT_DXC` |
| `d3d/d3d_platform.h` | includes `<DXProgrammableCapture.h>` unconditionally; that SDK header is not vendored | probe in CMake, define `DAWN_ENABLE_RENDERDOC` only when present |
| `d3d/D3DError.h` | uses `HRESULT` after `<winerror.h>`, which does not define it under MinGW | add `#include <wtypesbase.h>` first |
| dawn `CMakeLists.txt` (both) | `$<TARGET_PDB_FILE>` is MSVC-only | gate install on `MSVC` with a `WIN32` fallback |
| aurora `lib/system_info.cpp` | `#include <Wbemidl.h>` — MinGW ships lowercase | lowercase to `<wbemidl.h>` |
| aurora `lib/thread.cpp` | `SetThreadDescription` is absent from MinGW-w64 13 headers entirely, not merely unguarded | resolve via `GetProcAddress` on `kernel32`, call only when non-null |
| aurora `lib/card/DolphinCardPath.cpp` | `shlobj_core.h` exists only in the Windows SDK's split layout; MinGW has the combined `shlobj.h` | `#if defined(__MINGW32__)` → `<shlobj.h>`, else `<shlobj_core.h>` |
| dawn `native/CMakeLists.txt` (link list) | names MSVC import libraries literally (`user32.lib`) and lists `onecore_apiset.lib`, which MinGW has no equivalent for | use `user32`; append `onecore_apiset` only under `MSVC` |
| `dawn/native/Surface.cpp` via `DAWN_USE_WINDOWS_UI` | pulls C++/WinRT headers (`windows.ui.xaml.controls.h`, `windows.ui.core.h`) with no MinGW equivalent; Dawn defaults the option **on** for Windows | configure `-DDAWN_USE_WINDOWS_UI=OFF` (no source patch needed) |
| borealis `src/http/winhttp_common.hpp`, `src/io.cpp` | capital-W `<Windows.h>`, and `FileRenameInfoEx` (Win10 1607+ enum) absent from MinGW headers though `FILE_RENAME_INFO` exists | lowercase the header; `#define FileRenameInfoEx ((FILE_INFO_BY_HANDLE_CLASS)22)` under `__MINGW32__` |
| aurora `cmake/aurora_core.cmake` | links `wbemuuid.lib comsuppw.lib ntdll.lib DXGI.lib`; `comsuppw` has no MinGW equivalent | under `MSVC` keep as-is; otherwise `wbemuuid ntdll dxgi` |

**Submodules are a second class of patch location.** Edits inside `extern/aurora`
and `extern/borealis` are invisible to a commit in the parent repo and are wiped
by `git submodule update`. Export each as a patch file under
`cmake/patches/submodules/<name>-mingw.patch` (`git -C extern/<name> diff > …`)
and have the applier re-apply them when the submodule worktree is clean. If you
only patch `_deps`, a fresh clone reproduces nothing.

## Patching cost check

Before patching or enabling an expensive vendored feature, ask what it buys. `DAWN_USE_BUILT_DXC=ON` "works" but adds ~8,974 build references to satisfy three header lines, because Dawn only needs DXC *headers* at compile time and resolves `dxcompiler.dll` at runtime. Prefer the header-only route and measure with `grep -c '<dep>' build.ninja` before and after — a patch that multiplies the target count needs a strong justification.

## What is NOT a vendored patch

These are our own tree and belong in the repo, not in this list: the Rust
static-archive link shape on Windows, the `cargo rustc --crate-type staticlib`
invocation, `include/types.h`'s `<alloca.h>` guard, `include/m_quest.h`'s
bitfield storage unit, `pc/src/pc_assets.c`'s aligned allocator, the `mingw32`
entry-point link, and the toolchain file.
