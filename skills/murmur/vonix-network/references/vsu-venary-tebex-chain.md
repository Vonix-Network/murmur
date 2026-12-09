# VSU ↔ Venary ↔ Tebex rank-apply chain

End-to-end map of how a Tebex donation becomes an in-game LuckPerms rank on a Vonix server. Use when debugging "ranks aren't being applied," "supporter prefix doesn't show in chat," "Tebex webhook isn't doing anything," etc.

## The full chain

```
 Tebex webhook (payment.completed)
        │  hex(HMAC-SHA256(hex(SHA256(rawBody)), secret)) in X-Signature
        ▼
 POST /api/donations/tebex/webhook  (VenaryService Express handler)
        │  HMAC verify (constant-time) → 401 if mismatch
        │  validation.webhook special-case → echo {id} 200
        │  idempotency: insert into tebex_webhooks(id) ON CONFLICT 200{duplicate:true}
        │  parse JSON → payment.completed → handlePaymentCompleted(subject)
        ▼
 findDonationFor(subject)  (subject.custom.donation_id → donations row)
        ▼
 applyRankGrant({userId, rank, donationId, mode, gateway:'tebex'})
        │  UPSERT user_ranks(user_id, rank_id, expires_at, active=1)
        │  logger.info('donations.rank_granted', {...})
        ▼
 ┌───────────────────────────────────────────────────────────────────────┐
 │ Player joins Minecraft server (online-mode=true → real Mojang UUID)   │
 └───────────────────────────────────────────────────────────────────────┘
        │  EventHandler.PLAYER_JOIN registers
        ▼
 RankSyncTask.onJoin(player)  (VSU)
        │  short-circuit if donation_ranks feature disabled OR LP missing
        ▼
 GET /api/minecraft/players/<mojang_uuid>/ranks  (with x-api-key)
        │  → { linked: bool, ranks: [{slug, luckperms_group, expires_at}, ...] }
        ▼
 LuckPermsBridge.setUserGroups(uuid, shouldHave, allManagedGroups)
        │  diff = added/removed (whitelisted to allManagedGroups → never
        │         touches non-donation groups like 'staff' or 'admin')
        │  lp.userManager.saveUser(user)
        ▼
 POST /api/minecraft/audit  (one row per added group: 'rank_apply')
        │                   (one row per removed: 'rank_remove')
        ▼
 mc_audit table — proves the in-game leg ran
```

Two parallel chains hang off `RankSyncTask.onJoin` are NOT needed for the rank-apply proof but live in the same code path:

