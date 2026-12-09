---
name: windows-native-tool-hosting
description: Use when hosting a self-hosted tool natively on Windows.
license: MIT
author: Venix Agent
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:windows-native-tool-hosting sha256:724d49acb7a6db9f; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Hosting a downloaded tool natively on Windows

## When to Use

- Installing a third-party or self-hosted binary/service so it runs persistently under the
  owner's Windows account (no systemd, no launchd).
- Diagnosing a downloaded binary that "exists but will not run": refused at process
  creation, or loading and dying on its own runtime dependencies.
- Deciding whether to host something natively at all, versus isolating it in WSL or a
  container.
- Replacing a vendor install script with an install you can verify and roll back.

Use for installing a third-party or self-hosted binary/service so it runs persistently
under the owner's account on a Windows workstation — and for diagnosing why such a binary
"exists but will not run". There is no systemd, there are two non-obvious gates before it
ever starts, and both produce error text that names the wrong problem.

## Procedure

### 0. Decide native vs isolated, and say the tradeoff out loud

If the publisher is unsigned and you are not willing to change the machine's security
posture, host it inside WSL or a container instead of natively. That is a legitimate
answer, not a defeat. Changing an application-control setting is a **machine-wide posture
change and belongs to the owner** — present the cost (what stops being blocked for every
other unsigned binary) and the reversibility, then wait.

### 1. Signature gate — assume the process never started

A blocked executable and a crashed executable both exit non-zero, so read the *message*,
not the status. Windows refuses to create the process at all:

- `bash`: `Permission denied` with no other detail.
- `cmd.exe`: `'<path>' was blocked by your organization's Device Guard policy.`
- Event log `Microsoft-Windows-CodeIntegrity/Operational`: **3033 + 3077 + 3089**, with a
  Policy ID. **3077 is the enforcement event; 3076 is the audit one** — see
  `references/windows-signature-and-dependency-gates.md` for the ID table, the SAC policy
  GUID, registry values and the exact commands.
- Proof of "never started" is a process list with no entry plus nothing listening on the
  expected port. Do not rely on an exit code for this.

Smart App Control has **no per-app exception, no path exclusion, no registry allow-list**.
The options are: sign the binary, turn the control off, or isolate. Say so once, plainly,
and let the owner choose.

### 2. Dependency gate — the binary loads and dies on its own runtime

Passing the signature gate is not the end. A self-contained release build can still fail
on a missing C runtime, and the error names the DLL it *could* not load, not the one that
is actually missing:

```
Error loading ONNX shared library "...\Temp\app-embedded-123\onnxruntime.dll":
The specified module could not be found.
```

Diagnose by reading the DLL's imports and checking each against System32 — full commands
and the CLR-variant trap are in the reference file. Fix = the official Microsoft VC++
2015-2022 x64 redistributable, installed elevated after verifying its Authenticode
signature, then re-check the four runtime DLLs exist.

Also count the cost of self-extraction: builds that unpack a model or a shared library to
`%TEMP%\<tool>-embedded-<n>\` on every launch never clean up. One dir per start, often
100+ MB — sweep the stale ones (keep the newest, owned by the live process) or `%TEMP%`
grows without bound.

### 3. Placement

One install root, everything relative to it:

```
%LOCALAPPDATA%\<Vendor>\
  bin\<tool>.exe      # exactly the file the consumer discovers
  data\              # explicit data dir, NOT inside bin\
  models\            # if the tool wants model assets
  <tool>.vbs         # launcher (below)
  <Tool>_Task.xml    # scheduled-task definition (below)
```

- A local-only service binds **127.0.0.1**, never `0.0.0.0`. Record the bind in the report;
it is the one property nobody re-checks later.
- Put secrets in an env file with restrictive permissions, never inside the launcher.
- If a consumer looks for the binary on PATH, install it where that consumer looks **and**
set the absolute path in its config — the two can disagree silently.

### 4. Lifecycle without systemd

`schtasks /Create /XML` requires elevation even for a task that runs as you. Everything
else is unelevated. Expect exactly one UAC click from the owner and batch all task work
behind it. If it is refused, the Startup folder is the fallback.

Launcher = a console-less `.vbs` run via `wscript.exe //B //Nologo`. Two properties are
load-bearing and both were learned by breaking them:

