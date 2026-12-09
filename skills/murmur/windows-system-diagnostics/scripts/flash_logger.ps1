$ErrorActionPreference = 'SilentlyContinue'
# Edit these two lines per use:
$out = 'C:\Users\<user>\AppData\Local\hermes\profiles\venix\cache\scratch\flash_log.log'
$minutes = 40

$seen = @{}
$deadline = (Get-Date).AddMinutes($minutes)
while ((Get-Date) -lt $deadline) {
    $procs = Get-Process -Name conhost,cmd,python,node,java,javaw,git,wsl,wt,powershell,ssh,plink -ErrorAction SilentlyContinue
    foreach ($p in $procs) {
        if (-not $seen.ContainsKey($p.Id)) {
            $seen[$p.Id] = 1
            $cim = Get-CimInstance Win32_Process -Filter "ProcessId=$($p.Id)" | Select-Object -First 1
            $par = $null
            if ($cim) { $par = Get-CimInstance Win32_Process -Filter "ProcessId=$($cim.ParentProcessId)" | Select-Object -First 1 }
            $line = "{0} | {1} | PID={2} | PPID={3} | Parent={4} | Cmd={5}" -f `
                (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $p.ProcessName, $p.Id, `
                ($(if ($cim) { $cim.ParentProcessId } else { '?' })), `
                ($(if ($par) { $par.Name } else { '?' })), `
                ($(if ($cim) { $cim.CommandLine } else { '?' }))
            Add-Content -Path $out -Value $line
        }
    }
    Start-Sleep -Milliseconds 400
}