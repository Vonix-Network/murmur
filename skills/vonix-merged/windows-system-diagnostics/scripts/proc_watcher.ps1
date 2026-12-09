param(
    [string]$LogPath = "$env:LOCALAPPDATA\hermes\profiles\venix\cache\scratch\proc_creation.log",
    [int]$Minutes = 480,
    [switch]$VisibleOnly
)
# Hidden, event-driven process-creation watcher. Primary capture for intermittent
# flash/popup diagnosis: logs EVERY process start with timestamp, PID, PPID,
# parent name and full command line, including spawns that live under a second.
# Polling (even at 400ms) misses those; this WMI subscription does not.
#
# Launch (non-elevated, hidden) via a one-shot scheduled task:
#   schtasks /create /tn Hermes_ProcWatcher /tr "powershell.exe -NoProfile -WindowStyle Hidden \
#     -ExecutionPolicy Bypass -File <this path>" /sc once /st HH:MM /f
#   schtasks /run /tn Hermes_ProcWatcher
# $Minutes = 0 means run until killed. Remove the task when done:
#   schtasks /delete /tn Hermes_ProcWatcher /f

$ErrorActionPreference = 'SilentlyContinue'
$global:WLog = $LogPath
$global:WVisibleOnly = [bool]$VisibleOnly

"MyPID=$PID start=$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') visibleOnly=$($global:WVisibleOnly)" |
    Add-Content -Path $global:WLog

# A stale subscription throws on re-register; clear it first.
Get-EventSubscriber -SourceIdentifier ProcCreated -ErrorAction SilentlyContinue |
    Unregister-Event -ErrorAction SilentlyContinue

$query = "SELECT * FROM __InstanceCreationEvent WITHIN 1 WHERE TargetInstance ISA 'Win32_Process'"
Register-CimIndicationEvent -Query $query -SourceIdentifier ProcCreated -Action {
    $p = $EventArgs.NewEvent.TargetInstance
    $proc = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
    $visible = $false
    if ($proc) { $visible = ($proc.MainWindowHandle -ne 0) }
    if ($global:WVisibleOnly -and -not $visible) { return }
    $par = Get-CimInstance Win32_Process -Filter "ProcessId=$($p.ParentProcessId)" -ErrorAction SilentlyContinue |
        Select-Object -First 1
    $line = "{0} | {1} | PID={2} | PPID={3} | Parent={4} | Visible={5} | Cmd={6}" -f `
        (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $p.Name, $p.ProcessId, $p.ParentProcessId, `
        ($(if ($par) { $par.Name } else { '?' })), $visible, $p.CommandLine
    Add-Content -Path $global:WLog -Value $line
} | Out-Null

if ($Minutes -le 0) {
    while ($true) { Start-Sleep -Seconds 30 }
} else {
    $deadline = (Get-Date).AddMinutes($Minutes)
    while ((Get-Date) -lt $deadline) { Start-Sleep -Seconds 30 }
}