```vbs
' <tool>.vbs - hidden console, logon-safe, idempotent, blocking
Option Explicit
Dim sh, env, http, already
already = False
On Error Resume Next
Set http = CreateObject("MSXML2.ServerXMLHTTP.6.0")
http.setTimeouts 2000, 2000, 2000, 2000
http.open "GET", "http://127.0.0.1:<PORT>/healthz", False
http.send
If Err.Number = 0 Then If http.status = 200 Then already = True
Err.Clear
On Error GoTo 0
If already Then WScript.Quit 0            ' never double-spawn over a live server
Set sh = CreateObject("WScript.Shell")
Set env = sh.Environment("PROCESS")
env.Item("TOOL_DATA") = "C:\Users\<user>\AppData\Local\<Vendor>\data"
env.Item("TOOL_MODE") = "local-only"
sh.CurrentDirectory = "C:\Users\<user>\AppData\Local\<Vendor>\data"
Dim rc
rc = sh.Run("""C:\...\bin\<tool>.exe""", 0, True)   ' 0 = hidden, True = WAIT
WScript.Quit rc
```

Why each part matters: a console child launched at logon receives `CTRL_CLOSE_EVENT` and
can die as a "user cancel"; window style 0 hides it; and **`Wait = True` with the exit code
returned is what makes `RestartOnFailure` able to fire at all** — a fire-and-forget
launcher always exits 0, so a crashed service is reported as a healthy task forever.

Task definition (adapt the name/description; keep the settings):

```xml
<LogonTrigger><Enabled>true</Enabled><Delay>PT30S</Delay></LogonTrigger>
<LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel>
<MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
<StartWhenAvailable>true</StartWhenAvailable>
<ExecutionTimeLimit>PT0S</ExecutionTimeLimit>   <!-- a server must not be killed by a time limit -->
<RestartOnFailure><Interval>PT1M</Interval><Count>999</Count></RestartOnFailure>
<Command>wscript.exe</Command>
<Arguments>//B //Nologo "C:\...\<tool>.vbs"</Arguments>
```

Write the XML as **UTF-16** (what `schtasks /XML` expects) and create the task with
`/Create /F /TN <name> /XML <path>`.

### 5. Verify — task, process, listener, function

1. `schtasks /Query /TN <name> /V /FO LIST` → the exact action and Run As User.
2. Stop any hand-started copy, then `schtasks /Run /TN <name>` and let the **task** be the
   thing that starts it — a hand-started server proves nothing about the logon path.
3. `Get-CimInstance Win32_Process -Filter "Name='<tool>.exe'"` → Path and StartTime.
4. `Get-NetTCPConnection -LocalPort <port> -State Listen` → 127.0.0.1, plus the owning PID.
5. The service's own status endpoint, and one real end-to-end call through the consumer
   (not just its health route).
6. Re-run the task while the server is up to prove the launcher is idempotent.

### 6. Rollback

Keep the install self-contained so removal is "stop the task, delete the root" — and say
that in the handover, including where the data dir is.

## Pitfalls

- **Capture the before-state before you change anything.** A snapshot taken after your fix
  cannot refute a pre-change block, and it will be presented as if it can. Record the
  registry value, the raw refusal text and the time, in the same turn you make the change.
- **Never report an exit code read through a pipeline** — `cmd … | <truncating tool>; echo
  $?` reports the truncating tool's status, which is nearly always 0. For a
  blocked-execution question the refusal *message* is the evidence anyway.
- **Do not treat a UI's rendering as the state.** Read the backing store after a toggle.
- **Do not blanket-disable a machine-wide control without explicit owner authority**, and
  when the UI and Microsoft's current docs disagree about reversibility, report both
  rather than picking the convenient one.
- **A self-extracting build leaks into `%TEMP%` per launch.** Budget for a sweep.
- **`hermes config set` cannot store a digits-only identifier as a string** — YAML parses
  it as an integer and the consumer rejects it; use an environment variable instead.
- **Editing a Hermes config file with the `patch` tool is refused by design.** Use
  `hermes config set`, or a scripted edit you immediately read back.

