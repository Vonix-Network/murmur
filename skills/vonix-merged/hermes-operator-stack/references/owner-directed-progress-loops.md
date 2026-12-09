# Owner-directed progress loops

Use when an owner explicitly wants Hermes to keep a long-running operation updated at a named cadence and rejects the normal notifier/cron route.

## Procedure

1. Read the managed worker state, exact status path, and owner-supplied destination ID.
2. If an automatic notifier is active, stop only that notifier and verify the managed worker is unchanged. Do not start a duplicate worker.
3. Confirm the current `hermes send` syntax from live help. Use one direct Hermes-owned loop with a lock and durable log.
4. Repeat the exact owner cadence:

```text
sleep <interval>
read status
collect at most one cheap live-progress signal
send one direct update
record timestamp, phase, signal, and message ID/result
```

5. Skip only probes that are non-required and materially slower than the managed operation (for example recursive `du` over NFS), plus explicitly waived gates. Do not skip required integrity, candidate, prune, acceptance, or effect gates.
6. Stop after `COMPLETE` or `BLOCKED` and send one terminal update. If direct delivery is uncertain, do not blindly retry and create duplicates.

## Reporting

Keep updates short: current phase, live progress signal, why any required slow stage remains necessary, effects not performed, and next gate. Never expose credentials, signed URLs, raw logs, or protected payloads. A successful CLI send with a returned ID is not `readback=PASS` without an independent exact-message fetch.
