# Visible-window watcher for intermittent desktop flashes.
# Polls Get-Process at 150 ms and appends every NEW (PID, MainWindowHandle) pair with
# window title and executable path. Catches flashes that create no new process, which
# the WMI process-creation watcher cannot see.
# Register hidden, one-shot, then trigger immediately:
#   schtasks /create /tn Hermes_WinWatch /tr "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File <this path>" /sc once /st HH:MM /f
#   schtasks /run /tn Hermes_WinWatch
# Delete the task when done: schtasks /delete /tn Hermes_WinWatch /f

$ErrorActionPreference = 'SilentlyContinue'
$log = 'C:\Users\<user>\AppData\Local\hermes\profiles\<profile>\cache\scratch\window_watch.log'
$hours = 6

"START $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File $log -Append -Encoding utf8
$seen = @{}
$deadline = (Get-Date).AddHours($hours)

while ((Get-Date) -lt $deadline) {
    foreach ($p in (Get-Process)) {
        if ($p.MainWindowHandle -eq 0) { continue }
        $key = "$($p.Id):$($p.MainWindowHandle)"
        if ($seen.ContainsKey($key)) { continue }
        $seen[$key] = 1
        $line = "{0} | pid={1} | {2} | title='{3}' | path={4}" -f `
            (Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'), $p.Id, $p.ProcessName, $p.MainWindowTitle, $p.Path
        Add-Content -Path $log -Value $line -Encoding utf8
    }
    Start-Sleep -Milliseconds 150
}
