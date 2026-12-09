# Bounded external-state workflow gates

Use this matrix when a candidate orchestrates a customer-owned or external stateful system (game panel, backup service, deployment target, filesystem, or runtime) without making the platform the system of record.

## Capability closure

- Model each required operation as a named capability, not merely a method on a client protocol.
- Maintain an explicit live-capability declaration per adapter. A method stub, mock implementation, or transport route is not evidence that the capability is live.
- If a capability is absent, return a stable `blocked:effector` result before any mutation. Do not expose a generic raw mutator as a substitute.
- Keep policy/state-machine tests able to run against fakes, but label them candidate-policy evidence; they do not prove external effectors.

## Ordered workflow

1. Bind tenant, target, operation/idempotency identity, and exact scope.
2. Re-read target ownership and identity immediately before effects.
3. For production fallback, require a separate explicit confirmation bound to the target and operation.
4. Take fresh storage/headroom and world/resource-size evidence; reject missing, stale, contradictory, or insufficient measurements.
5. Request a backup with an idempotency key and capture its returned identity.
6. Independently read back terminal backup completion, non-empty/readable archive evidence, identity/world binding, timestamp, and integrity evidence. Listing existing backups is not proof that this run created one.
7. Persist and read back the retained-backup note before deployment.
8. Apply only the bounded artifact/file scope; enforce path containment and size/count limits.
9. Read back readiness, exact requested change/mod signatures, and runtime logs/state. Transport acceptance is not success.
10. Record terminal outcome, partial effects, unknown state, and recovery/rollback requirements durably.

## Failure and review rules

- A timeout or interrupted side-effecting call yields `UNKNOWN` until state is inspected; do not retry blindly.
- A completed backup without readable/integrity/world-identity evidence is not a verified backup.
- A successful power action proves only request delivery; it does not prove boot, mod loading, or user-path behavior.
- Acceptance of the workflow candidate never authorizes production mutation, deployment, publication, or customer messaging.
- Independent verification must inspect the same pinned candidate and distinguish policy evidence, live external evidence, and unavailable effectors.
- If the external adapter remains incomplete, the correct final disposition is a useful policy candidate plus a clear live `blocked:effector` boundary, not a fabricated end-to-end success claim.
