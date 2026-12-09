---
name: hyatlas-memory-setup
description: Install and operate HyAtlas v4 memory for Hermes.
license: MIT
author: Venix Agent
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/hyatlas-memory-setup sha256:4e6eb3f5d69bf2ff; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# HyAtlas v4 Memory for Hermes

Install, configure, and operate the HyAtlas memory provider. HyAtlas is a 7-layer
memory server (`hyatlas-go`, pure Go, Apache-2.0) plus a Hermes plugin that is a
thin HTTP client. It is **additive**: built-in `MEMORY.md`/`USER.md` keep working
exactly as before. Only one external provider can be active at a time.

## When to Use

- Installing or reconfiguring HyAtlas as the Hermes memory provider.
- Diagnosing "provider configured but nothing is remembered".
- Deciding between `lite`, `pro`, and `ultra`.
- Auditing the plugin before install on a box that handles credentials.

## Critical facts before you start

1. **Two parts, and the plugin does not ship the server.** `hyatlas-go` is a
   separate binary (release asset ~160-180 MB, carries the BGE embedding model
   and onnxruntime via build tag `embedded`). Without it the plugin is inert.
2. **A source build is usually wrong.** It needs Go 1.26+ AND a C compiler
   (onnxruntime-go uses cgo) and then downloads ~133 MB of model plus the
   onnxruntime shared library. Prefer the prebuilt release asset.
3. **HyAtlas does NOT raise the 2,200-char memory budget.** The built-in store is
   a fixed system-prompt budget by design. HyAtlas adds a searchable archive
   alongside it. Do not promise it fixes capacity pressure; the fix is to demote
   history-style entries to the provider and keep only prompt-critical facts in
   `MEMORY.md`.
4. **The server has no authentication.** It is guarded by a local-request check
   (Host/Origin must be loopback or an IP literal, or listed in
   `HYATLAS_ALLOWED_HOSTS`, plus `Sec-Fetch-Site` cross-site refusal). Keep it on
   loopback. Never bind it to a public interface.

## Procedure

### 1. Audit before install (cheap, and required on credential-bearing hosts)

```bash
git clone --quiet https://github.com/tuancookiez-hub/HyAtlas-Memory /tmp/hyatlas-audit
cd /tmp/hyatlas-audit
git rev-parse HEAD          # must match the pinned SHA in the plugin catalog
grep -rnoE 'https?://[a-zA-Z0-9./_%:?=&@-]+' --include='*.go' . | grep -v _test | sort -u
grep -rnE 'exec\.Command|os\.StartProcess|base64\.StdEncoding\.Decode' --include='*.go' . | head
```

What clean looks like: only two non-test Go files contain URLs — `llm.go`
(the repo URL in a comment) and `server.go` (the Nous Portal endpoint as a
*suggested* default in a warning string). The plugin's own `process.py` is the
only place that spawns a process, and only `[binary]` from config — no shell.

Dependency surface is tiny and worth checking: only `philippgille/chromem-go`
and `yalue/onnxruntime_go`.

### 2. Verify the release binary digest

The GitHub API publishes a sha256 per asset. Capture it and check it:

```bash
curl -fsSL https://api.github.com/repos/tuancookiez-hub/HyAtlas-Memory/releases/tags/v4.5.0 \
 | python3 -c "import sys,json;d=json.load(sys.stdin);[print(a['name'],a['digest']) for a in d['assets']]"
```

Then download and verify before installing:

```bash
mkdir -p ~/.hyatlas/bin && cd ~/.hyatlas/bin
curl -fsSL --retry 3 -o hyatlas-go \
  https://github.com/tuancookiez-hub/HyAtlas-Memory/releases/download/v4.5.0/hyatlas-go-v4.5.0-linux-amd64
echo "<digest-from-api>  hyatlas-go" | sha256sum -c -   # expect: hyatlas-go: OK
chmod +x hyatlas-go && install -m 755 hyatlas-go ~/.local/bin/hyatlas-go
```

The 164 MB download can exceed a foreground timeout; run it as a background
process and wait on it rather than re-running.

### 3. Run the server as a user service (loopback, lite)

Do NOT use the upstream `scripts/install.sh` on a host you care about: it probes
with a stub embedder and it will try to ask onboarding questions on `/dev/tty`.
Install the binary yourself and write the unit:

