# Native desktop build and visible preview

Use this recipe for headless capture of a native Rust app or an explicitly requested visible GTK/Tauri preview. It describes development operations, not release readiness or a tested Windows/macOS installer.

## 1. Establish the build boundary

Read the desktop Cargo manifest and every binary entrypoint; inspect Tauri configuration only for a Tauri target. Identify the default runnable UI separately from optional feature-gated shells and probe-only binaries. For an as-is capture, build the default UI with `cargo build --locked -p <package> --bin <binary>` from the pinned tree. A dependency error on an optional GTK bindings target does not block a default app that loads the installed runtime library dynamically. Preserve the existing GTK implementation if developing a webview successor in an isolated Git candidate.

If the main workspace contains GTK4 and the Tauri host requires a different native dependency graph, use a deliberately documented packaging workspace and its own lockfile. Keep the existing Rust engine as a separately built same-release sidecar; do not introduce a second agent implementation. This is an intentional build boundary, not permission to create another canonical project lineage.

Inspect native prerequisites before building:

```text
terminal(command="pkg-config --modversion gtk+-3.0 libsoup-3.0 webkit2gtk-4.1", workdir="<candidate>", timeout=15)
```

On an Arch-family development host, the verified official-package setup command for the webview dependency is `sudo -n pacman -S --needed --noconfirm webkit2gtk-4.1`. Use only where host maintenance authority permits and do not bypass a credential prompt. Verify the installed library with `pkg-config`; package-manager completion is not application readiness. Never bake a missing dependency into a permanent claim that webviews cannot run.

## 2. Stage real assets before native compilation

Provide an original RGBA application icon at the configured path. Tauri `generate_context!()` may look for `icons/icon.png` even with an empty bundle icon list, so validate this input before an expensive native build. PNG/ICO/ICNS were successfully generated from one original raster design with Pillow; generate platform variants as needed, never copy third-party branding.

Stage the exact engine binary with its target-triple suffix and independently computed SHA256. Keep the build receipt separate from a signature or release-acceptance claim. Do not stage a fake binary to get past the bundler. For packaging across platforms, choose supported host targets rather than forcing Windows, Linux and macOS installer formats in one host build.

## 3. Run the correct gates

The tested packaging workspace supports these commands when it exposes a GUI-independent lifecycle library and a default native desktop feature:

```text
terminal(command="cargo test --no-default-features", workdir="<desktop-workspace>", timeout=60)
terminal(command="cargo build --locked", workdir="<desktop-workspace>", background=True, notify=True)
```

Use an owned `CARGO_TARGET_DIR` and durable logs. First-run dependency builds belong in the detached job. Exit0 from core tests does not prove native compilation; preserve each gate's separate result.

For a real runtime smoke test, pass an exact Zeon executable and a new, nonexistent disposable profile to the project's engine-smoke example:

```text
terminal(command="cargo run --no-default-features --example engine-smoke -- <exact-engine-binary> <new-disposable-profile>", workdir="<desktop-workspace>", timeout=60)
```

Require authenticated startup, repeated-start reuse of the same owned PID, stop/reap and idempotent stop. Remove only that test profile. A public health200 is not an ownership proof; the successful implementation checked a protected route with a fresh bearer and verified rejection of a wrong bearer. Never expose that bearer in a URL, frontend storage, or owner-facing log.

Check callback types against the installed Tauri API. `Builder::on_page_load` supplies a `Webview`; use `webview.window()` for native window visibility/size methods instead of assuming a `WebviewWindow` callback.

## 4. Separate headless testing from an owner preview

Use a virtual display and isolated XDG directories for tests. The verified Arch-family setup is `sudo -n pacman -S --needed --noconfirm xorg-server-xvfb xorg-xauth`; detect `xvfb-run` before depending on it. Do not claim the headless native UI probe passed merely because these prerequisites are installed.

For a screenshot-only request, launch `Xvfb -displayfd <inherited-fd> -screen 0 1600x1050x24 -nolisten tcp` from a Python coordinator and wait for the allocated display number. Pass only that `DISPLAY`, `GDK_BACKEND=x11`, `GSK_RENDERER=cairo`, and disposable state directories to the GTK app's isolated environment. After the view maps, use `xdotool search --onlyvisible --name <title>` on that private display and capture the owned window with `import -window <window-id> <frame.png>`. Read back PNG dimensions and inspect the pixels; a window-mapping probe is not a main-screen capture. Test connected, disconnected or connection-refused states through the app's real options and a disposable endpoint; do not add a GUI to produce a missing screen. Close only the two processes the coordinator started.

For an explicitly requested visible preview, discover `DISPLAY`, `XDG_RUNTIME_DIR` and the session bus from the current environment rather than hard-coding a display. Keep the real session bus/runtime directory, but give the app owned `XDG_DATA_HOME`, `XDG_CONFIG_HOME` and `XDG_CACHE_HOME` paths. Launch the built executable with `subprocess.Popen(..., start_new_session=True)` and redirected logs from a detached persistent launcher. Save the PID and phase immediately before calling optional observation tools.

Do not auto-start the engine, import credentials, claim the operator's deployment or use their existing CLI home just to display the connection launcher.

## 5. Verify the exact visible window

Check `xwininfo` and `xprop` availability before launch. On Arch-family hosts, the verified setup command is `sudo -n pacman -S --needed --noconfirm xorg-xwininfo xorg-xprop`; install only within approved maintenance scope.

Use the following verified X11 queries through `terminal`/a small Python subprocess coordinator:

```text
xwininfo -root -tree
xprop -id <window-id> _NET_WM_PID
xwininfo -id <window-id>
```

Parse the results locally and retain only the owned app's metadata. Match `_NET_WM_PID` to the launched PID and `/proc/<pid>/exe` to the exact candidate binary. Require `Map State: IsViewable` and nonzero width/height before reporting the preview open. Window titles are not identity: GTK and Tauri may both be called Zeon, and a webview can change its title after loading.

If the launcher exits after spawning but before recording verification, recover the PID by exact executable-path matching and repeat these read-only window checks. Do not automatically rebuild/relaunch or kill a window based on title alone. On non-X11 platforms use the appropriate native equivalent; these queries are not a Wayland/macOS/Windows validation recipe.

## 6. Report precisely

State toolkit, candidate executable/window proof, isolated versus real profile, and whether the surface is only a connection launcher or a tested engine console. Leave a requested owner preview open. Distinguish source implementation, build success, visible-window proof, functional integration, platform packaging and release acceptance. Do not call Tauri inherently lagless or infer Windows support from a Linux build.
