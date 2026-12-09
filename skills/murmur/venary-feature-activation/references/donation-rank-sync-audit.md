# Donation-rank and Minecraft sync audit

Use this reference for a read-only audit of a Venary donation entitlement path that is expected to reach one or more Minecraft servers. It is a diagnostic procedure, not deployment authority.

## 1. Pin the live scope

Record the canonical Venary checkout, service unit, database, mapped `mc_servers` rows, panel lane, server IDs, Minecraft/loader identities, and the exact source/candidate disposition. Treat `ACCEPTED_SOURCE_ONLY` and an accepted companion candidate as source evidence only.

Do not begin with a payment webhook replay or a player-impacting server action. First prove the read-only halves independently.

## 2. Check the site entitlement half

Run targeted policy/guest-link/companion tests from the canonical checkout. Record the exact pass/fail count and exit status. If a test contains a fixed expiry date, compare it with the current clock before interpreting the failure; a fixture that has naturally expired is stale test data, not an implementation regression.

Use secret-safe aggregate queries through peer-authenticated Postgres. Never select passwords, tokens, API keys, emails, UUIDs, usernames, guest names, raw donation IDs, or applicant payloads into the report.

Useful aggregate checks:

```sql
SELECT
  COUNT(*) AS total_user_rank_rows,
  COUNT(*) FILTER (WHERE active = 1 AND status = 'active') AS active_rows,
  COUNT(*) FILTER (
    WHERE active = 1 AND status = 'active'
      AND (expires_at IS NULL OR expires_at::timestamptz > NOW())
  ) AS unexpired_rows,
  COUNT(*) FILTER (
    WHERE active = 1 AND status = 'active'
      AND (expires_at IS NULL OR expires_at::timestamptz > NOW())
      AND EXISTS (SELECT 1 FROM linked_accounts la WHERE la.user_id = ur.user_id)
  ) AS unexpired_linked_rows
FROM user_ranks ur;

SELECT
  COUNT(*) FILTER (WHERE status = 'completed') AS completed_donations,
  COUNT(*) FILTER (
    WHERE status = 'completed'
      AND user_id IS NOT NULL
      AND EXISTS (SELECT 1 FROM linked_accounts la WHERE la.user_id = d.user_id)
  ) AS completed_with_mc_link
FROM donations d;

SELECT
  COUNT(*) FILTER (WHERE event_type = 'rank_apply') AS rank_apply_events,
  COUNT(*) FILTER (WHERE event_type = 'rank_remove') AS rank_remove_events,
  COUNT(*) FILTER (WHERE event_type = 'sync') AS sync_events
FROM mc_audit;
```

A completed donation without a linked Minecraft account is site-side success only. Zero sync audit events means no Minecraft application has been evidenced, regardless of payment or grant rows.

## 3. Probe the Venary transport contract

For each mapped server, obtain the API key only through shell substitution or an approved secret-safe helper; never print it or place it literally in a command. Probe:

- `/api/minecraft/server-config`
- `/api/minecraft/companion/v1/discover`
- `/api/minecraft/companion/v1/players/<uuid>/entitlement` for a redacted test identity when an authorized test identity exists
- `/api/minecraft/players/<uuid>/ranks` for the legacy route when relevant

Report only HTTP status, contract/version, feature booleans, rank count, action, and safe rank/group identifiers. Verify that `donation_ranks` is enabled for the exact server; an empty feature table normally means the feature is false by default.

Do not call a route `healthy` because it returns `200`: require the expected feature state, a correctly linked entitlement, and action/state consistency. For expiry, `action=remove` with `status=active` is a failed response contract even if the action appears directionally correct.

## 4. Inspect downstream server artifacts

First obtain the current Pterodactyl inventory and pin each server by panel lane, human name, and server ID. Use read-only snapshots for fresh state. Skip any explicitly protected server unless the owner authorizes it in the current request.

Use the current installed-mod finder for exact artifact evidence:

- search `vsu` to identify the core VSU JAR and version;
- search `companion` (and the exact companion artifact name when known) to identify the transport companion;
- inspect metadata when a match exists.

A VSU core JAR without the separately deployed companion is not an end-to-end bridge. A server `running` snapshot is not boot/readiness or sync proof. Record offline servers as unverified, not failed, unless the requested claim requires them to be active.

## 5. Disposition the chain

Mark each cell independently:

- catalog/rank definition;
- payment receipt;
- transactional entitlement grant;
- linked Minecraft identity;
- server feature enablement;
- companion/core artifact installation;
- transport read-back;
- LuckPerms/group application;
- join/reconnect resynchronization;
- apply/remove audit evidence.

Use `PASS`, `PARTIAL`, or `BLOCKED` per cell. The end-to-end result is `PASS` only when the exact target server, exact artifact, linked test identity, feature state, transport response, downstream application, and audit/read-back all pass. Otherwise report the precise weakest cell and leave all effects unperformed.

## 6. Recommended evidence report

Return:

```text
STATUS=PASS|PARTIAL|BLOCKED
SITE_ENTITLEMENT=PASS|PARTIAL|BLOCKED
MINECRAFT_TRANSPORT=PASS|PARTIAL|BLOCKED
SERVER_ARTIFACTS=PASS|PARTIAL|BLOCKED
AUDIT_READBACK=PASS|PARTIAL|BLOCKED
TEST_GATE=PASS|STALE_FIXTURE|FAIL
BLOCKERS=<exact cells>
EFFECTS=NOT_PERFORMED|EXACTLY_RECORDED
```

Separate historical/source acceptance from current live readiness. Name missing artifact installation, disabled feature rows, absent Minecraft links, stale tests, and semantic response defects explicitly rather than collapsing them into “sync broken.”