- **`ServerConfigClient`** polls `GET /api/minecraft/server-config` every 60s (5s initial) to keep VSU's `FeatureRegistry` in sync with the dashboard's feature flags + donation_ranks definitions. **This must hydrate before `RankGroupSyncer` is useful** (see Race #2 below).
- **`PlayerSyncTask`** POSTs `/api/minecraft/players/sync` every N minutes with session-tick playtime deltas. Used by the leaderboard.

## Identities and how they map

| Identity | Where it lives | Used by |
|---|---|---|
| MC UUID (online-mode Mojang) | `linked_accounts.minecraft_uuid` | rank-sync lookup |
| MC UUID (offline-mode hash) | nowhere by design | dev test only — `linked_accounts` has the Mojang UUID, not the offline-hash UUID, so rank sync silently no-ops |
| Venary user id | `users.id` (also `linked_accounts.user_id`) | webhook → applyRankGrant target |
| MC username (display) | `linked_accounts.minecraft_username` | log lines / audit display only |
| Site username | `users.username` | Web UI |
| LP group | `donation_ranks.luckperms_group` | the bridge between Venary and LP |
| Tebex package id | `donation_ranks.tebex_package_id` | basket creation only — webhook uses `custom.donation_id` instead |

**Online-mode is non-negotiable for real rank-apply proof.** An offline-mode test login produces a derived UUID (`6d88d909-...` for "OGPargon") that's NOT in `linked_accounts`. The endpoint returns `{linked: false, ranks: []}` and the user gets no groups. This will look like the chain is broken when it isn't — it's just that you tested with the wrong identity. For local boot tests, flip `online-mode=true` before logging in.

## The 4 bugs that landed in VSU 1.2.0 (June 2026) when proving this chain

These are all in `Vonix-Server-Utilities-Architechtury` and were applied across all 4 templates (1.18.2 / 1.19.2 / 1.20.1 / 1.21.1).

### Bug 1 — Java HttpClient h2c upgrade vs Express

`VenaryClient` built its `HttpClient` with defaults. Java 17 defaults to HTTP/2 with the cleartext `Upgrade: h2c` probe. Express doesn't handle the upgrade → drops the connection → every VSU call to Venary fails silently. **Fix:** add `.version(HttpClient.Version.HTTP_1_1)` to the builder. See `forge-mod-maintenance-fork/references/java-httpclient-http2-h2c-upgrade.md` for the full diagnosis recipe.

### Bug 2 — Race: SERVER_STARTED fires before first /server-config poll

`EventHandler.SERVER_STARTED` triggers `RankGroupSyncer.syncAll()`. `ServerConfigClient.startPolling()` waits 5 seconds before its first fetch. Therefore syncAll() runs with `FeatureRegistry.getDonationRanks()` returning `[]`, no-ops, donation groups are never created/updated. **Fix:** invoke `RankGroupSyncer.syncAll()` from inside `ServerConfigClient.onTick()` immediately after `FeatureRegistry.update(resp)` returns. This way the first successful poll AND every subsequent dashboard change drive a re-sync. Wrap in `try/catch Throwable` because LP can throw and we don't want to break the poller.

### Bug 3 — JSON key mismatch between Venary's emitted shape and VSU's parser

Venary's `/server-config` emits each donation rank as:
```json
{ "slug": "rank_supporter", "display_name": "Supporter", "color_hex": "#ff8800",
  "luckperms_group": "supporter", "weight": 100, "prefix": "[Supporter]",
  "permissions": ["vonixsu.kit.supporter", "vonixsu.home.extra"] }
```

VSU's `DonationRank.parseAll` was reading the old/legacy names: `lp_weight`, `chat_prefix`, `mod_permissions`, `name`. Every field came back zero/empty even when the request succeeded. **Fix:** make the parser accept BOTH key sets (forward-compat with new, backward-compat with old):

```java
String name   = optStr(o, "display_name", optStr(o, "name", slug));
int weight    = o.has("weight")   ? o.get("weight").getAsInt()
              : (o.has("lp_weight") ? o.get("lp_weight").getAsInt() : 0);
String prefix = optStr(o, "prefix", optStr(o, "chat_prefix", ""));
String permsKey = o.has("permissions") ? "permissions" : "mod_permissions";
```

### Bug 4 — LuckPermsBridge.ensureGroupExists never applied permissions

The bridge had a `Map<String,String> meta` parameter but no `List<String> permissions`. `RankGroupSyncer` passed weight + prefix + lp_meta and the actual permission list (`vonixsu.kit.supporter` etc.) went nowhere. **Fix:** add `List<String> permissions` parameter to both `ensureGroupExists` and `applyGroupAttributes`; reconcile permissions on the group's `NodeMap` — add missing, remove obsolete ones in the `vonixsu.*` namespace ONLY (don't touch manual ops perms). Pass `rank.modPermissions` from `RankGroupSyncer`.

The `vonixsu.*`-namespace whitelist is important: it's the analogue of the user-group whitelist that `setUserGroups` uses. Without it, the syncer would yank away permissions an operator added to the group by hand.

## Proving the chain end-to-end without a real Tebex purchase

The operator can't fill in `tebex.privateKey` / `tebex.webstoreIdent` / `cardProcessor=tebex` until Tebex approves the integration — and Tebex demands proof the chain works before they'll approve. Chicken and egg.

**Solution: the `/admin/test-webhook` route, OR a hand-signed loopback POST.** Both exercise the EXACT inbound handler Tebex would hit; only the outbound basket-creation leg is skipped.

```bash
# 1. Flip cardProcessor → tebex (handler's "active processor" gate).
#    Wrap in EXIT trap so it always reverts:
node -e "
  const fs=require('fs');
  const p='/var/www/VenaryService/data/config.json';
  const c=JSON.parse(fs.readFileSync(p,'utf8'));
  c.cardProcessor='tebex';
  fs.writeFileSync(p, JSON.stringify(c,null,2));
"
trap "node -e \"const fs=require('fs'); const p='/var/www/VenaryService/data/config.json'; const c=JSON.parse(fs.readFileSync(p,'utf8')); c.cardProcessor='none'; fs.writeFileSync(p, JSON.stringify(c,null,2));\"" EXIT

# 2. Insert pending donation row (mimic what /checkout would write).
sudo -u postgres psql -d venary_beta -c "
  INSERT INTO donations (id, user_id, rank_id, amount, currency, gateway, status,
                         mc_username, tebex_basket_ident, created_at)
  VALUES ('d_test', '<user_uuid>', 'rank_supporter', 5.00, 'USD', 'tebex', 'pending',
          '<mc_username>', 'basket_test', now()::text);"

# 3. Build + sign payload in-process (Node reads secret directly from config.json
#    — never goes on a command line, never enters argv).
node -e "
  const fs=require('fs'), crypto=require('crypto'), http=require('http');
  const c=JSON.parse(fs.readFileSync('/var/www/VenaryService/data/config.json','utf8'));
  const secret=c.tebex.webhookSecret;
  const payload={
    id: crypto.randomUUID(), type: 'payment.completed', date: new Date().toISOString(),
    subject: {
      transaction_id: 'tbx-proof-'+Date.now(),
      status: { id: 1, description: 'Complete' },
      price:  { amount: 5.00, currency: { iso_4217: 'USD' } },
      basket: { ident: 'basket_test' },
      custom: { donation_id: 'd_test', venary_user: '<user_uuid>', venary_rank: 'rank_supporter' },
    },
  };
  const raw = Buffer.from(JSON.stringify(payload),'utf8');
  const bodyHash = crypto.createHash('sha256').update(raw).digest('hex');
  const sig = crypto.createHmac('sha256', secret).update(bodyHash).digest('hex');
  const req=http.request({host:'127.0.0.1',port:3199,path:'/api/donations/tebex/webhook',
    method:'POST', headers:{'Content-Type':'application/json','X-Signature':sig,'Content-Length':raw.length}},
    r=>{ let b=''; r.on('data',c=>b+=c); r.on('end',()=>console.log(r.statusCode, b)); });
  req.write(raw); req.end();
"

# Expected: 200 OK with {"id":"<uuid>"}
# Verify:
#   SELECT status FROM tebex_webhooks WHERE id='<uuid>';           -- 'processed'
#   SELECT status FROM donations WHERE id='d_test';                -- 'completed'
#   SELECT * FROM user_ranks WHERE user_id='<user_uuid>';          -- new row, expires_at = now+30d
#   curl -H "x-api-key: ..." /api/minecraft/players/<uuid>/ranks   -- ranks: [supporter]
```

