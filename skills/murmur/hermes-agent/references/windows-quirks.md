# Windows-Specific Quirks

Hermes runs natively on Windows (PowerShell, cmd, Windows Terminal, git-bash
mintty, VS Code integrated terminal). Most of it just works, but a handful
of differences between Win32 and POSIX have bitten us — document new ones
here as you hit them so the next person (or the next session) doesn't
rediscover them from scratch.

### Input / Keybindings

**Alt+Enter doesn't insert a newline** — Windows Terminal (and mintty) grab it
for fullscreen before prompt_toolkit sees it. Use **Ctrl+Enter** instead (the
CLI binds it to newline on Windows; raw Ctrl+J does the same, harmlessly).
To inspect how your terminal reports a keystroke, run
`python scripts/keystroke_diagnostic.py` from the repo root.

### Config / Files

**HTTP 400 "No models provided" on first run** — `config.yaml` was saved with
a UTF-8 BOM (Notepad does this). Re-save as UTF-8 without BOM;
`hermes config edit` writes correctly.

### `execute_code` / Sandbox

**WinError 10106** from the sandbox child process — it can't create an
`AF_INET` socket. Root cause is usually Hermes's env scrubber dropping
`SYSTEMROOT`/`WINDIR`/`COMSPEC` (Python's `socket` needs `SYSTEMROOT` to find
`mswsock.dll`), not a broken Winsock LSP. The `_WINDOWS_ESSENTIAL_ENV_VARS`
allowlist in `tools/code_execution_env.py` covers it; if you still hit it,
echo `os.environ` inside an `execute_code` block to confirm `SYSTEMROOT` is set.

### Testing on Windows

Prepare the checkout through PM first. With its Python 3.14, build an independent
test environment at a fresh path:

```powershell
python -m pm.build_env --source . --out .venv --group dev --group test
```

The output must not exist. Before regeneration, stop its processes and explicitly
remove only that disposable environment. Do not install into the application
payload or modify a selected dependency generation.

Run the canonical runner through Git Bash:

```bash
scripts/run_tests.sh tests/foo/test_bar.py -v --tb=short
```

The runner discovers `.venv/Scripts/python.exe`, clears credentials and
`PYTHONPATH`, and isolates each test file. For an external test environment,
set `HERMES_PYTHON` to its Python executable. PM shell activation alone does
not supply pytest after the runner clears `PYTHONPATH`.

### Smart App Control: read the event ID, and timestamp your evidence

**Symptom.** A downloaded unsigned binary fails to start, or an agent reports it was "blocked by
Smart App Control" and proposes turning SAC off so the install can finish.

**Establish the actual state before believing the diagnosis.** SAC has three modes and only one of
them enforces:

```powershell
(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy' `
  -Name VerifiedAndReputablePolicyState).VerifiedAndReputablePolicyState   # 0=Off 1=Enforce 2=Evaluation