```ini
[Service]
ExecStart=/home/<user>/.local/bin/hyatlas-go
WorkingDirectory=/home/<user>/.hyatlas
Environment="HYATLAS_GO_HOST=127.0.0.1"
Environment="HYATLAS_GO_PORT=19528"
Environment="HYATLAS_GO_DATA=/home/<user>/.hyatlas/data"
Environment="HYATLAS_GRAPH_PATH=/home/<user>/.hyatlas/data/graph.json"
Environment="HYATLAS_EMBED_BASE=bge"
Environment="HYATLAS_MODEL_DIR=/home/<user>/.hyatlas/models"
Environment="HYATLAS_MODE=lite"
Restart=always
```

```bash
mkdir -p ~/.hyatlas/data ~/.hyatlas/models
systemctl --user daemon-reload && systemctl --user enable --now hyatlas.service
```

### 4. Install and activate the plugin

```bash
hermes plugins install tuancookiez-hub/HyAtlas-Memory/plugins/hyatlas
hermes plugins enable hyatlas
hermes config set memory.provider hyatlas
hermes memory status      # expect: Provider: hyatlas, Status: available, ← active
```

The subdirectory is REQUIRED in the install identifier. A bare
`hermes plugins install hyatlas` works only once it is a catalog entry.

### 5. Verify recall — do not trust the status line

The status endpoint reporting `ok` proves nothing about retrieval. Write a fact
and query it with different words than it was stored with:

```bash
curl -s -X POST http://127.0.0.1:19528/api/v1/add -H 'Content-Type: application/json' \
  -d '{"text":"<a distinctive fact>","user_id":"default","agent_id":"default","session_id":"selftest"}'

curl -s -X POST http://127.0.0.1:19528/api/v1/search -H 'Content-Type: application/json' \
  -d '{"query":"<same meaning, none of the same keywords>","user_id":"default","agent_id":"default"}'
```

Expect `extraction_status: "skipped"` on the add (correct in `lite`) and a
hit with a score above the `HYATLAS_MIN_SCORE` floor (default 0.60). A tuned
BGE-small match lands around 0.60-0.70 — close to the floor, so an off-topic
query may legitimately return nothing.

**Purge the test write afterwards — but only on a store you are willing to lose.** That
wipe is total, so it is right on a fresh install and catastrophic on one holding a migrated
archive:

```bash
systemctl --user stop hyatlas.service && rm -rf ~/.hyatlas/data/* \
  && systemctl --user start hyatlas.service
```

Once real history is in the store there is **no selective delete** to fall back on (see
Pitfalls), so probe with a throwaway scope you can ignore rather than a wipe you cannot undo.

## Windows (native, no WSL)

The plugin is cross-platform; the *lifecycle* is where Windows differs. Four
gates, in order — each one really did block a live install:

1. **Smart App Control / WDAC refuses the unsigned binary.** CodeIntegrity events
   3033/3077, message "did not meet the Enterprise signing level requirements".
   SAC has **no per-app exception** (Microsoft: "no way to bypass Smart App
   Control protection for individual apps"), so the choice is sign the binary or
   turn SAC off. Check state with
   `(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy').VerifiedAndReputablePolicyState`
   (0 Off, 1 On, 2 Evaluation). The Windows Security toggle lives at
   `windowsdefender://smartapp` (App & browser control → Smart App Control
   settings); on build 26300 it worked via the accessibility tree with a UIA
   `SelectionItem.Select` on the Off radio button, and the registry read-back
   confirmed 1 → 0. Note the UI still prints "can't be turned on without
   reinstalling Windows" while current Microsoft docs say updated builds can
   re-enable it; treat reversibility as documented-not-proven per machine and
   say so to the owner before flipping it.
2. **The VC++ 2015-2022 x64 redistributable is required and often absent.**
   `onnxruntime.dll` imports `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll`,
   `MSVCP140.dll`, `MSVCP140_1.dll`; Windows ships only the `*_clr0400` CLR
   variants, so the embedded embedder dies with
   `Error loading ONNX shared library ...onnxruntime.dll: The specified module
   could not be found` — which reads like a missing file but is a missing
   dependency. Prove it with `grep -a -o -E 'VCRUNTIME140[A-Z0-9_]*\.dll|MSVCP140[A-Z0-9_]*\.dll' onnxruntime.dll`,
   then install Microsoft's own redist (verify Authenticode = Valid,
   signer Microsoft Corporation) before running it:
   `Start-Process -Verb RunAs ... vc_redist.x64.exe /install /quiet /norestart`.
   Exit code 0, then confirm the four DLLs exist in `%WINDIR%\System32`.
