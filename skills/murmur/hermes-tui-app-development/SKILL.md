---
name: hermes-tui-app-development
description: Build and ship terminal (TUI) apps in Go or Rust.
license: MIT
author: Venix Agent
version: 1.0.1
category: software-development
---

<!-- provenance: hermes-oro:software-development/hermes-tui-app-development sha256:06f4cfa3bf3d608b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Terminal (TUI) application development

## When to Use

Load this when the task is to build, extend, test, or package a **terminal**
application — Bubble Tea / Go TUIs, Rust / ratatui consoles, CLI-to-TUI tooling,
credential or panel managers, verified downloaders, and their cross-platform
release artifacts (`.deb`, raw `.exe`). For windowed GUI apps
(Tauri/Electron/Wails) use `desktop-app-scaffolding` instead.

Framework selection is not the deliverable: the rules below are about geometry,
state ownership, and proof of a running app, and they hold for any framework. Read
the installed framework source for its exact surface (see Build procedure step 3)
rather than assuming a Go-era API shape.

Related: `pterodactyl-mcp-file-effectors` and `pterodactyl-game-server-ops` (panel APIs), `production-static-artifact-publishing` (publishing).

## Always-on rules

- **Verify library API against the installed module source, not memory.** TUI frameworks change signatures between majors; read `$(go env GOMODCACHE)/<mod>@<ver>/*.go` for the exact interface, type, and helper before writing code. Grep the module for `type Model interface`, the key/event structs, and `func NewX` helpers.
- **Run the app under a real PTY before claiming it works.** Compiling is not running: TUI frameworks only exercise their render/update path with a terminal attached.
- **`script -qec "cmd" /dev/null` is NOT the PTY harness for an alternate-screen app.** The framework switches to the alternate screen and restores it on exit, which ERASES everything drawn, so the captured file comes back containing only `Script started`/`Script done` — indistinguishable from a silent crash. Use a live reader that owns a `pty` pair, sets `TIOCSWINSZ` before spawn, and reads the byte stream WHILE the process is alive. `scripts/pty_smoke.py` is that harness.
- **A de-ANSI'd byte stream is not the rendered screen.** Emitting `\n` for every escape sequence destroys cursor addressing, so a correct layout reads as scrambled and a scrambled layout can read as correct — and any layout judgement made from it is worthless. Feed the stream through a cursor-addressed grid (interpret `CUP`/`ED`/`EL` and `SGR` into a `rows × cols` cell array) and assert on the final grid. This is the difference between "it looked broken" and knowing.
- **No silent plaintext.** Any credential/secret the app stores must be encrypted at rest, and a test must prove the secret string does not appear in the raw file.
- **Bytes on the wire are unverified until re-hashed on disk.** A download is only good when the byte count matches the source manifest AND the on-disk digest matches the streaming digest. Write to `.part`, promote atomically; never clobber the only copy.
- **State the honest limit of code protection.** Native binaries are obfuscable (strip symbols, garble) but NOT unviewable. Never promise a distributable binary the user "cannot view"; the real answer is server-side logic + a thin client. See `references/code-protection-and-signing.md`.
- **An operator console must resolve configuration the same way the SERVICE does, or it reports fiction.** A console launched from a shell sees the shell's environment; a systemd unit sees its `EnvironmentFile=` set. Checking only `std::env::var` / `os.environ` therefore shows a working credential as missing and can mark a healthy deployment unready — and the operator's reasonable response is to re-enter a secret that was never absent. Enumerate the unit's `EnvironmentFile=` paths (do not hardcode one), resolve process-env-first-then-files so a deliberate export still wins, and **report the source alongside the state** (`set (env file, 29cc5ced)`) rather than a bare boolean. When the answer is negative, name every file consulted. Verify the fix from a bare shell AND against the unit's real environment; a check that only passes under `systemctl` is not fixed.
- **A console that can WRITE a credential needs append-one-line discipline, not a file rewrite.** Config holds env-var NAMES; values live in one 0600 file. On write: back up first and abort if the backup fails, replace only the matching line, preserve every other line byte for byte, write to a temp file in the same directory, set the mode, then rename. Never render the value back — show a short non-reversible fingerprint so an operator can tell two keys apart. A whole-file rewrite from a TUI is how a stray edit silently drops a working credential, and a crash mid-write must not leave a truncated env file that takes the service down. Test: other keys survive, an existing key is replaced in place rather than duplicated, mode is 0600, backup exists, empty value refused.
- **`garble -tiny` WITHOUT `-literals`, always.** `-literals` encrypts string literals and emits a self-decrypting shape that AV heuristics flag as a packed loader; it produced a real `Trojan:Win32/Gracing!` detection and ~3x binary size while adding no real protection. Ship a Windows binary with a version resource and application manifest so it carries a concrete publisher identity. See `references/windows-av-false-positives.md`.
- **Never claim an AV or SmartScreen problem is fixed from Linux.** You cannot run Defender from WSL. Prove build shape (0 packed-loader blobs, 0 leaked symbols, console subsystem, embedded metadata) and state that the Defender verdict needs the owner's Windows machine.
- **Test the model, not the terminal.** Drive the framework's update loop directly in tests (construct the model, feed key/size messages, assert state and rendered content). Faster and more rigorous than screenshotting a PTY.
- **Treat terminal geometry as a contract.** For every owner-facing screen, assert that visible lines fit the requested width and that bordered panels keep identical left/right edge positions on every line; checking only total line lengths misses displaced multiline borders.
- **Assert ROW INTEGRITY and VALUE COMPLETENESS, not just line length.** A line-length check passes happily while a table cell wraps (one row split across several lines, pushing every later row down) or clips (a long id rendered one character short). Assert that N data rows occupy exactly N consecutive lines, and that each expected value appears in full rather than truncated. Both failures below were found only this way.
- **Review a width matrix, not one screenshot.** Render every screen at wide, normal, and narrow PTY sizes (for example 140, 120, 110, 100, 80, 70, and 55 columns) and inspect the resulting GRID (see the cursor-addressed reader above), not a stripped byte stream. Narrow terminals must reflow, truncate, or collapse columns deliberately rather than being silently treated as wider — assert that a dropped column is genuinely gone rather than merely clipped.
- **Reserve the footer before laying out the body.** Help and status rows are content: compute their wrapped height from the measured width and subtract it from the body constraint, so a long status message cannot push the shortcut row off-screen. A footer that renders at the last row is easy to miss in a truncated dump — read the final row deliberately.
- **The footer must name the keys THAT screen answers to. An unadvertised key does not exist.** A console can ship full CRUD — add, remove, cycle, edit — and be reported as "there's no way to do any of that" because the fallback help arm printed only `tab next · ↑↓ move · q quit`. Per-screen match arms, each listing its own bindings, are the requirement; a catch-all `_ =>` that swallows a whole screen's actions is the bug. Test it: assert that each screen's help string contains the verbs its keys perform (`a add`, `d remove`, `enter edit`, `cycle`), and verify that test FAILS when the generic arm is restored — otherwise it proves nothing. The same rule applies to any hint text a user reads to discover capability; undocumented is indistinguishable from unimplemented.
- **A single-letter action key bound globally makes that letter untypeable everywhere.**
  `h`/`l` (and `j`/`k`) as move/cycle shortcuts inside a form mean an operator typing
  `https://…` into a URL field produces `ttps://…` — they press `h`, nothing appears, and
  they reasonably conclude the field is dead or the console is broken. Scope letter keys
  to the surface where they mean something (cycle only on a CHOICE field; type the
  character everywhere else) and leave arrows as the always-available alternative. Then
  test it through the REAL key path: an earlier test that called `push_char` directly
  bypassed key handling entirely and could never have caught this. Drive the same
  `apply_key`/`Update` entry point production uses, assert the exact resulting string,
  and prove the test fails by restoring the global binding.