- **A PowerShell script file must be ASCII-only, and written UTF-8 *with* BOM, or it will
  fail to parse in a way that names the wrong line.** PowerShell 5.1 reads a BOM-less file
  as ANSI: an em dash `—` (U+2014) ends in byte `0x94`, which ANSI maps to a typographic
  right-quote, and PowerShell honours typographic quotes as string delimiters. The parser
  then runs away and reports `The string is missing the terminator` / `Missing closing '}'`
  dozens of lines later. Symptom to recognise: parse errors that make no sense at the
  reported lines. Fix: strip non-ASCII, write with BOM, and **parse-check before running**:
  `[void][System.Management.Automation.Language.Parser]::ParseFile($p,[ref]$null,[ref]$e)`.
- **`Start-Process -Verb RunAs` blocks until the prompt is answered, and a dismissed prompt
  throws `The operation was canceled by the user`** — nothing ran, so assume nothing changed
  and re-read the before/after state rather than trusting either attempt. Batch every
  elevated step into one script and make that script **idempotent**, so a retry after a
  cancelled or half-finished run is safe. Expect a half-run: an elevated script can complete
  step 1, wedge on step 2, and leave its process behind.
- **Logging inside an elevated PowerShell batch: `Tee-Object` writes UTF-16** in PS 5.1, so a
  log that mixes it with `Set-Content -Encoding ascii` reads as interleaved NUL bytes. Use
  `Add-Content -Encoding ascii` for every line.
