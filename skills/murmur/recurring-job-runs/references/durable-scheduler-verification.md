# Durable scheduler verification

Use this procedure when a recurring scheduler claims that a registered job survives a hard process death and remains slot-idempotent.

## Procedure

1. Use the local candidate binary, a disposable home, an isolated config, and no provider token when the scheduler path does not require one. Enable the literal production config key. Start the first process and register exactly once through the real API.
2. Wait for a terminal `RunRecord` in the durable JSONL log. Read the first slot number from that log and preserve the exact line; do not take the slot from memory or a process log.
3. Kill the known first-process PID with `SIGKILL`, verify that PID is dead, and verify that the durable job registry exists. Start the second process on the same home without calling the registration API.
4. Read the JSONL log immediately after restart. The original slot must occur exactly once. Wait for one distinct next-slot record and require it to be exactly one interval later. Quote both JSONL records and record `records_before_kill=1` plus the post-next-slot total.
5. Run a negative control that disables restore for the second process and verify that it exposes no job. Separately test the gap case: a valid registry with no scheduler log must restore an unfired job and must not be treated as a missing-registry refusal.
6. Test corrupt/unsupported registries and a missing registry beside an existing log as explicit startup refusals. The recovery path is manual: `doctor` names the registry file, and the operator repairs or restores it from a trusted copy before restarting. Never silently start with zero jobs.

## Evidence and interpretation

- A successful health endpoint or process start is only liveness evidence.
- The durable JSONL records are the acceptance evidence for slot identity and idempotency.
- The registry snapshot is the acceptance evidence that the job definition survived; inspect its job id, mission text, effect class, interval, and first due slot.
- A no-token probe may record a provider failure while still proving scheduler persistence and slot recording. Report mission execution separately; do not relabel the failed mission as successful.
- The registration response is supporting evidence only. The absence of a second registration call plus the restored registry and next-slot record is what proves registration survived.