- **A settings registry entry is not a rendered setting.** Adding keys to the editable
  registry (the list the console iterates) makes them *reachable*; a separate value
  lookup (a `current_value`-style match) is what supplies what each row DISPLAYS. Miss
  the second and every new key renders as an empty cell — which reads to the operator as
  "this feature is not supported", not "this key is unset". An empty value is legitimate
  for an optional field, so you cannot catch it by asserting non-empty; instead assert
  that every registry key has a branch in the value lookup, and prove it by deleting the
  new branches and watching the test name them. When a feature "does not exist" in a
  console that already supports it, check the registry and the lookup before the config
  file.
- **Setting a mode is not a prompt. The buffer must be DRAWN.** An input mode plus a status line saying "type NAME=value" with no code rendering the buffer is an invisible prompt: the operator types and sees nothing, and reports the console as dead. Every mode that collects keystrokes needs a rendered input row, and the footer height must gain a row for it — drawing the prompt OVER the status line hides the status, and over the help row hides the instructions for the prompt being typed into. Test the RENDERED string, not just the state: assert the typed characters appear in the line the renderer builds, and drive a real PTY once to confirm the row exists on screen.
- **A prompt collecting more than one value needs a FORM SCREEN, not a delimited footer line.** A single footer row asking for `model|api_mode|base_url|key_env` is one typo away from rejecting everything, cannot show which field is wrong, and scrolls off a narrow terminal. Multi-field input gets a full screen: one row per field, visible focus marker, per-field help under the form, and validation that NAMES the offending field. Validation failures keep the operator IN the form with everything typed intact — bouncing back to browse loses their work and reads as a crash.
- **Enumerate choice fields as cycles; never accept them as free text.** A free-text field where a fixed vocabulary belongs lets an operator type `chat-completions` (hyphen) and produce a spec the builder silently skips, so they believe a value was accepted. Drive it from the same constant the consumer validates against, cycle with space/arrows, and assert every value in the vocabulary is reachable and wraps.
- **Editing a list entry REPLACES IN PLACE; adding appends. Never conflate them.** An edit that appends leaves the old spec in the list and moves the corrected one to the end — which, in an ordered fallback chain, is a different routing order than the operator chose. Load the existing value into the form, remember which entry it came from, and replace at that index. If the entry has vanished (edited elsewhere), REFUSE with a reload hint rather than appending a duplicate of the same route. Test the middle-entry case so order preservation is actually proven.
- **A dotted-path config writer must resolve the FULL path, not just the last segment.**
  A writer that splits `a.b.c`, then matches any `c:` line inside the top-level `a:`
  block by indentation-blind scanning works only while every key is two levels deep. The
  moment a nested section exists (`voice.tts.voice`), it writes `voice:` directly under
  `voice:` — producing `voice.voice`, a key the parser ignores, so the edit reports
  success and changes nothing. Track the open map headers and their indents to resolve
  the real path, and support creating a missing nested key under its existing parent and
  a whole missing block from scratch. Test all four cases: replace an existing nested
  key, create a missing nested key, append an absent section, and round-trip a two-level
  key with its comments intact. The `skip_while`-style header-stripping cousin of this
  bug: draining a leading run of header lines stops at the first gap, so a page carrying
  `One fact:` and `Search terms:` but no `Aliases:` leaves the keyword list glued to the
  content — filter by prefix instead of draining a run.
