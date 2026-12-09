# Verifying an editor/desktop-app MCP

Some MCP servers are a thin stdio shim in front of a **GUI application that hosts the real
endpoint**: an editor plugin listening on loopback. Blockbench + `blockbench-mcp` is the worked
example; the same shape applies to any Electron/Blender/GIMP-style integration.

## Why the usual gate is not enough

The server process starting proves nothing. `initialize` and `tools/list` succeed from a static
tool table **with the application closed**, and only then does every tool fail with
`Cannot reach <app> on http://127.0.0.1:<port>`. So `hermes mcp test` passing proves the adapter
is wired, never that the product works.

Two failure modes look identical from the client and must be separated by checking the app side:

| Symptom | App closed | App open, plugin not loaded |
|---|---|---|
| every tool | connection error | same connection error |
| `ss -ltnp \| grep <port>` | nothing | nothing |
| app plugin log | — | `Enabled N plugins` without yours |

Read the app's own plugin-load log and the listener before touching the MCP config.

## Gate sequence

### 1. Install the plugin where the app discovers it

Pull the plugin directory from the app bundle (Blockbench: `<userData>/plugins`, i.e.
`~/.config/Blockbench/plugins/`) rather than relying on a UI file-picker dialog. Confirm the
loader's filename convention — `<plugin_id>.js` — and that `<userData>` is the profile the owner
actually launches, not a throwaway one. For a Chromium-shell app `<userData>` is usually
`$XDG_CONFIG_HOME/<AppName>`; `<userData>/Preferences` is an Electron-store file, not the app's
own settings.

### 2. Pre-grant only the native modules the plugin requires

On first `require('net')` / `require('fs')` these apps raise a **native dialog**, so an
unattended launch stalls looking healthy while the port never opens.

Blockbench's store is `<userData>/plugin_permissions.json`:

```json
{ "blockbench_mcp": { "allowed": { "net": true, "fs": true } } }
```

Audit what to grant with `grep -on "require('[a-z_]*')" plugin.js | sort -u` first — grant the
observed set and nothing else. `path`/`crypto`/`zlib`/`buffer`/`stream` etc. are internal and
need no permission; only the `net fs process child_process https tls util os v8 dialog clipboard
shell` group is gated.

### 3. Launch headless with a working software GL stack

Under Xvfb, `--disable-gpu` alone produces `Error creating WebGL context` and the app never
finishes booting — the bridge never starts, which reads as a broken plugin. Working combination,
verified on Electron 43 / Blockbench 5.2.2 with no `/dev/dri` access:

```bash
LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe ./blockbench \
  --no-sandbox --disable-dev-shm-usage \
  --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader \
  --disable-vulkan --ignore-gpu-blocklist \
  --remote-debugging-port=9333
```

`/dev/dri/renderD128` permission warnings and `dri3 extension not supported` are expected and
harmless under this path. Extract an AppImage (`--appimage-extract`) to control the flags;
note the asar lives at `resources/app.asar`, not `usr/resources/app.asar`.

Keep every window off the owner's display by wrapping in
`xvfb-run -a --server-args="-screen 0 1400x900x24"`. Deliberately do **not** set
`XDG_CONFIG_HOME` — the point is to exercise the owner's real profile.

### 4. Add `--remote-debugging-port` at launch, not later

A GUI app offers no other way to inspect or drive its renderer, and you cannot attach a debugger
to an already-running window. Launch once with the port. Then `curl 127.0.0.1:9333/json/list`
for the page target, and evaluate expressions (an async IIFE works with `awaitPromise`).

### 5. Gate the endpoint: reachability, then guards, then a real write

```bash
curl -s http://127.0.0.1:8787/ping          # reachable, and reports app version
```

Then prove the loopback guards actually fire — a bridge that binds without them is reachable from
any browser tab on the machine:

| Probe | Expect |
|---|---|
| `Origin: https://evil.example` | 403 |
| foreign `Host:` header (DNS rebinding) | 403 |
| `Content-Type: text/plain` body | 415 |
| unknown action | `{"ok":false}` |

Then create real state and read it back **from the server side**, because a read-only probe
proves only transport:

```bash
curl -s -X POST $B -H 'Content-Type: application/json' \
  -d '{"id":"t","action":"get_status","params":{}}'
```

A write followed by an independent read-back is what proves the bridge reaches the live document.

### 6. Cold-restart, because a first-run load can mask a broken install

Kill the app and launch again. A plugin that loads only because you triggered it manually will
not survive this. Require the plugin-load log line and a fresh `/ping` on the second start.

```bash
pkill -f "squashfs-root/blockbench"; sleep 3
ss -ltnp | grep -E '8787|9333' || echo "ports free"
```

The listener belongs to the app process, so killing the app is the teardown. Confirm the ports
are actually free — a leftover listener makes the next probe pass against a stale instance.

## Driving the app when a capability has no tool

Reach into the app's own objects over CDP:

- **Load a local plugin file programmatically** without the confirm dialog:
  `await new Plugin(id).loadFromFile({ path, name }, false)` — the `false` suppresses it.
- **Plugin state** is a single localStorage entry, `StateMemory.<key>`;
  `StateMemory.save('<key>')` writes it. Read `StateMemory.installed_plugins` to confirm what the
  app will load next launch, and `Plugins.all.filter(p => p.installed)` for this run.
- **Persisted settings** are one `localStorage['settings']` object of
  `{key: {value}}`; probe it before assuming a setting has no default.
- **Writing files from inside a sandboxed plugin script** usually cannot use `require('fs')` —
  prefer the app's own file API (Blockbench: `Blockbench.writeFile(path, {content, savetype})`).

## Acceptance is the consumer path, not the editor path

Finishing with a green editor-side probe is half a result. Close the loop through the client the
user will actually use: a fresh agent session that calls the namespaced tool (`mcp__<server>__*`)
and reports the raw result, and for a write-capable surface, one real write whose effect is read
back independently. Then report the two facts separately — endpoint verified, client surface
verified — because a fresh subprocess proves its own route only.