- **Deleting a large Windows tree: three tools fail, one works.** Measured on one 267k-file,
  ~6 GB staging dir, every plausible method failed in a different way:

  | attempt | result |
  |---|---|
  | `cmd //c rmdir /s /q "C:\..."` from bash | **MSYS mangled `//c` into a path** — an interactive `cmd` opened, printed the banner, exited 0, and deleted nothing. `rc=0` was that shell's status. |
  | `MSYS_NO_PATHCONV=1 cmd /c "rmdir /s /q \"C:\...\""` | `The filename, directory name, or volume label syntax is incorrect.` (rc 123) — quoting still lost. |
  | `Remove-Item -Recurse -Force` | hangs on a large tree instead of failing |
  | `[System.IO.Directory]::Delete($p,$true)` | **two distinct hard failures**: `Access to the path 'pack-*.idx' is denied` (git marks pack files read-only) and then, after clearing attributes, `Could not find a part of the path …` — **`MAX_PATH` overflow** in a deeply nested `node_modules` tree. |
  | **`robocopy <emptydir> <target> /MIR /R:1 /W:1 /NFL /NDL /NJH /NJS /NP`** | **works** — clears read-only files, handles long paths, retries. rc 0–7 is the success class. |

  Recipe: `mkdir` an empty dir, mirror it onto the target, then delete the now-empty target
  shell and the empty dir. Read back `Test-Path` on the target and the volume's free space —
  the freed-bytes delta is the proof the delete actually happened, and a partial delete shows
  up as a smaller-than-expected gain (here: 6 GB freed across two attempts, not 6.5 GB at once).
  When the tree is the only copy of something that matters, **archive and validate it first**
  (compare the archive's entry count against the source) before removing the original.

- **A bare tool name can resolve to an MSYS utility that silently means something else.** Under git-bash, `link` resolves to `/usr/bin/link` — the coreutils hard-link utility — not a linker, so a compiler invoking it fails with `link: extra operand '<x>.o'`, which reads like a broken build. The same class covers `find` (System32 text-search vs POSIX `find`) and `python3` (Store stub). When a native toolchain reports a nonsense argument error, `which -a <name>` first: fix by putting the real toolchain's directory ahead on PATH, or by pointing the build at an absolute path, rather than debugging the build.
- **A toolchain pin file overrides the global default, so changing `rustup default` appears to do nothing.** `rust-toolchain.toml` / `.tool-version`-style pins select the toolchain for that directory tree; edit the pin (or remove it) when you need a different one, and re-check with `<tool> -vV | grep host` rather than trusting the earlier `default` command.

## Copying a large tree between WSL and Windows

- **A `\\wsl$\<distro>\...` UNC path passed INLINE from bash to `powershell.exe` is mangled** —
  it arrives as `C:\wsl$\...`, so every `Test-Path` / `robocopy` reports the source as missing and
  the copy silently copies nothing. **Put UNC paths inside a `.ps1` file and run the file**; never
  interpolate them into an inline command string. Looks like "source missing", not "path mangled".
- **Plain tar-over-9p runs at ~3 MB/s** (measured), turning a 50 GB move into an all-nighter.
  `robocopy \\wsl$\... C:\... /E /MT:16` from a `.ps1` is the fast path.
- **Never let inventory output share stdout with an archive stream.**
  `ssh host 'for d in ...; do echo "$d"; du -sh $d; done; tar czf - ...' | tar xzf -` corrupts it:
  the `echo`/`du` lines reach the local tar first and it dies with `gzip: stdin: not in gzip
  format` / `Child died with signal 13`. The tar was fine. Send inventory to stderr or split calls.
- **`robocopy /XD <name>` matches a directory NAME at ANY depth**, so `/XD hermes-agent` also
  excludes `skills\...\hermes-agent\` and silently dropped 40 files while totals still looked
  plausible. Anchor exclusions to paths, and after every copy **compare file lists, not totals**.
- **Verification that holds: set-comparison per item.** List source files, list destination files,
  `comm -23`, then classify every missing path against the intended exclusions and **require zero
  unclassified**. Equal sizes prove nothing; a matching total hides omissions and extras alike.
- **`tar` exiting 2 on broken symlinks still extracted everything else**, so excluding
  `node_modules` and re-running yields a destination that is a *superset* (the first partial run
  already wrote what the re-run skips). Compare `src ⊆ dst`; totals will disagree by design.
- **Symlinks do not survive a Linux -> Windows copy, and their absence is silent.** `tar` and
  `robocopy` cannot recreate them, so a tree whose file counts and byte totals reconcile can still
  have lost every link in it (142 in one job-data tree). Before calling the copy complete,
  `find <dir> -type l` and split them three ways: intra-package links (`node_modules/.bin/*`) are
  regenerable; links already **dangling on the source** mean no content is lost but their *names and
  targets* are usually the only record of which build was live or rolled back when, so write them
  down; links **valid but pointing outside** the copied tree mean the content lives on the source
  host. For any link whose target is inside the tree, confirm the target file arrived at its exact
  byte count. Record the inventory in a file beside the archive — a deployment pointer is data, and
  a `find -type f` never counts it.
- **Deleting a distro is the only irreversible step**; `wsl --shutdown` is reversible and is the
  right stopping point. The disk's real path is in the registry
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Lxss` (`BasePath`) — not always under
  `AppData\Local\Packages`. Archive-and-verify before `wsl --unregister`, never after.
- **Archive completeness is not placement, and the doomed tree is often the stale one.** Before
  deleting, reconcile every copy: the WSL tree, each live and retired host, the local workstation,
  and the remote. In one migration GitHub `main` was ~3 months behind, WSL ~1 day behind, and the
  live production directory current — and the production directory was not a git repo at all
  (it carried in-place `.rollback-*` copies). Pushing the WSL tree would have regressed production
  source. Also check *branches*, not just HEAD: a clean, fully-pushed repo can still hold local-only
  branches with 14–22 unpushed commits. Full procedure:
  `skill_view(name='pre-decommission-source-reconciliation')`.

## Measuring where disk space actually went on Windows

- **MSYS `du` is unusable on large Windows trees.** It stats per file through the POSIX
  emulation layer, so `C:\Windows` (200k files) takes minutes and a whole-drive sweep never
  finishes. On one run a `du -sh /c/*/` loop sat on its second directory for 10+ minutes.
  Use robocopy's native enumerator instead and read its summary line:

  ```bash
  powershell.exe -NoProfile -Command "robocopy 'C:\Windows' 'C:\__nonexistent__' /L /E /BYTES /NDL /NC /NP /NJH" \
    | grep -a 'Bytes :' | tail -1 | awk '{printf "%.1f GB\n", $3/1073741824}'
  ```

  `/L` lists only — **nothing is written and the destination need not exist**. That measured
  200,326 files in 66 seconds.
- **Never buffer a size sweep behind a final `sort`.** `for d in …; do du -sh …; done | sort -hr`
  prints nothing until the whole set completes, so a sweep that stalls shows a blank log and
  you cannot tell progress from a hang. Emit each result as its own line and sort afterwards.
- **Per-directory totals will exceed the volume's used bytes — that is hardlinks, not error.**
  `robocopy` counts every `WinSxS` link separately while the filesystem stores the data once;
  measured 164 GB of parts against 151 GB reported used. Report the parts as *relative* sizes
  and say why they do not add up.
- **Suspect your measurement tool before suspecting a reparse point.** A stall looks like a
  junction loop; the standard Windows compatibility junctions (`Application Data`, `Cookies`,
  `My Documents`, …) are benign, and the real cause was per-file stat cost. Check anyway — a
  stale junction into a now-deleted WSL distro is a genuine post-unregister hazard.
- **A hung size/kill job must be killed by PID through the OS.** When the process manager's
  kill call itself times out (a process wedged in a syscall), enumerate and terminate directly:

  ```bash
  powershell.exe -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { \$_.CommandLine -like '*<job-marker>*' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }"
  ```

  Match on a **unique marker in the command line**, never on the binary name — `bash.exe` and
  `du.exe` are also your current shell and other live jobs. Then confirm the count is zero;
  children orphaned by a killed parent keep running and keep consuming I/O.
- **A cloud-mounted drive's local cache is invisible until it explodes.** Google Drive's DriveFS
  cache (`%LOCALAPPDATA%\Google\DriveFS`) grew **18 GB → 116 GB** purely from repeated *read-only*
  scans of the mounted `G:` volume — walking the tree makes the client download and cache what it
  reads. On a 476 GB SSD that is a ~100 GB swing, and the resulting free-space drop looks like a leak
  or a mystery process (it was misattributed to the clone/rewrite work that was running at the time).
  Before walking a cloud-mounted path, record the cache size, expect it to absorb what you read, and
  cap or clear it in the client's settings afterwards. Report the growth explicitly rather than
  letting it resurface later as unexplained disk loss.

## Running a Linux-authored bash pipeline natively on Windows

Copying the files is the easy half. A bash pipeline written for Linux then fails on a chain
of Windows-specific assumptions, and each one surfaces as a *different, misleading* error —
a JSON decode error that is really an empty credential, a `rc=255` that is really a missing
host-key file. Probe every dependency by **executing** it, and fix each defect at the class
level rather than at the site where it first bit.

- **`command -v` proves a NAME resolves, not that the program runs.** The Microsoft Store
  `python3` alias sits on PATH and refuses every invocation (`Python was not found; run without
  arguments to install from the Microsoft Store…`). A pipeline calling `python3` dozens of times
  then dies wherever it first needs it. Smoke-test each interpreter with a real expression
  (`python3 -c "import zipfile,sys; print(sys.version)"`), and when the alias is a dead stub
  create a shim directory holding a `python3` script that `exec`s the working interpreter and
  prepend it to `PATH` inside the job wrapper. Treat every `command -v … && echo OK` line as
  unverified until something actually executed.
- **A POSIX path handed to a native binary becomes `C:\c\Users\…`.** `pwd` returns
  `/c/Users/...`, and passing that to `python.exe`, `ssh-keygen.exe` or any native tool mangles
  it. Compute path variables a native tool will open with `pwd -W` (or `cygpath -m`) so they are
  already `C:/Users/...`. Fix the whole class at once: grep every `HERE="$(cd … && pwd)"` in the
  pipeline and convert them, rather than patching the one stage that failed first.
- **MSYS `/tmp` is invisible to native tools.** A file written to `/tmp` and then handed to
  `ssh-keygen.exe` reads as unreadable/absent. Use a native-visible scratch directory (under
  `%LOCALAPPDATA%`) for anything a Windows binary must open, and keep POSIX `/tmp` for
  bash-only intermediates.
- **`TZ` is unset under MSYS bash**, so any timezone/run-window guard fails closed with an
  "unknown timezone" abort. Export `TZ=America/New_York` (or the required zone) in the wrapper
  before invoking the pipeline, and confirm the guard passes rather than assuming it.
- **One variable serving as both the script directory and the data directory breaks the
  moment you relocate the data.** A wrapper that derives the orchestrator's location from
  `IOB_WORK`/`WORK` works only while the working set defaults to the script directory; point the
  working set at a real data volume and the pipeline looks for its own stages in the data dir
  (`No such file or directory`). Separate them explicitly — script dir from `BASH_SOURCE`, data
  dir from the env override — and keep every log/state/output path on the data dir.
- **A single stage that bypasses the env indirection defeats the whole wiring.** After pointing
  the pipeline at an alternate env file (`IOB_ENV_FILE`-style), grep for the literal fallback
  path (`$HOME/.hermes/.env`, `~/.config/...`) — one stage that reads it directly still sees no
  credentials, and the failure presents as an empty API response and a JSON parse error, not as
  "no credentials". Also check whether that stage even sources the common lib: a variable the
  rest of the pipeline defines centrally is simply unbound in a standalone stage, and
  `set -u` makes it fatal.
- **Keep the big working set out of the Hermes profile.** A world/archive pipeline wants tens or
  hundreds of GB; point its data dir at a dedicated volume path so profile backups, session
  tooling and `state.db` never share a filesystem with it, and check the pipeline's own free-space
  preflight against that volume.
- **Rebuild `known_hosts` after a migration, verified by fingerprint.** A pipeline using
  `StrictHostKeyChecking=yes` with a custom `UserKnownHostsFile` fails `rc=255` with zero bytes
  transferred when that file is missing — reading like an auth or network fault. Recipe, including
  the `[host]:port` form for non-standard ports, the `#` comment lines in `ssh-keyscan` output, and
  the `type base64` requirement for `ssh-keygen -lf`:
  `the `ssh-host-key-and-sftp-migration.md` reference (unavailable in this tree; do not attempt to load it)`.
- **Gate the port on a supervised dry run, and read the stage log — not the wrapper's status.**
  A wrapper that prints `EXIT=0` after a pipeline that died says nothing; the stage log names the
  failing stage, its duration and the reason. Iterate the dry run until every non-live stage
  passes, then leave the scheduled live run alone.
- **A resource cap inherited from the old execution environment is not a property of the new host.**
  Pipelines written for WSL/containers hardcode flags derived from a cgroup limit (`-Xmx2G` because
  the VM had 7.4 GiB and a larger heap was OOM-killed), and the comment explaining it reads like a
  permanent requirement. It is not: on a host with genuinely more RAM the same job runs better with
  a larger heap. Make the value an environment override (`JAVA_XMX="${IOB_JAVA_XMX:--Xmx2G}"`) so
  the default stays safe and the host's real capacity can be used, and re-derive every other
  capacity constant the same way. When substituting such a flag, render it once and read the result
  — parameter expansion of the form `${VAR#-Xmx}G` silently produces values like `4GG`.
- **`find` is not a safe counter inside a Windows-hosted script.** Depending on PATH order it can
  resolve to `C:\Windows\System32\find.exe`, a text-search utility that matches nothing here — and
  with `2>/dev/null` the failure is invisible, so the count is a confident **0**. A post-stage gate
  that asks "do any region/output files remain?" then aborts work that actually SUCCEEDED (measured:
  a trim completed `rc=0` on every dimension while its own counter reported 0 files and the stage
  failed). Count with the interpreter instead — `python3 -c 'import os,sys; print(sum(1 for r,d,f in
  os.walk(sys.argv[1]) for n in f if n.endswith(".mca")))'` — and keep `find` only as a fallback
  whose non-numeric result is detected, never as the primary measurement.
- **Convert paths at the CALL SITE, then re-grep to prove the edit landed.** A `winpath()` helper on
  a variable does not help if the argument handoff still passes the raw POSIX form: `-jar "$MCA"`,
  `--world "$DIM"`, `python3 script.py "$path"` each need `"$(winpath "$x")"` because the native
  binary opens them. Two failure modes cost real time: (a) a multi-line replacement whose indentation
  did not match silently matched nothing, leaving the original line in place while the log showed the
  neighbouring line converted; (b) the obvious call converts and the real one does not. After editing,
  `grep -n` the converted sites AND render the assembled command once — never trust that the helper's
  presence means every handoff uses it.
- **Keep the big working set off the Hermes profile, and confirm the volume the preflight actually
  checks.** A pipeline with a large data requirement must point its data dir at a dedicated path,
  and its free-space guard must be measured against that path — not against the profile drive's
  total. Physical capacity is also not schedulability: pick the execution host on measured CPU and
  available RAM first, disk second (`skill_view(name='recurring-job-runs')`, section *Scheduling a
  job that can destroy something*).

## Credentials and git on a Windows workstation

- **Port logins into their proper install area; don't archive them as a blob.** Logins live in
  per-tool homes (`%APPDATA%\GitHub CLI\hosts.yml`, `~\.claude.json`, `~\.codex`, `~\.gemini`,
  `~\.grok\auth.json`, `~\.gnupg`, `~\.android\adbkey`, `~\.pki\nssdb`), so a copy that ignores them
  loses every CLI auth even when all the data is safe. Check the source home for hidden dirs
  (`ls -la ~`) before declaring a migration complete — data dirs are the obvious part, credentials
  are the part nobody enumerates.
- **Verify a ported credential by using it, and measure the right exit code.**
  `git ls-remote <private-repo> | head` prints **head's** status, so a request that timed out reads
  as `exit=0`. Capture into a variable and test that process's own code. Confirm authorization
  separately by reading the token inside a script and hitting the API (status/scopes only — never
  echo the value), e.g. the `X-OAuth-Scopes` response header tells you whether push will work.
- **A missing git credential on Windows shows up as a HANG, not a 401.** Hermes's bundled git
  (`hermes/tools/git-<ver>-win32-x64/etc/gitconfig`) sets `credential.helper = helper-selector` at
  **system** level. Helpers run system → global, so it runs before anything you add and blocks
  indefinitely on a private-repo fetch. Fix at user level so the inherited list is cleared:

  ```bash
  git config --global --unset-all credential.helper
  git config --global --add credential.helper ""    # empty value resets the accumulated list
  git config --global --add credential.helper store
  ```

  Diagnose with `git config --show-origin --get-all credential.helper`, and prove the network
  separately with a **public** repo (`git ls-remote https://github.com/git/git`) — if the public one
  works and the private one hangs, it is credentials, not connectivity.
- **Compare key material by fingerprint before copying it.** `ssh-keygen -lf <key>.pub` on both
  sides: an "unported" key is often the same key already installed under a different filename
  (`id_ed25519` vs `id_ed25519_vonix`), and copying it would add a redundant credential rather than
  restore a missing one.

## Security gate after a Defender detection during migration

- **Stop migration repair when Defender flags copied content.** Quarantine/remediation proves the detected item was removed, not that the archive is safe. Run a Defender custom scan over both the archive and each staging tree before copying more files or deleting the source. Require the scan-finished event, no active threats, `DidThreatExecute=False`, and real-time/behavior/IOAV protection enabled.
- **Threat rollup is not scan completion.** `Get-MpThreat` may show `IsActive=False` while a large custom scan is still running. Read the Defender Operational log for the matching `1000` start and `1001` finish events; do not accept a clean rollup during an unfinished scan.
- **Large scans can block comparison.** A multi-GB archive may take over an hour. WSL file enumeration through `/mnt/c` can then time out with inner status `124` while an outer wrapper reports `0`; preserve the inner status. Compare in smaller batches after the scan instead of rerunning the full tree blindly.
- **Repair by exact path, not a broad directory copy.** A broad `/E` repair can pull hundreds of regenerable `target/` or build outputs and binaries into the archive, expanding both the scan and acceptance scope. Track copied paths, classify generated outputs separately, and rescan newly copied binaries.

## Reference material

- `the `ssh-host-key-and-sftp-migration.md` reference (unavailable in this tree; do not attempt to load it)` — rebuilding a migrated pipeline's
  `known_hosts` for a non-standard SSH port, fingerprint-verified, plus the parsing traps in
  `ssh-keyscan` output and `ssh-keygen -lf`.
- `references/windows-signature-and-dependency-gates.md` — CodeIntegrity event-ID table,
  Smart App Control registry values and policy GUID, the DLL-import diagnosis, the
  redistributable install, and the reversibility caveat with sources.
