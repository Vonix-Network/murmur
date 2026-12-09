# Environment-killed runtime gates and gateway interruption

Use this reference when a disposable build/runtime wrapper ends with `Killed`, `SIGKILL`, or exit code `137`, especially when the control-plane gateway also disconnects.

## Evidence model

`137 = 128 + SIGKILL`. It identifies the signal observed by the wrapper, not the actor or cause. Do not classify the candidate as defective from that code alone.

Separate these identities:

- wrapper process and wrapper exit code;
- Forge/Minecraft child PID and child exit code;
- service or cgroup that received the kill;
- kernel/supervisor/user termination event;
- candidate JAR/source identity;
- runtime readiness and user-path evidence.

A gateway shutdown can be a victim of global host memory pressure while the runtime child is only partially initialized. Conversely, a runtime cgroup can kill the Forge child without killing the gateway. Preserve this distinction in the disposition.

## Recovery sequence

1. **Freeze the event.** Preserve wrapper stdout/stderr, runtime logs, timestamps, process/tree identifiers, candidate and dependency hashes, and the exact launch command. Do not rerun an interrupted stop, restart, launch, install, deployment, or other side-effecting command merely because the gateway recovered.
2. **Check candidate drift.** Read the current Git status/tree and artifact hash. If any candidate, support file, generated output, or packet changed during the interruption, issue a successor pin before using old evidence.
3. **Attribute the kill read-only.** Inspect the kernel journal/dmesg for OOM records, the relevant service/cgroup, and bounded memory state. Where available, inspect:
   - `memory.events` (`oom`, `oom_kill`, `high`);
   - `memory.current`, `memory.max`, and `memory.peak`;
   - `/proc/meminfo` and swap state;
   - the wrapper-to-child process tree;
   - service-manager termination records.
4. **Classify conservatively.** Use one of:
   - `global-host-oom`: kernel records show host-wide pressure and identify a control-plane/unrelated process;
   - `runtime-cgroup-oom`: the candidate runtime cgroup/child is identified as the OOM victim;
   - `supervisor-or-user-termination`: an explicit stop/timeout/supervisor event exists;
   - `candidate-native-failure`: a candidate-specific fatal exception, linkage failure, Mixin failure, or deterministic source error is present;
   - `environmental-attribution-incomplete`: termination is known but the victim/cause is not independently identified.
5. **Preserve partial evidence.** Exact artifact discovery, metadata acceptance, entrypoint loading, Mixin-config preparation, and pre-`Done` progress are useful loader evidence only. They do not prove `Done`, target-class transformation, client rendering, or bug resolution. A dedicated-server `Done` line would still not prove a client-render path.
6. **Write the blocker.** Record the classification, exact unavailable gates, evidence paths/hashes, and forbidden conclusions. Use `BLOCKED` or an equivalent environmental disposition instead of `FAILED` when the candidate has no demonstrated defect.
7. **Retry only under a new gate.** A later attempt must use a fresh memory-safe disposable environment, explicit resource bounds, the exact pinned candidate, and new logs. Keep the original event immutable and compare the new candidate/artifact identity before accepting any result.

## Reporting template

```text
runtime_gate=BLOCKED
termination=exit-137/SIGKILL
wrapper_identity=<path or PID>
child_identity=<path/PID or unknown>
attribution=global-host-oom|runtime-cgroup-oom|supervisor-or-user-termination|candidate-native-failure|environmental-attribution-incomplete
partial_evidence=<exact loader/runtime markers>
unavailable=<Done/transformation/client-render/etc.>
candidate_defect=not-demonstrated|demonstrated
replay=not-performed-after-interruption
next_gate=<fresh bounded runtime and exact evidence required>
effects=NOT_PERFORMED
```

## Pitfalls

- Treating exit `137` as proof that the Forge JVM was the OOM victim.
- Treating a gateway reconnect or process completion as proof the runtime completed.
- Rerunning an old restart/stop/launch command after a gateway interruption and losing the original event boundary.
- Calling partial loader logs a successful server or client test.
- Reusing a verifier verdict after the candidate, artifact, logs, manifest, or support files changed.
- Copying raw secret-bearing service diagnostics into a packet; retain only approved metadata and redacted evidence.

## Session-derived pattern

A useful pattern is: wrapper `Killed`/exit `137`, Forge world-generation progress below `Done`, and kernel records naming a Hermes gateway Java process as the OOM victim. That combination supports `global-host-oom` or `environmental-attribution-incomplete` for the runtime gate; it does not establish that the candidate caused the kill or that the client-render crash is fixed.