- **Mask a secret value in the prompt while showing its NAME.** The operator needs to see `CELERIS_API_KEY=` to know what they are setting, and must never see the value: rendering it puts the credential in the screen, the terminal scrollback, and every screenshot taken while asking for help. Show the name, mask the value to one `*` per character so it is visibly non-empty, and assert the raw secret does not appear anywhere in the captured output stream.
- **Mouse support: record hit geometry DURING DRAW; the renderer is the source of truth.** A click is a screen coordinate and only the layout knows what is under it, so the render pass records `(row → index)` and `(column range → tab)` mappings into the app. That means `draw` takes `&mut App`, which is correct rather than a smell: it is reporting where it drew. Enable capture with `EnableMouseCapture` and disable it on exit even when the loop errors — otherwise the operator's terminal keeps mouse reporting after the app is gone. Handle `Event::Mouse` BEFORE the key path and `continue`: a scroll event is not a keypress, and routing it into the key handler moves the selection twice per wheel tick. Keep the surface narrow (select, click-tab, wheel) rather than imitating a GUI.
- **Pathological states are reachable only through the UI, so drive the UI.** Modes gated behind a tab guard (`begin_*_prompt` returns false off-tab) silently exercise nothing when a test opens them from elsewhere; a test that "passed" against an unpainted prompt was testing an inactive mode. Set the tab the production key handler would have set, and assert the entry point's return value.

## Build procedure

1. **Toolchain.** Confirm the language toolchain is present and meets the framework's minimum; install from the official tarball into `~/.local` when absent. Pin the framework modules explicitly (`go get <module>@latest`) and read `go.mod` back.
2. **Lay out by responsibility:** `cmd/<app>` (entry, flags, signals), plus `internal/` packages for crypto/vault, storage, domain client, transfer engine, entitlement, and `internal/tui` (views). Keep the provider/domain client behind an interface so UI and storage never depend on one vendor.
3. **Probe the framework surface first.** Before writing views, dump the module's `Model` interface, `View` return type, key-message type, and program options. v2-era Bubble Tea returns a `tea.View` (with a `.Content` string field), not a bare string — code written against v1 will not compile.
4. **Build the crypto/vault + storage layer with tests before the UI.** Prove round-trip, wrong-passphrase rejection, tamper detection, and file mode. Atomic write = temp file in the same dir → chmod 0600 → fsync → rename.
5. **Implement the domain client against a mock server in tests.** Assert auth header, pagination, and that a non-HTTPS or unsafe URL is rejected.
6. **Implement the transfer/download engine with verification tests.** Cover: size match, hash mismatch, existing-destination refusal, overwrite, resume from `.part`, and scheme rejection.
7. **Write the TUI last**, routing each screen through one root model with a screen enum and per-screen sub-models. Add render-contract tests for every screen and width matrix before visual handoff; then run the full suite and a real PTY smoke test.
8. **Package.** A build script producing stripped/obfuscated binaries per OS/arch plus a `.deb`. Verify each artifact with `file`, `nm`, and by executing it.
9. **If the owner asks to port the app to another language** (commonly Python), give the honest trade before building: native binaries ship no readable source, whereas interpreted languages ship bytecode that decompiles back to near-source; bundled EXE stubs (PyInstaller/Nuitka) are themselves a top AV false-positive source and are far larger. State the trade and let the owner decide — do not silently rebuild in a language that breaks the protection they asked for.

