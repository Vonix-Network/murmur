# Cross-domain staged-effect resume after gateway loss

Use this reference when an interrupted Hermes session was orchestrating a staged external effect such as a Pterodactyl modpack swap.

## Resume rules

1. Treat previously issued power/effect commands as already executed. Do not replay or issue a duplicate verification whose sole purpose is to confirm that same command. Resume from durable records and the next open gate.
2. Reopen the exact candidate/pin, artifact hash, transfer/read-back log, worker/process handle, and effect ledger. A preserved todo item is not evidence that its gate remains open.
3. Reuse source or transfer evidence only when the exact file/path/digest/remote target still matches. A material change to a candidate, helper, launcher, test setting, or artifact creates a successor and invalidates prior candidate-specific evidence.
4. Missing terminal output, timeout, notification loss, or process-active state is incomplete—not success.

## External effect and capability gates

- A capability report is advisory until the exact effector invocation and read-back path are proven. Do not claim a backup, upload, recursive manifest, SFTP route, or verifier is fixed because it appears in a capability list.
- A staged upload is not a deployment. Keep the separately authorized effect boundary explicit.
- If a backup route cannot produce a durable artifact and read-back, record the limitation. Rename-only rollback is not a backup and requires separate owner authorization.
- R3/R4 candidates still require independent read-only verification of the exact pin. Provider or setup failure is a blocker, never a lower-risk verdict.

## Runtime acceptance after resume

Bind readiness to the current exact candidate and run. Require the intended readiness marker, required component initialization, and no immediate watchdog/crash/fatal shutdown. A run that reaches readiness and later watchdog-crashes is not stable acceptance; retain and classify the crash report.

Keep test-only ports, worlds, JVM flags, watchdog overrides, and synthetic fixtures out of production.

## Recovery record

```text
STATUS=<candidate or blocked state>
CANDIDATE=<path and digest>
LAST_COMPLETED_GATE=<named gate>
NEXT_GATE=<named gate>
REPLAY_PROHIBITED=<prior effects>
REMOTE_READBACK=<paths/counts/hashes or unavailable>
RUNTIME_EVIDENCE=<current run and readiness/fatal result>
VERIFIER=<independent route and verdict, or blocker>
LIVE_EFFECTS=<not performed or exact effect>
```

This reference complements the main state-machine and acceptance rules; it does not authorize effects.