After that, the in-game leg requires the player to actually log in to the test server (online-mode, real Mojang account). The instant they join, `mc_audit` gets a `rank_apply` row with `payload.luckperms_group='supporter'`. That row + the LP export (see `forge-mod-maintenance-fork/references/luckperms-rcon-silent-responses.md`) showing `group.supporter` in the user's inheritance is the conclusive evidence Tebex wants.

## What Tebex requires the operator to fill in for production

| Config | Where | Value |
|---|---|---|
| `cardProcessor` | `data/config.json` (or admin UI) | `"tebex"` |
| `tebex.enabled` | same | `true` (already true on most installs) |
| `tebex.privateKey` | same | Tebex Control Panel → Settings → API Tokens (Secret Key) |
| `tebex.webstoreIdent` | same | Tebex → Settings → General → Webstore identifier |
| `tebex.webhookSecret` | same | Generated by Tebex when creating the webhook endpoint |
| `tebex.ipAllowlist` | same | `["18.209.80.3","54.87.231.232"]` per Tebex docs |
| `tebex.publicKey` | same | optional, not used by checkout/webhook |
| `donation_ranks.<row>.tebex_package_id` | DB | numeric package id from Tebex → Packages |
| Tebex dashboard | (operator's Tebex panel) | Add endpoint `https://vonix.network/api/donations/tebex/webhook`, subscribe to `payment.completed`/`payment.refunded`/`payment.dispute.lost`/`payment.declined`, then click Validate |

## Diagnostic short-list when "rank isn't applying"

In order:

1. **TCP capture loopback to :3199.** If you don't see `GET /api/minecraft/server-config` from the mod's JVM, the h2c bug (or something equally upstream of the HTTP call) is biting. `timeout 80 tcpdump -i lo -nn -s 1500 -w /tmp/v.pcap "tcp port 3199"` then read with `tcpdump -r ... -nn -A`.
2. **VSU's `/vonixsu feature` output.** If `config v-1, not yet synced` after >10s of uptime, the poller isn't getting a response. → Bug 1 or Bug 2 territory.
3. **`/vonixsu feature` shows hydration BUT donation groups empty/zero-weight.** → Bug 3 (JSON key mismatch) or Bug 4 (permissions never reached the bridge).
4. **LP export shows correct group definition, user has `group.supporter` inheritance, but no in-game prefix.** Real-time: did the player join AFTER LP loaded the user data? LP holds the user record in memory after join; a rank applied AFTER the join needs the player to reconnect or LP to be force-reloaded for that user.
5. **`mc_audit` has the `rank_apply` row but LP user has no `group.<rank>` inheritance.** Almost certainly LP isn't loaded / not the active permission handler. Confirm `Successfully initialized permission handler luckperms:permission_handler` in `logs/latest.log`.
6. **Mojang UUID mismatch.** The most-missed cause when testing locally. `linked_accounts.minecraft_uuid` must equal the UUID the server saw on join. If you're on offline-mode and not realizing it, fix online-mode first.

## Cross-references

- `forge-mod-maintenance-fork/references/java-httpclient-http2-h2c-upgrade.md` — Bug 1's deep diagnosis.
- `forge-mod-maintenance-fork/references/shaded-slf4j-silent-logging.md` — why VSU produced zero log output making this 10× harder to diagnose.
- `forge-mod-maintenance-fork/references/luckperms-rcon-silent-responses.md` — how to actually read LP state when RCON is silent.
- `forge-mod-maintenance-fork/scripts/rcon.py` — RCON client for inspecting the live server.
