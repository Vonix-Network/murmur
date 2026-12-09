# Windows signature and dependency gates — diagnosis depth

## Signature / application-control

### Which event is which

| ID | Meaning |
|---|---|
| 3076 | **Audit** — the file *would* have been blocked; the policy is in audit mode |
| 3077 | **Enforcement** — the load was blocked |
| 3033 | "did not meet the Enterprise signing level requirements" (fires with 3077) |
| 3089 | Signature detail for the 3076/3077 above (path, hash, why trust failed) |

A 3033/3077 pair naming your binary, with `Authenticode: NotSigned`, is a block. An audit
log contains **3076**, so "the log has 3077s" is itself the enforcement evidence. The policy
GUID for Smart App Control enforcement is `{0283ac0f-fff1-49ae-ada1-8a933130cad6}`; the
Microsoft driver-audit policy uses different GUIDs (`{784C4414-…}` audit /
`{8F9CB695-…}` enforce) — match the GUID, not just the message.

### Read the dedicated channel, not the system log

```powershell
Get-WinEvent -LogName 'Microsoft-Windows-CodeIntegrity/Operational' -MaxEvents 300 |
  Group-Object Id | Sort-Object Count -Descending | Select Count,Name | Format-Table -Auto
# then the records naming your binary:
Get-WinEvent -LogName 'Microsoft-Windows-CodeIntegrity/Operational' -MaxEvents 300 |
  Where-Object { $_.Id -in 3033,3076,3077 -and $_.Message -match '<your>.exe' } |
  Select-Object -First 3 Id,TimeCreated,Message | Format-List
```

The audit/enforce ratio is the useful summary: 3076s only = nothing is being blocked yet;
3033/3077 = already enforcing.

### Smart App Control state

```powershell
(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy').VerifiedAndReputablePolicyState
# 0 = Off, 1 = On/enforcement, 2 = Evaluation
```

Also check `SAC_PreviousState` and `SAC_EnforcementReason`, and that the calling shell is
even elevated: `([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)`.
A local-admin *account* still returns `False` in an unelevated shell — that is what decides
whether a UAC consent prompt is needed for the change.

### The three options, with their real costs

1. **Sign the binary** (CA-issued code-signing cert; a self-signed cert does not satisfy the
   reputation/signature requirement). Not a same-day fix.
2. **Turn the control off** — machine-wide, no per-app exception exists, and it relaxes the
   gate for every other unsigned binary on the box. Needs explicit owner authority. The
   in-build UI may still print the older "can't be turned on without reinstalling Windows"
   text while current Microsoft documentation says updated builds can re-enable it from
   Windows Security — report both and let the owner weigh it; do not present the
   reversible reading as proven for that machine.
3. **Isolate** — run it under WSL or a container, where Windows code-integrity policy does
   not apply to Linux ELF binaries. Viable, but check the lifecycle: a WSL-resident service
   only answers while some `wsl.exe` command is running, and the VM shuts down shortly
   after the last one, so a Windows-side consumer sees a server that comes and goes.

Driver the toggle through the desktop only for an authorized change, and read the registry
value back as the acceptance evidence.

## Runtime-dependency gate (MSVC runtime)

Symptom text names the wrapper DLL, not the missing one:

```
Error loading ONNX shared library "...\Temp\<tool>-embedded-<n>\onnxruntime.dll":
The specified module could not be found.
```

A present DLL that "could not be found" is a missing **dependency**. Prove it from the
import table:

```bash
grep -a -o -E 'VCRUNTIME140[A-Z0-9_]*\.dll|MSVCP140[A-Z0-9_]*\.dll|api-ms-win-crt-[a-z0-9-]+\.dll' onnxruntime.dll | sort -u
for f in vcruntime140.dll vcruntime140_1.dll msvcp140.dll msvcp140_1.dll; do
  [ -f "/c/WINDOWS/System32/$f" ] && echo "$f present" || echo "$f MISSING"
done
```

**Trap:** Windows ships `*_clr0400.dll` variants (the .NET CLR copies). Their presence
looks reassuring and is not the redistributable — the plain names above are what a native
binary imports. Also confirm nothing is registered: absence of any "Visual C++" entry
under the uninstall registry keys means the redist was never installed.

Install it, verified first:

```powershell
$s = Get-AuthenticodeSignature '<path>\vc_redist.x64.exe'
$s.Status; $s.SignerCertificate.Subject          # expect Valid + Microsoft Corporation
Start-Process -Verb RunAs -FilePath '<path>\vc_redist.x64.exe' `
  -ArgumentList '/install','/quiet','/norestart' -Wait -PassThru    # expect ExitCode 0
```

Then re-check the four DLLs exist and re-run the binary — the exit code alone is not the
acceptance evidence.

## Things that look like gates and are not

- A **missing optional integration key** that the tool's own output mentions ("X is not
  set, so feature Y reports unconfigured") is configuration, not a blocker — check whether
  the mode in use needs it at all before treating it as the cause. Read the tool's status
  surface for `mode`/feature flags rather than inferring from the warning line.
- A **health endpoint returning 200** while the real data scope is empty: a store or queue
  can be structurally healthy and return nothing because of an identity/scope filter. Probe
  one real query through the consumer path, not just the health route.
- A **launcher's or a pipeline's exit status**. Neither is the child's.
