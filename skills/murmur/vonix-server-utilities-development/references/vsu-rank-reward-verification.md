# VSU rank-reward verification

## Provenance

Distilled from `@session:default/20260623_201336_33cb07`, where the owner asked for Tebex evidence that purchases apply and remove in-game ranks. This reference describes an evidence matrix, not live commerce authorization.

## Required chain

Verify these transitions independently for a test account and exact local/test server:

1. **Join auto-apply:** an entitled account joins; the server applies the expected rank.
2. **Live removal:** entitlement is removed or disabled; the next supported sync removes the rank.
3. **Expiry removal:** an expired entitlement is no longer treated as active.
4. **Public read path:** the public ranks/status endpoint reports the same effective state without exposing private data.
5. **Webhook path:** a simulated Tebex webhook is accepted only with the expected signature/schema and produces the expected state transition.
6. **Restart persistence:** stop/start or reload; the rank state remains correct and does not duplicate.

## Test record

For every transition record:

```text
account: test identity only
server/world: exact disposable target
pre-state: entitlement + effective rank
input: join / expiry / simulated webhook / removal
server evidence: exact log or structured response
post-state: effective rank + public response
repeat: duplicate/retry result
secrets: names/set-state only; never values
```

A simulated webhook proves application logic and validation only. It does not prove Tebex delivery, production credentials, billing, or public commerce readiness.

## Negative cases

- wrong webhook signature;
- duplicate event ID;
- unknown player/account;
- wrong server or tenant;
- malformed rank/expiry fields;
- expired entitlement;
- rank removal after reconnect;
- database unavailable during event;
- partial update or retry;
- client claims a rank that the server does not have.

Expected behavior is deny-safe, idempotent, auditable, and recoverable. Never let the client grant or retain authority.

## Acceptance boundary

| Evidence | Claim supported |
|---|---|
| unit/domain test | state rules and validation |
| local disposable boot | mod initialization |
| simulated webhook | local webhook-to-rank path |
| public endpoint probe | endpoint shape and redaction |
| real Tebex sandbox/test delivery | external integration behavior |
| production delivery | production commerce behavior, only with separate owner authority |

Report missing lanes as `BLOCKED`, not as a green result.
