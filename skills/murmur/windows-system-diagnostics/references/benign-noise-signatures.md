# Benign noise signatures (not the flash culprit)

When diagnosing a random terminal/popup flash, these frequently surface and look like leads — they are not.

## Recurring WER StoreAgentInstallFailure1

- Windows Error Reporting event 1001, Event Name `StoreAgentInstallFailure1`, P1 containing `MoUpdateOrchestratorUserScan_MoUsoCoreWorker_SearchForAllUpdatesWithUpdateOptionsAsync`, P2 `80073d02`.
- Fires in same-second clusters: two hashed type-5 buckets plus two empty type-0 buckets, minutes-to-hours apart at irregular intervals.
- Cause: Microsoft Store / Update background scan failures. They run hidden, never open a window, and must not be reported as the flash source. They do flag Store app update trouble worth checking separately (e.g. stuck Store app installs).

## Hidden baseline processes that hold conhosts

A conhost existing does not prove a visible window. Legitimate hidden blobs on a Hermes host:
- gateway/service python processes, `wscript //B //Nologo` wrappers,
- ssh tunnels launched via wscript/cmd with window style 0 (e.g. `sh.Run ... , 0, False`),
- MCP server python processes spawned by the gateway.

## Vendor capability / bloatware spawns (candidates, not exonerated)

OEM capability packages spawn helper processes on timers and show up constantly in a process-creation log. They are legitimate but remain **unproven** as a flash source until a window record names them.

- HP laptops: services `HPDiagsCap`, `HPAppHelperCap`, `HPNetworkCap`, `HPSysInfoCap`, `HpTouchpointAnalyticsService` (all `Running`/`Automatic`).
- `DiagsCap.exe` is signed HP Inc., lives under `C:\Windows\System32\DriverStore\FileRepository\hpcustomcapcomp.inf_amd64_*/x64/`, and spawns from `services.exe` on an irregular 1-5 minute cadence — the uneven timing is what makes it match a "random flash" report.
- Same shape exists for other OEMs. Check with `Get-Service | Where-Object { $_.DisplayName -match '<OEM>' }` before building a theory on one of them.
- Disabling them is a reversible `sc config <name> start= disabled`, but it touches system services: offer it, do not do it unasked.

## Non-console flash sources

If the WMI process-creation watcher sees no new process around the reported flash time, suspect sources that do not create a new process:
- existing apps briefly showing a window or repainting (game launcher backends, GPU driver helpers),
- Windows Terminal tab opens,
- embedded terminal panes of app shells re-rendering.