```

**Event IDs are not interchangeable — read the message, not just the number.** All three name the
*loader* process (`cmd.exe`, `bash.exe`, a git-bash tool) rather than the binary under discussion,
which is why grepping for your binary's name finds them under an unexpected process:

| ID | Message | Meaning |
|---|---|---|
| `3033` | "...did not meet the Enterprise signing level requirements." | logged (no policy ID) |
| `3076` | "...or violated code integrity policy" | **audit** — *would have been* blocked |
| `3077` | same as 3076, carrying `Policy ID:{...}` | **enforcement** — *was* blocked |

Do **not** treat `3033`/`3077` as harmless audit noise. `3077` carrying a Policy ID *plus* the
**absence** of `3076` means the policy was enforcing at that moment.

**A state read is a point in time — and the failure may pre-date it.** The single most important
discipline here: **timestamp every piece of evidence.** Reading `VerifiedAndReputablePolicyState =
0` *after* someone flipped the toggle does not describe a failure that happened *before* it. Doing
that manufactures a confident, false "nothing was blocking it" conclusion — this exact mistake was
made here, escalated to the owner as "do not disable the control", and only caught when an
independent reviewer asked what the machine looked like at the time of the failure, not at the time
of the check. Correlate the fix's start time, the event timestamps, and the state read; if they do
not line up, you have not established causation.

**The decisive test is running the thing.** Execute the binary and read its exit code and stderr.
If it starts and speaks, nothing blocked it, whatever the log says — the real failure is usually
configuration the binary reports itself (missing env vars, absent endpoint).

**SAC has no per-app exception list.** Microsoft documents no path rule and no registry allow-list
for individual applications, so "add an exception" is not an available move. When an unsigned tool
must run, the realistic options are: host it on a server you control and reach it over the network,
or disable SAC machine-wide and accept that *every* unsigned binary on the box is relaxed too. That
is an owner decision with a stated, machine-wide cost — never a troubleshooting step.

### Path / Filesystem

**Line endings.** Git may warn `LF will be replaced by CRLF`. Cosmetic — the
repo's `.gitattributes` normalizes. Don't let editors auto-convert committed
POSIX-newline files to CRLF.

**Forward slashes work almost everywhere.** `C:/Users/...` is accepted by
every Hermes tool and most Windows APIs. Prefer forward slashes in code
and logs — avoids shell-escaping backslashes in bash.

### Platform adapters die on a locked-down state directory

**Symptom.** A messaging platform (Discord, Telegram, …) never starts, with
state `fatal`/`retrying` and `[Errno 13] Permission denied` against a lock file
under `<home>\.local\state\hermes\gateway-locks`. The bot token is fine — the
adapter dies before it validates anything. The gateway log says the quiet part:
`Host gateway lock could not be opened … the lock directory itself is unusable`
and `No second gateway is implied`.

**Diagnose it there, not at the platform.** `icacls` on that directory returns
`Access is denied` *even as the owning user*, and `Get-Acl` throws
`UnauthorizedAccessException`. The cause is an inherited ACL: the parent
(`.local\state\hermes`) is commonly owned by `BUILTIN\Administrators`, so the
child can end up granting rights to SYSTEM and Administrators but not to the user
who must write into it. A *stale* `gateway_state.json` may still read
`connected` in that window — it was written by a process that has since died.

**Repair without elevation: rename it aside, then recreate it.** You cannot
`icacls`/`takeown`/`chmod` the directory — all of those need the very permissions
that are missing. Renaming does not: it moves the directory entry, requiring only
delete rights on the entry plus create rights on the parent, which the user
normally still holds. The fresh directory inherits a usable ACL (user,
`SYSTEM`, `Administrators` at FullControl).

```bash
D="$HOME/.local/state/hermes"
mv "$D/gateway-locks" "$D/gateway-locks-old"   # preserve, do not delete
mkdir -p "$D/gateway-locks"
touch "$D/gateway-locks/perm-probe" && rm -f "$D/gateway-locks/perm-probe"   # prove write
```

Restart the gateway and confirm the adapters claim their locks — watch for
`<platform>-bot-token-<hash>.lock` appearing in the new directory and for a
`✓ <platform> reconnected (profile: …)` line. Fixing the directory repairs every
platform at once, so an unrelated adapter that was silently broken comes back too.

- **Keep the old directory.** It can hold lock files naming the processes that
  owned them; it is evidence, and the fix does not require deleting it.
- **Same defect class, same shape.** Other Hermes state directories can inherit
  the identical ACL and surface as `WinError 5`/`Errno 13` in unrelated features.
  Check whether the directory denies you before treating such an error as a bug in
  the tool that reported it.

### Shell interop: git-bash ↔ WSL ↔ cmd

The `terminal` tool runs through MSYS/git-bash, and quoting does not survive the
crossings.

- **Run script files, not inline quoted strings.** `wsl.exe -d <distro> -- bash -c
  '<multi-line script>'` mangles inner quotes, `$VAR` expansions, backslashes, and
  bare `/mnt/...` paths. The failure mode is deceptive: it reports
  `syntax error near unexpected token` for a line that is perfectly valid, or runs
  with empty variables and produces a confidently wrong result you then debug.
  Write the script to disk first, then run the file:
  `wsl.exe -d <distro> -- bash /mnt/c/Users/<user>/.../scratch/task.sh`
- **Use PowerShell, not `cmd //c`.** From MSYS, `cmd //c "<command>"` frequently
  fails to pass its argument and opens an interactive shell instead (you see only
  the banner and a prompt). `powershell -NoProfile -Command "<command>"` is the
  reliable route for `icacls`, `Get-Acl`, `Get-FileHash`, and similar.
- Prefer a script file over a long pipeline whenever a command needs more than one
  quoting level, and keep those scratch files under the Hermes scratch dir.
- **`grep 'a|b'` is not alternation.** In basic regex `|` is a *literal*, so
  `grep '3076|3077' file` searches for the nine-character string `3076|3077` and
  returns **0** — a false negative that reads exactly like "the content is absent".
  Use `grep -E 'a|b'` or `grep -e a -e b`. The same trap applies to `sed`, `awk` and
  any tool whose default regex flavour is basic.

### Validate the measurement before trusting a negative

**Two sub-rules, both learned the hard way in one session:**

*Rule 1 — a config or `.env` edit does not reach a process that is already running.*
Fixed scope pins were verified present and correct in the file, yet writes stayed wrong
for hours. Cause: the process that reads the file — here a gateway multiplexer and the
desktop serve process — had **started before the edit**. Check the start time of the
process that would read the config before concluding a change failed. "Not yet effective"
and "ineffective" are different findings, and only one of them needs a restart.

*Rule 2 — establish what the measurement could detect.*

Every wrong conclusion in one long multi-agent session traced to the same cause: a
command ran, so its output was believed. Four instances, both directions:

- `cmd | head; echo $?` reports **`head`'s** exit status, not the binary's — a
  "the program ran fine" reading that proved nothing.
- A `grep` with an unescaped `|` returned 0, read as "the file does not contain it".
- A registry/state read taken **after** another actor changed the state, read as
  describing the state before.
- A search asserted to have found nothing **while that search was still running**.

**The rule:** before concluding from a negative or a success, establish that the
measurement *could have* detected the opposite. Run the check against a file or
process you know is positive; re-run without the pipeline; timestamp the read; and
wait for the search to finish. The one check that never misled in that session was a
content digest — because both sides specified and recomputed the *method* before
comparing results. Specify the method, not just the answer.

