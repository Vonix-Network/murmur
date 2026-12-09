---
name: windows-system-diagnostics
description: Use when diagnosing unexplained Windows popup flashes.
license: Proprietary
author: Hermes Agent
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/windows-system-diagnostics sha256:43e0f4eda8032f5a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Windows system diagnostics (read-only triage)

## When to Use

Diagnose unexplained Windows desktop behavior — console windows that open and close fast, popups at random times, unknown processes launching, or "what started this" questions. Use when the symptom is intermittent or repeatable but the culprit is not obvious. When the investigation turns from "what opened that window" into "is this machine compromised", stay here and load `references/windows-av-and-malware-triage.md` — it carries AV-ownership checks, threat-history reading, service-install provenance, and the independent-scanner fallback. Do NOT use for building/deploying Windows tooling (see windows-native-tool-hosting).

Work symptom → evidence → root cause. Never name a suspect from the symptom alone; identify the actual process by capture. All steps below are read-only except the optional capture logger (bounded, reversible, removed after).

When the owner says an event "just happened again", re-read the capture log first and report only what is new — do not restate earlier reasoning or re-summarise steps already taken. If capture was not armed at that moment, say plainly that it was missed and state when the watcher went live.

## Procedure

1. **Autostart audit** — the usual source of "window keeps opening" behavior:
   - `reg query` HKCU + HKLM `Software\Microsoft\Windows\CurrentVersion\Run` and `RunOnce`, plus HKLM WOW6432Node Run. Flag entries that are console binaries (cmd/bat/ps1/python/exe under user dirs).
   - List both Startup folders: `$APPDATA/Microsoft/Windows/Start Menu/Programs/Startup` and `/c/ProgramData/Microsoft/Windows/Start Menu/Programs/Startup`.

2. **Scheduled-task audit** — `schtasks /query /fo CSV /v > file.csv`, then parse with Python's csv module (pass the native path, see pitfalls). Filter three ways:
   - non-Microsoft tasks (TaskName not containing `microsoft`),
   - console-ish command strings (`bat`, `cmd`, `ps1`, `py`, `python`, `node`, `cmd.exe`, `wscript`, `cscript`, `powershell`),
   - recent `Last Run Time` within the observation window. `Next Run Time` N/A + `Last Result` 267011 = task never ran.
   - Note: `C:\Windows\System32\Tasks` XML is not readable without admin; `/v /fo CSV` carries enough.

3. **Exclude scheduled agent/cron work first** — on Hermes hosts, read the profile's `cron/jobs.json` and check `enabled`/`state` per job before blaming agent activity for popups.

4. **Live console inventory** — one-shot `Get-CimInstance Win32_Process` for console names (conhost/cmd/python/node/java/git/ssh/plink/wscript/cscript/wt/powershell), map PPID→parent, and check `MainWindowHandle`/`MainWindowTitle` for the PIDs: handle 0 = hidden window, nonzero = visible. A conhost existing does NOT prove a visible window — hidden console processes still get one.

5. **Capture the intermittent event** — when the symptom is random/sparse, a snapshot won't catch it. Install the event-driven process-creation watcher (script: `scripts/proc_watcher.ps1`) as a one-time hidden scheduled task: `schtasks /create /tn <Name> /tr "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File <path>" /sc once /st HH:MM /f`. A WMI `__InstanceCreationEvent` subscription logs EVERY process start with timestamp + parent command line, including spawns that live under a second — polling (even at 400 ms) can miss those, so make this the primary capture. Have the user report the approximate time of the next occurrence and match it to the log; if capture was not armed at that moment, say so plainly rather than inferring. A clean log over a long window does NOT exonerate the machine — it means the capture missed or the flash is not a new process (existing app briefly showing a window, GUI repaint). Delete the task and log once the culprit is identified.

6. **Capture what actually appeared on screen** — process capture answers "what started"; it cannot answer "what window did I see". Run `scripts/window_watcher.ps1`, which polls `Get-Process` every 150 ms and appends every new `(PID, MainWindowHandle)` pair with window title and executable path. This is the only layer that catches a flash from an already-running parent, a re-shown window, or a helper that outlives its console — exactly the cases where the process-creation log looks clean. Arm it before asking the owner to watch for the next occurrence, then read it by timestamp when they report. The executable path it records is also what lets the owner's own clue ("it was something in AppData") be checked directly instead of guessed at.

## Pitfalls

- Clear agent scheduling before touching the OS (step 3, extended): on a Hermes host the recurring suspects are `schtasks` entries `\Hermes_Gateway` and `\Hermes_GatewaySupervisor` (both `wscript.exe //B //Nologo <x>.vbs`, every ~5 min) plus `\HyAtlas_Tunnel`. They are windowless **if** the VBS uses `sh.Run "...", 0, False` (0 = hidden) and any child PowerShell is started with `-WindowStyle Hidden`. Read the `.vbs` files to confirm rather than inferring from the task name; a gateway supervisor that used `1` instead of `0` would flash a console every 5 minutes.
- Prove "no window" by `MainWindowHandle`, not by process presence: enumerate console-family processes (bash/conhost/cmd/powershell/wscript/python/node/ssh) and expect handle `0` for every agent-spawned one. A hidden bash still owns a conhost, so conhost count is noise. Do the enumeration **while** the every-10m cron ticks are active; a clean snapshot then covers them.
- A Task Scheduler action running `cmd.exe` is not automatically a popup source: check `<Principal><UserId>` in `schtasks /query /tn <name> /xml`. `S-1-5-18` (LocalSystem) and any "run whether user is logged on or not" principal run in session 0 with no desktop window — e.g. `\Microsoft\Windows\Hotpatch\Monitoring` runs `cmd.exe /d /c hpatchmonTask.cmd` but is invisible. Absence of `<Hidden>true</Hidden>` is therefore not evidence of a flash.

