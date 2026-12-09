<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Detached CLI lifecycle

- Do not rely on `terminal(background=True, persist_on_release=True)` to survive a `gateway_turn_interrupt`; that interrupt can terminate the process tree. For an owner-authorized durable run, use a detached user service and retain its unit name, PID, exact argv, pin, transcript and final-message paths.
- Verify the selected service environment before inference. A user manager need not inherit the shell's Python, Node or Cargo paths. Run the installed CLI's absolute `--version` path there first. Use the verified Python interpreter, an explicit nonsecret PATH, and optionally the package's installed native Codex binary; do not install missing dependencies into active Hermes merely to repair a launcher.
- A verified launch shape is `terminal(command="systemd-run --user --collect --unit=<unique-owned-unit> --property=Type=exec --property=Restart=no --property=StandardOutput=append:<owned-log> --property=StandardError=append:<owned-log> <verified-python> -I -B <pinned-runner> <lane>", timeout=30)`. Resolve all placeholders from the current packet. Read back with `systemctl --user show <unit> --property=ActiveState,MainPID,ExecMainStatus --no-pager`, then inspect the actual CLI transcript and child PID. A live wrapper is not evidence that inference or coding started.
- Preserve interrupted attempts. Before retrying, prove the old wrapper/client are dead, the lease is free, the candidate and inherited dirty patches match the pin, and no sibling owns the same paths. Use a new attempt directory. A pre-client interpreter/PATH failure is not a provider or entitlement diagnosis.
- When sandboxed builds use per-attempt scratch/Cargo paths, include those exact directories in the writable allowlist. Use isolated cache metadata and read-only dependency-cache references rather than granting writes to an entire credential-bearing home directory.
- Record the child CLI exit code and tool/file-change evidence separately from the wrapper/service exit. Do not accept a zero-exit supervisor after a failed client. Clean up only exact owned failed units; do not restart production services or unrelated jobs.

### External worker lifecycle

Provider-specific commands belong in the selected CLI reference. These rules are provider-neutral.