3. **No systemd.** Use Task Scheduler. `schtasks /Create /XML` is **always
   Access-denied unelevated**, so elevate that one call. Launcher = a
   console-less `.vbs` (window style 0 via `WScript.Shell.Run`), because a
   console child at logon takes CTRL_CLOSE_EVENT and dies. Make the VBS
   **idempotent and blocking**: probe `/healthz` first and quit 0 if it answers,
   otherwise run the server with `bWaitOnReturn = True` and quit with its exit
   code — only a launcher that stays alive can make `RestartOnFailure` fire.
4. **Owner scoping decides whether the archive is even visible.** Records carry both
   `user_id` and `agent_id`, **both are filters, and `agent_id` is hard** — measured on one
   store: `aid=default` → 5 hits, `aid=venix` → 0, `aid` absent → 5. The plugin never sends
   an empty `user_id` (its resolver ends `... or "default"`), so a store that looks
   perfectly healthy on `/api/v1/status` can return zero hits on every search.

   Discover the scope the data was written under before trusting anything:

   ```bash
   curl -s -X POST http://127.0.0.1:19528/api/v1/search -H 'Content-Type: application/json' \
     -d '{"query":"<any phrase>","user_id":"","agent_id":"","limit":1}'
   # read user_id / agent_id off the returned record — that is the scope to pin
   ```

   Pin **both** in Hermes' `.env` as `HYATLAS_USER_ID=<id>` and `HYATLAS_AGENT_ID=<id>`,
   and leave `user_id` empty in `config.yaml`:

   - **Environment outranks everything.** The resolver order is env → the session's
     `agent_identity`/`user_id` kwarg → config → `"default"`. Config alone therefore
     **cannot** fix `agent_id`: a session kwarg silently wins, so a config-only pin forks
     the archive into a second agent id nothing searches.
   - **`hermes config set` cannot express a digits-only id.** YAML parses it as an integer,
     the server rejects the body (`HTTP 400: bad body`), and forcing quotes stores the
     quote characters. Use the environment variable.
   - **Delivered and background turns run under the ROOT home, not the profile home.** A
     Bot Chat / teammate-delivery child is built with `served_profile_child_env(target_home=…)`;
     when the caller passes the *root* home, the child gets no `HYATLAS_*` and no
     `HERMES_HOME`, so `user_id` falls back to `"default"` while `agent_id` still arrives
     from the session — records land in a scope nobody searches. Test the env a target
     profile actually produces rather than assuming the profile `.env` is in play:

     ```bash
     python -c "import sys; sys.path.insert(0,'.'); \
       from tools.environments.local import served_profile_child_env as f; \
       e=f(base={}, target_home=r'<profile home>', inherit_credentials=True); \
       print([k for k in e if k.startswith('HYATLAS')], e.get('HERMES_HOME'))"
     ```

     If a delivery lane keeps writing mis-scoped records, pin the two variables in the
     **root** `.env` as well (that is the home the lane actually runs under) and report the
     caller-side fix separately: pass the resolved target profile home.

```powershell
# scheduled task XML: LogonTrigger + Delay, InteractiveToken/LeastPrivilege,
# ExecutionTimeLimit PT0S, MultipleInstancesPolicy IgnoreNew, RestartOnFailure
schtasks /Create /F /TN HyAtlas_Memory /XML <path to task.xml>   # needs elevation
```

Layout used: `%LOCALAPPDATA%\HyAtlas\{bin\hyatlas-go.exe,data,models}` plus
`hyatlas.vbs` and the task XML beside them.

Extra Windows facts worth knowing:

