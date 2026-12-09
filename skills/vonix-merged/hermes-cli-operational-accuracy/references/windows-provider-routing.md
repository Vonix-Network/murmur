# Windows Hermes provider-routing procedure

## When to use

Use this reference when changing or diagnosing a Windows Hermes profile/provider route. It is a bounded procedure, not proof that any particular provider credential is valid.

## 1. Freeze the gateway before mutation

Run from PowerShell outside the gateway process:

```powershell
$ErrorActionPreference = "Continue"
Stop-ScheduledTask -TaskName Hermes_Gateway -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3
$me = $PID
Get-CimInstance Win32_Process |
  Where-Object {
    $_.ProcessId -ne $me -and
    $_.Name -match "python" -and
    $_.CommandLine -match "hermes_cli\.main gateway run"
  } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
```

Done when no actual `python ... -m hermes_cli.main gateway run` process remains. Exclude the current PowerShell process from the filter; matching the search command itself can terminate the shell before the edit completes.

## 2. Back up the exact target files

Back up `config.yaml`, every edited profile config, and `auth.json` to a separate backup directory. Do not print file contents. A backup of `auth.json` preserves local recovery state but does not prove that its redacted pool rows contain usable credentials.

## 3. Write structured config through the installed executable

Use the installed executable, not an assumed launcher:

```powershell
$exe = "$env:LOCALAPPDATA\hermes\bin\hermes.exe"
& $exe config set <dotted.key> <compact-json-or-scalar>
```

For mappings, generate compact JSON in a controlled process and pass it as one argument. Do not rely on PowerShell's default object-to-string conversion. Read the exact key back with `config get` or inspect the redacted metadata view.

## 4. Verify every profile's declared route

```powershell
hermes profile show default
hermes profile show minecraft
hermes profile show release-operator
hermes profile show vonix-ops
hermes profile show webdev
hermes profile show reviewer
```

The normal profiles must show the worker model; the reviewer must show its separate reviewer model. This is configuration evidence only, not live worker evidence.

## 5. Prove the Hermes worker path

Use a unique non-sensitive marker and a usage file under the Hermes state directory:

```powershell
$usage = "$env:LOCALAPPDATA\hermes\state\windows-route-proof.json"
if (Test-Path $usage) { Remove-Item $usage -Force }
hermes -p default -z "Reply exactly: WINDOWS_ROUTE_WORKER_OK" --usage-file $usage
```

Pass requires the exact marker on stdout and a read-back of the usage file showing the intended model/provider. A zero exit code without the marker, a missing usage file, or a provider-auth error is not a pass.

## 6. Diagnose credential resolution without exposing the secret

If the worker returns 401/403, inspect the live resolver through the Windows Hermes environment or equivalent bundled virtual environment. Emit only:

- resolved provider and API mode;
- base URL hostname/path;
- source label;
- credential fingerprint and length;
- extra-header names;
- no credential value.

A resolver result with `no-key-required`, an empty/unset `key_env`, a missing pool entry, or a stale/exhausted pool row is a credential-resolution blocker. Do not repair it by copying `auth.json` pool metadata or by treating a direct `/models` success as worker proof.

## 7. Restart and re-read only after the route passes

Start the scheduled gateway only after configuration and the bounded worker proof are ready:

```powershell
Start-ScheduledTask -TaskName Hermes_Gateway
Start-Sleep -Seconds 8
Get-CimInstance Win32_Process |
  Where-Object { $_.Name -match "python" -and $_.CommandLine -match "hermes_cli\.main gateway run" } |
  Select-Object ProcessId, CommandLine
```

Then rerun the exact-marker proof against the running configuration. If it fails, leave the route blocked and report the exact unresolved resolver state; do not report that the orchestrator has started.
