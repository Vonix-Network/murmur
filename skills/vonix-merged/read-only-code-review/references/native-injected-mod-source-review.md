# Native injected-mod source review

Use this branch for source safety reviews of Windhawk mods, DLL hooks, overlays, shell extensions, injectors, and other native code loaded into third-party processes.

## Review contract

1. Pin the supplied file or repository path, local SHA-256, source revision, and scope. Review the complete file; a pasted excerpt, redacted metadata block, compiled binary, or repository landing page is not equivalent evidence.
2. Separate two verdicts:
   - **malicious-behavior review:** outbound transport, process execution, persistence, credential/input capture, privilege escalation, code injection, and destructive writes;
   - **runtime-safety review:** broad injection scope, hooked APIs, memory/file/handle lifetime, thread priority, resource bounds, failure handling, unload behavior, and user-visible side effects.
   A clean malicious-behavior result does not make an injected native mod low-risk.
3. If a trusted upstream is claimed, fetch the exact public raw source and revision, compare normalized source programmatically, and report whether the functional body matches. Do not treat a matching name, author, version, or transport success as provenance proof.
4. Inventory suspicious APIs from source after removing comments and string literals to reduce false positives. Classify each hit by actual call site and access level; for example, `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)` used only to read an executable path is not equivalent to process injection.
5. For `@include *` or equivalent all-process scope, trace every hook, worker thread, overlay window, screenshot/capture path, cache, and teardown path. Treat the mod as code executing with the host process's user privileges across the desktop.
6. Report exact file:line evidence and keep confirmed behavior, conditional risk, unrun checks, and external blockers separate. Do not give an unconditional “safe” verdict for source-only review.

## High-value checks

- **Transport/execution:** WinHTTP/WinINet/sockets/curl, URL fetches, `CreateProcess`, `ShellExecute`, `system`, `WinExec`, and command interpreters.
- **Collection:** keyboard hooks/state, clipboard, credential stores, browser/profile paths, token APIs, raw input, and screen/window capture. Capture may be legitimate for an animation, but document that it handles user-visible pixels and whether data leaves memory.
- **Persistence/destruction:** autorun/service/task registration, startup paths, file writes/deletes, registry writes, scheduled tasks, and destructive shell operations.
- **Injection/privilege:** `VirtualAllocEx`, `WriteProcessMemory`, `CreateRemoteThread`, unrestricted process access, token privilege changes, undocumented syscall use, and cross-process handle duplication.
- **Native lifetime:** unchecked GDI/COM/D2D allocation failures, ignored capture results, unbounded bitmap caches, detached workers, high-priority threads, stale HWNDs, and teardown that releases shared objects before worker count is proven zero.
- **Metadata integrity:** if README/settings/compiler metadata are elided or replaced by placeholders, compare against the complete trusted source and tell the owner not to install the redacted copy.

## Reporting shape

```text
VERDICT=NO_OBVIOUS_MALICIOUS_BEHAVIOR|SUSPICIOUS|BLOCKED
SCOPE=<injection/hook/capture scope>
PROVENANCE=<exact source comparison and revision, or unknown>
MALICIOUS_SURFACE=<network/process/persistence/collection/privilege findings>
RUNTIME_RISKS=<crash/resource/privacy/compatibility findings>
EVIDENCE=<local hash, URLs, commands, file:line references>
LIMITS=<source-only, binary/build/toolchain/runtime checks not performed>
RECOMMENDATION=<official source, staged test, exclusions, rollback path>
```

## Windhawk-specific pitfalls

- `@include *` is intentionally broad and overrides the assumption that only one target application is affected.
- `PrintWindow`/screen capture can be expected animation input, not exfiltration; still record the privacy and memory-lifetime implications.
- A bounded unload wait is not proof of a safe unload unless the post-wait worker count is checked and shared resources remain valid until all workers exit.
- Keep the official source's full settings block. Placeholder README/settings text may be non-executable but can change defaults or make the candidate incomplete.