- The embedded build **extracts `onnxruntime.dll` + a 133 MB model into
  `%TEMP%\hyatlas-embedded-<n>\` on every launch** and does not clean up: ~143 MB
  per start. Sweep stale dirs (keep the newest, which the live server owns) or
  watch `%TEMP%` grow ~1 GB per week of restarts.
- `%HYATLAS_MODEL_DIR%` is honoured by a source-built binary; an embedded build
  carries its own model and only needs the VC++ runtime.
- `wsl.exe` is not a service host: a WSL-resident HyAtlas only answers while some
  `wsl.exe` command is running, and the VM shuts down ~20 s after the last one.
  A Windows-hosted agent therefore talks to a server that comes and goes — move
  the server native instead of papering over it.

## Mode selection

| Mode | LLM calls | What leaves the machine | Layers |
| --- | --- | --- | --- |
| `lite` | none | nothing | L2 raw |
| `pro` | one per write | every turn's text | L1,L2,L3,L4,L7 |
| `ultra` | per write + consolidation every 6h | turns + up to 50 stored facts per owner per pass | all 7 |

Default to `lite`. It closes the actual gap (semantic recall over raw turns where
FTS5 keyword search fails) at zero per-turn cost and zero data egress. Raise to
`pro`/`ultra` only with `HYATLAS_LLM_BASE`/`_MODEL`/`_KEY` set and a reason.
`ultra` is the server default, so an unset `HYATLAS_MODE` silently picks the
most expensive, most data-egressing option — always set it explicitly.

`HYATLAS_SYNC_EXTRACT` is a separate latency knob, not a mode: unset means `off`
for a plugin-spawned server, so a turn never blocks on extraction.

## Pitfalls

- **`.env` vs server env.** Setting `HYATLAS_MODE` only in Hermes' `.env` does
  not change a server started by systemd — the service needs the variable in its
  own unit. The plugin forwards settings to a server *it* spawns; a
  systemd-owned server reads only its own environment. Mismatched mode reports
  come from exactly this.
- **`/api/v1/status` `mode` is authoritative over config.** Check it, not the
  config file, when behaviour looks wrong.
- **Never point `launcher_path` at the bundled `hyatlas-go.ps1`** unless you
  intend it: that script reads Hermes' `auth.json` and extracts the Nous Portal
  token to use as the extraction LLM key.
- **`llm_key` never goes in `hyatlas.json` or `config.yaml`** — the plugin reads
  it there but will not use it. It belongs in `.env` as `HYATLAS_LLM_KEY` (0600).
- **Old ownerless data is visible to everyone.** Graph data written before owners
  were recorded has no owner and matches every `user_id` filter.
- **`HYATLAS_ADMIN=on` exposes `/api/v1/admin/*`**, and `compact_raw`
  irreversibly deletes stored tool output. Leave it off; enable, dry-run, disable.
- **The server is not stopped by plugin removal**, and the `autostart` setting is
  off by default. Manage lifecycle with systemd.
- **Windows: `hermes config set` cannot store a digits-only id as a string.** It
  lands as an int (YAML) and the API rejects the body with `HTTP 400: bad body`;
  an explicitly quoted value stores the quote characters. Use the environment
  variable for such values.
- **A migrated store can be healthy and still return nothing.** `vdb_points` in
  `/api/v1/status` counts points regardless of owner; only a scoped search proves
  recall. Check both, with the identity the data was written under.
- **There is no selective delete.** The API surface is `add`, `delete_all`, `digest`,
  `graph`, `list`, `metrics`, `reprocess`, `search`, `status` — and `delete_all` destroys the
  entire archive. "Purge the stray records" is therefore not an executable request: refuse it
  and fix the write scope instead. Any store-level cleanup is its own planned change with the
  archive preserved, never a side effect of a diagnostic.
- **Counters and search results do not reconcile.** `writes`/`vdb_points` can climb while the
  newest *retrievable* record is hours older, because a scoped search cannot see points
  written under another scope. When the two disagree, reconcile the **scopes** (dump `user_id`
  / `agent_id` from the records) rather than the numbers — and treat new store files whose
  timestamps fall inside your own verification window as your own writes until proven otherwise.

## Verification checklist

- `systemctl --user is-active hyatlas.service` → active
- `curl -s http://127.0.0.1:19528/api/v1/status` → `embed: ok`, `mode` as intended
- `hermes memory status` → provider active
- A semantic search with rewritten keywords returns the stored fact
- `ss -tlnp | grep 19528` shows `127.0.0.1`, never `0.0.0.0`