## Pitfalls

- **A Bubbles `list.Model` built with nil items panics on first `SetSize`** (nil internal paginator). Always pass a non-nil item slice (`list.New([]list.Item{}, ...)`) and initialize every sub-model up front so an early `WindowSizeMsg` cannot touch a zero-value model. Guard resize against degenerate sizes.
- **A TUI without a TTY returns "could not open /dev/tty"; that is correct behavior, not a bug.** Test logic via the model; only use a PTY for a boot smoke test.
- **Center multiline Lipgloss output line-by-line.** A helper that prefixes one indentation string to a multiline render moves only the first line, so the top border separates from the side and bottom borders; use a block-centering helper and assert corner coordinates.
- **Budget widget padding and borders when sizing tables.** Bubbles table columns include visible cell padding, so summing declared column widths alone can still overflow the terminal; measure rendered output and collapse low-value columns at narrow widths.
- **Size a table's content columns with a hard LOWER bound (`Min`), and truncate every cell to its column.** A flexible (`Min`/percentage) column granted less than its content makes the cell WRAP, which breaks one row across several lines and shifts everything below it. Give measured content columns `Min(content)` so the framework cannot shrink them, allow exactly one flexible column (a URL or description), and truncate each cell to that budget rather than trusting the layout to clip.
- **A table's `highlight_symbol` silently consumes columns from the FIRST cell.** It reserves width the constraint list never shows, so the first cell renders short — an index `P0` became `P` and a 19-character id became 18. Draw the cursor marker as data inside the cell (and keep `row_highlight_style` for the selected-row fill) instead of using a symbol column.
- **Column padding is invisible in the constraint list, so do not hand-compute it twice.** If padding arithmetic is needed at all, verify the rendered result at two widths; the cheaper and more robust route is the `Min(content)` + truncate pattern above, which needs no padding arithmetic.
- **Wrap a list of composite items per ITEM, not per character.** A chain or route list rendered through a word-wrapping paragraph splits a URL or identifier across lines and stops being readable, defeating the screen's purpose. Emit one line per item.
- **Do not fake a wide terminal for narrow windows.** Use the actual `WindowSizeMsg` width, with only a small minimum guard for uninitialized startup; otherwise headers, footers, help rows, and tables clip while tests appear to pass.
- **Wrap footer and instructional copy as layout, not as an afterthought.** Shortcut rows and help text are content that must reflow or truncate per width; reserve vertical space for the footer after wrapping so it cannot attach to the previous panel or run off-screen.
- **Do not feed keys by piping into the binary under `script`.** Scripted stdin is not reliably consumed by the framework's input reader; drive the model in Go tests instead.
- **Guarded lint on a single file reports phantom "undefined: X" for symbols in sibling files.** It is a single-file vet artifact; trust `go build ./...` and `go test ./...`.
- **Assert rune counts, not byte lengths, for strings containing multi-byte runes** (ellipsis, box-drawing). `len("a…")` is not 2.
- **`install -Dm644 README.md ...` fails the whole packaging step if the file does not exist.** Create every file the packaging script references (README, LICENSE, man page) before running it.
- **Garble rebuilds the whole dependency tree and can exceed a foreground timeout.** Run the release build as a tracked background job.
- **Verify the SHIPPED artifact, not an intermediate build.** Re-running the release script overwrites `dist/`; an earlier notification or a stale timestamp can describe a build that is no longer on disk. Check `ls -l --time-style=+%H:%M dist/` and the hash of the exact file you are about to hand over.
- **`dpkg -i` is not implied by building a `.deb`.** Building an artifact installs nothing, anywhere. When the owner asks whether something is installed, check the live system (`which`, `dpkg -l`, the target path) rather than assuming the build step did it.
- **A build that succeeds is not a working app.** The panic in this class was found only by launching under a PTY, never by compiling.

## References

- `references/pty-harness-and-table-geometry.md` — the live-PTY capture harness, the cursor-addressed grid reader, and the row-integrity/width-matrix assertions that catch wrapping and clipping.
- `scripts/pty_smoke.py` — runnable PTY smoke test: spawns a TUI, sets window size, reads while alive, sends keys, asserts on the real grid.
- `references/bubbletea-v2-api.md` — v2 surface: Model/View/Cmd, key struct, program options, module paths.
- `references/verified-download-engine.md` — the .part/promote/re-hash transfer pattern in full.
- `references/code-protection-and-signing.md` — what obfuscation actually achieves and how to sign Windows binaries.
- `references/windows-av-false-positives.md` — the `-literals` AV trap, version-resource/manifest embedding, PE verification probes.
