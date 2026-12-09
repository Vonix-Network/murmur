# Windows portability defects in our own tree

Genuine bugs, not workarounds. All are in repo-owned files (not vendored), so
they live in commits rather than `cmake/patches/`.

## CMake / link shape

1. **`$<TARGET_PDB_FILE>` gated on `WIN32`.** It exists only for MSVC; MinGW puts
   DWARF inside the PE. Gate debug-symbol install on `MSVC` with a `WIN32`
   fallback.

2. **Rust images consumed as shared libraries.** MinGW will not link a DLL with
   unresolved imports, and both `nookery-audio` and `nookery-runtime` reference
   host seams (`nookery_audio_host_*`, `pc_audio_process_frame`, the runtime
   callback table) that live in the executable. Build them as **static
   archives** on Windows and link them in — no linker suppression, no weak
   symbols, no stubs. Declare the imported target `STATIC` too, since CMake
   otherwise looks for an import library that a `.a` does not have.

3. **`crate-type = [cdylib, rlib, staticlib]` attempts the cdylib on every plain
   `cargo build`,** and the cdylib cannot link on Windows. Use
   `cargo rustc --lib --crate-type staticlib`.

4. **The MinGW GUI link needs an entry point.** `WIN32_EXECUTABLE TRUE` passes
   `-mwindows`, which expects `WinMain`, but the host defines plain `main()`.
   Link `mingw32` (its `main` shim supplies `WinMain` and calls `main`), or
   clear `WIN32_EXECUTABLE` for a console binary. Symptom: `undefined reference
   to 'WinMain'` at the very last link. Verify the outcome with `file
   bin/Nookery.exe` → `PE32+ executable (GUI) x86-64`, not by the flags passed.

## Headers and language

5. **`<alloca.h>` for every non-MSVC compiler.** MinGW has no such header; it is
   in `<malloc.h>`. Guard on `__MINGW32__` as well.

6. **`include/m_quest.h` bitfield storage unit — this one corrupts save files.**
   `_Static_assert(offsetof(mQst_base_c, time_limit) == 0x02)` fails because GCC
   allocates a **four-byte** storage unit for `u32` bitfields, pushing the field
   to `0x04` and breaking the on-disk save layout. The 16 declared bits exactly
   fill a `u16`, so the MSVC branch's `u16` form restores offset `0x02` and size
   `0x0C`; extend that branch to `__MINGW32__`.

   **A save/disk-layout `_Static_assert` that fires is a data-corruption
   finding, never a "MinGW quirk" to silence.** Do not relax the assertion.
   Prove the corrected struct with a compiled probe printing `offsetof` and
   `sizeof`, and state both numbers — by inspection you cannot distinguish a
   2-byte shift from a correct layout.

7. **Aligned allocator absent on MinGW.** No `aligned_alloc` (C11) and no
   `posix_memalign` in the `-win32` CRT. Use the MSVC-compatible
   `_aligned_malloc(size, alignment)` — and **pair it with `_aligned_free` in the
   matching free path**. Switching the allocator while leaving `free()` on the
   free side is heap corruption that only shows on first use; grep for the free
   counterpart whenever you change an allocation primitive.

8. **A Win32 API MinGW never declares is resolved at runtime,** not stubbed and
   not dropped: `SetThreadDescription`, `FileRenameInfoEx` class constants.
   `GetProcAddress(GetModuleHandleW(L"kernel32.dll"), ...)` and call through the
   pointer only when non-null. The feature stays live on modern Windows with no
   fake implementation; deleting the call site and writing an empty no-op are
   both strictly worse than a guarded lookup.

9. **Case and split-header differences are distinct problems.** `Windows.h` →
   `windows.h` is a case fix; `shlobj_core.h` → `shlobj.h` is a *different
   filename* and a global lowercase sweep will not fix it. Guard it per
   toolchain with `#if defined(__MINGW32__)`.

10. **MSVC import-library spellings hardcoded in a CMake link list fail at the
    final link only.** A dependency writing
    `target_link_libraries(x PRIVATE user32.lib onecore_apiset.lib)` works under
    MSVC, because CMake rewrites `foo.lib` to `-lfoo` *for MSVC only*. MinGW
    receives the literal filename and the linker stops with
    `cannot find -lonecore_apiset`. Two separate problems in one line:

    - the **`.lib` suffix**, fixed by using the portable name (`user32`) so
      CMake maps it correctly for both toolchains;
    - `onecore_apiset` itself, which is a Windows-SDK **API-set stub** with no
      MinGW equivalent — its symbols come from the normal `kernel32`/`user32`
      import libraries there. Append it only under `if (MSVC)`.

    Expect this class to surface only after hundreds of objects compile, since
    it lives in the link step of a large vendored target. Strip the enormous
    link command down to its short diagnostic lines (`awk 'length($0) < 300'`)
    before diagnosing — the real message is buried under an argument list.

11. **A build step with one `OUTPUT` and a second produced artifact needs
    `BYPRODUCTS`.** A custom command emitting `foo.dll` also emits
    `libfoo.dll.a`; without `BYPRODUCTS` Ninja fails with
    `missing and no known rule to make it` naming the sibling. Derive the sibling
    path with `get_filename_component(<OUTPUT> DIRECTORY)` rather than
    recomputing it from a base directory variable — the recomputation drops the
    target-triple subdirectory on a cross build and yields a plausible path that
    does not exist.
## Shipping

Debug builds carry DWARF and are enormous — a Dawn DLL reached **1.14 GB**, the
.exe 372 MB. Before packaging:

- `x86_64-w64-mingw32-strip --strip-debug -o <out> <in>` on the exe and each
  large DLL; confirm with `file` that the PE is still valid
  (`PE32+ … (stripped to external PDB)`).
- **Ship the runtime DLLs beside the exe and prove closure.** Enumerate with
  `x86_64-w64-mingw32-objdump -p <exe> | grep 'DLL Name'`, subtract Windows
  system DLLs, and require every remainder to exist in the folder. Expect
  `libstdc++-6.dll`, `libgcc_s_seh-1.dll`, `libwinpthread-1.dll`, plus
  `SDL3.dll`, `nod.dll`, the Dawn DLL, and the game `res/` tree.
- Emit `SHA256SUMS`, then zip: a 1.5 GB build tree becomes ~36 MB.
- **A built exe is not a running exe.** Without Wine there is no execution
  evidence: report the PE header and import closure as what you verified, and
  state plainly that it has never been launched.