- **Never launch your own observation task through `cmd.exe /c`.** A `cmd.exe` child paints a `C:\Windows\System32` console on the user's desktop; during a flash investigation the owner will report it as *another* mystery window, and it is yours. Wrap the launcher in `wscript.exe //B //Nologo <name>.vbs` whose body is `sh.Run "powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File <ps1>", 0, False` — verified windowless. Same rule for an AV scan launcher.
- Write `.ps1` files in **ASCII only**. A UTF-8 em dash or smart quote renders as mojibake under Windows PowerShell's default code page and fails with misleading "missing terminator" parse errors.
- Probe scripts in the Hermes scratch dir are **pruned after 24h idle**. A watcher that worked yesterday is gone today, and the task fails or no-ops while still reporting `Ready`. Keep long-lived probes outside scratch, and after any reboot re-verify the script exists AND that the log file grows — empty log is not evidence of a quiet machine.
- Before starting an independent on-demand scan, check whether the user's own scan is already running (`odscanui` for Bitdefender, `MsMpEng` load for Defender). Two engines on the same service contend, and the user will read the interruption as you having killed their scan.
- Use **single-slash options with schtasks in git-bash**: `/create` works, `//create` fails with "Invalid argument/option". (Some tools like `tasklist` accept `//`; schtasks does not.)
- `schtasks /create /sc onlogon` and `schtasks /create ... /rl HIGHEST` both return "Access is denied" on non-elevated accounts while a plain `/sc once` registration succeeds. Always-on capture therefore cannot be registered for logon without elevation — either obtain one elevated registration or expect to re-create the watcher after each reboot. To start capture immediately after registering a `/sc once` task for a minute in the future, `schtasks /run /tn <Name>` also works and avoids waiting.
- Native Windows executables (python, powershell, node) do not receive MSYS path translation: `python - /tmp/x.csv` fails. Convert first: `NP=$(cygpath -w /tmp/x.csv)`.
- Do not inline complex PowerShell in `bash -c "powershell -Command '...'"`: backticks and nested quotes break bash parsing. Write a `.ps1` with write_file and run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <path>` — reproducible and debuggable.
- A polling loop that enumerates all processes and does a per-PID parent lookup (`Get-CimInstance Win32_Process -Filter ...` per parent) takes ~10s+ per iteration — it cannot catch sub-second flash windows. Even fast `Get-Process -Name` polling (400 ms) can miss a spawn that lives under a second. Use the WMI process-creation event watcher (`scripts/proc_watcher.ps1`) as primary capture; append incrementally so progress is visible mid-run.
- Rule out your own tool activity before naming a foreign culprit: every Hermes terminal call spawns bash/conhost/git/head children, and when the owner reports a flash mid-session the capture log is often full of exactly those. Cross-check the reported minute against your own tool calls and say so plainly — a flash that lines up with agent work is evidence about the agent, not about the machine.
- Never describe a registry or service value by its name alone — decode it before it reaches the owner. `PendingFileRenameOperations` reads like driver swaps but is almost always locked-file deletions queued by browser, updater, and OS-component updates; call it "queued deletions of locked files", list them, and do not claim a reboot is needed to finish driver work that is not there. Naming a mechanism you have not decoded costs a retraction and makes the rest of the report look unverified.
- Vendor capability/bloatware services belong in the candidate list until window capture names them: HP machines run `HPDiagsCap`, `HPAppHelperCap`, `HPNetworkCap`, `HPSysInfoCap`, and `HpTouchpointAnalyticsService`, and `DiagsCap.exe` (signed HP Inc., shipped under the DriverStore `hpcustomcapcomp.inf` package) spawns from `services.exe` on an irregular 1-5 minute cadence. That uneven cadence is what makes them match "random" reports. Flag them as a candidate, not a conclusion, until a window record exists.
- `wevtutil qe` can silently return nothing for user-level accounts; fall back to PowerShell `Get-WinEvent` (works for System log without elevation).
- Cleanup is part of the job: after reading probe results, remove the temporary scheduled task (`schtasks /delete /tn <Name> /f`) and report it — no leftover probe tasks on the box.

## Support files

- `scripts/flash_logger.ps1` — hidden console-process logger: polls Get-Process for console names, appends timestamp/PID/PPID/parent-command-line to a log file for ~40 minutes. Fallback capture when event-driven watching is unavailable.
- `scripts/proc_watcher.ps1` — hidden WMI event-driven watcher: logs every process creation via `Register-CimIndicationEvent` (timestamp, PID, PPID, parent, full command line); catches sub-second spawns that polling misses. Preferred capture for intermittent flashes.
- `scripts/window_watcher.ps1` — hidden visible-window watcher: polls `Get-Process` at 150 ms and logs each new `(PID, MainWindowHandle)` with title and executable path for ~6 hours. Use alongside the process watcher to answer what the owner actually saw, including flashes with no new process.
- `references/benign-noise-signatures.md` — signatures that look alarming but are not the flash culprit: recurring WER `StoreAgentInstallFailure1` from Microsoft Store background scans, hidden baseline processes that hold conhosts without a visible window, and non-console window sources.
- `references/windows-av-and-malware-triage.md` — when the question becomes "is this machine infected": AV ownership and Defender-passive detection, threat-history and quarantine statuses, service-install provenance via 7045/7040, Authenticode verification of installers, and the independent-scanner fallback.
