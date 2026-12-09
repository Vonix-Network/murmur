# Build recipe — Venary-side HMAC-authenticated MCP-over-HTTP module

Reusable pattern for any future "Velt-style" backend that needs to expose
curated read/action tools to a separate process (a bot, an automation, another
Hermes profile) safely. The single source of truth is the Postgres tables;
the module is just a thin HTTP transport.

Velt's `velt-mcp` module (June 2026) is the worked example. Open it at
`/var/www/VenaryService/server/modules/velt-mcp/` for the actual code.

## When to reach for this pattern

- Another Hermes profile (or any client) needs a curated subset of Vonix data
  without holding any raw credentials (Pterodactyl key, DB password, SFTP key).
- You want per-tool kill switches, structured audit, and rate-limiting at the
  HTTP layer, not inside the consumer.
- You need to keep the boundary so tight that "full client compromise" means
  "attacker can call the N tools we explicitly registered."

If the consumer can just call `/api/<feature>` like any other Venary client,
you don't need an MCP module — wire it as a normal `server/modules/<feature>/`.
This pattern is specifically for the "separate process, tighter trust model"
case.

## File layout (every module looks like this)

```
server/modules/<name>-mcp/
├── README.md           ← public contract + operator runbook
├── _lib.js             ← loadConfig (cached), ok/fail, isLoopback, DEFAULT_TENANT
├── _smoke-test.js      ← run after restart to verify HMAC + handler dispatch
├── audit.js            ← redactArgs, recordAudit (async, non-blocking)
├── health.js           ← /health endpoint (no auth, no kill switch)
├── hmac.js             ← canonicalRequest + hmacMiddleware
├── index.js            ← router: loopback gate → HMAC → kill-switch → dispatch
├── kill-switch.js      ← killSwitchAllows()
├── rate-limit.js       ← standardLimit, ticketLimit (per-user keyGenerator)
├── admin-router.js     ← /api/admin/<name>/* — CRUD on config + audit + content
└── tools/
    ├── index.js        ← REGISTRY: { tool: { handler, requires_flag, schema_version, rate_class } }
    └── <topic>.js      ← one file per domain area
```

## The 8 non-obvious choices that matter

### 1. Loopback gate FIRST, before body parsing

```js
router.use((req, res, next) => {
    if (!isLoopback(req)) {
        // 404 (not 401) — pretend the endpoint doesn't exist off-box
        return res.status(404).json({ ok: false, error: 'not_found' });
    }
    next();
});
```

`isLoopback()` checks `req.socket.remoteAddress in {127.0.0.1, ::1, ::ffff:127.0.0.1}`. Use 404 not 401 — no surface area leak to port scanners.

### 2. Preserve raw bytes for HMAC

```js
router.use(express.json({
    limit: '64kb',
    verify: (req, _res, buf) => { req.rawBody = buf; },
}));
```

The `verify` callback gives you `req.rawBody` (Buffer). HMAC over `sha256(req.rawBody)`, NOT over `JSON.stringify(req.body)` (which loses key order / whitespace and breaks signature verification).

### 3. PATH in canonical request must include the mount prefix

```js
const path = req.originalUrl;   // '/mcp/velt/tool/vonix_mc_servers'
//   NOT  req.path;             // '/tool/vonix_mc_servers'
```

The client signs the FULL path including `/mcp/<name>` because that's what it
PUTs on the wire. If the client uses just `/tool/x`, the server's
`req.originalUrl` will be `/mcp/<name>/tool/x` and signatures won't match.
Document this in the README — it's the #1 client-side bug.

### 4. Try current key first, fall back to previous key for rotation grace

```js
const expectCurrent = hmacHex(cfg.hmac_key_current, canonical);
if (safeEqHex(expectCurrent, sig)) return next();

if (cfg.hmac_key_previous) {
    const expectPrev = hmacHex(cfg.hmac_key_previous, canonical);
    if (safeEqHex(expectPrev, sig)) return next();
}
return res.status(401).json(fail('invalid_signature'));
```

Zero-downtime key rotation flow: admin UI generates new key, server promotes
current→previous, returns new key once; operator updates client `.env`;
operator clears previous-key slot. During the window, both keys verify.

### 5. Audit log is the contract, not the comments

```js
const auditAndRespond = (status, payload, denyReason = null) => {
    const json = JSON.stringify(payload);
    recordAudit({
        tool_name: name,
        discord_user_id: userId,
        args_summary: redactArgs(req.body),       // redacts /token|key|secret|password|hmac/i
        allowed: !denyReason && (payload && payload.ok === true),
        deny_reason: denyReason,
        response_bytes: bytesOf(json),
        response_preview: previewOf(json),        // first 200 chars
        latency_ms: Date.now() - started,
    });
    res.status(status).json(payload);
};
```

Every dispatch path (kill switch, unknown tool, disabled tool flag, rate limit,
handler success, handler exception) MUST flow through one `auditAndRespond`.
Otherwise you'll have invisible failures during incident response.

`recordAudit` writes async via `db.run(...).catch(logger.warn)` — never block
the response on the audit write.

### 6. Kill switch is checked BEFORE the unknown-tool check

This is the only correct order — otherwise an attacker can use 404s to probe
which tools exist while the system is "disabled":

```js
const k = await killSwitchAllows();
if (!k.allowed) return auditAndRespond(503, fail(k.reason), k.reason);

const tool = getTool(name);
if (!tool) return auditAndRespond(404, fail('unknown_tool'), 'unknown_tool');
```

### 7. Per-tool flags default FALSE; admin enables explicitly

```sql
-- migration seeds:
INSERT INTO velt_mcp_config (tenant_id, enabled, hmac_key_current, tool_flags) VALUES
  ('00000000-...', FALSE, encode(gen_random_bytes(32), 'hex'), '{}'::jsonb);
```

Every individual tool requires its `requires_flag` to be explicitly `true` in
`tool_flags`. Default-off is the right posture. Reads enabled first, action
tools last — `vonix_open_ticket` (or anything that mutates state) stays off
until the dependency tables (e.g. `velt_ticket_routes`) are populated.

### 8. Admin-side proxy for the health endpoint

Browsers in `admin.vonix.network` can't reach the loopback MCP. The admin
dashboard health card MUST go through `/api/admin/<name>/backend-health`,
which proxies the loopback `/mcp/<name>/health` server-side and returns its
JSON. Without this, the dashboard fetch hits nginx's SPA catch-all and gets
`admin.html` back — symptom is "Unhealthy" pill with raw HTML in the value
field.

```js
router.get('/backend-health', async (_req, res) => {
    try {
        const r = await fetch('http://127.0.0.1:3199/mcp/<name>/health',
            { signal: AbortSignal.timeout(3000) });
        res.status(r.status).type('application/json').send(await r.text());
    } catch (e) {
        res.status(502).json({
            ok: false, error: 'backend_unreachable', detail: e.name || 'error',
        });
    }
});
```

## Migration template

Tenant column on EVERY table from day 1, even if you're single-tenant today:

```sql
-- migration NNN_<name>_mcp.sql

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS <name>_mcp_config (
    tenant_id TEXT PRIMARY KEY DEFAULT '00000000-0000-0000-0000-000000000001',
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    hmac_key_current TEXT NOT NULL,
    hmac_key_previous TEXT,
    rate_limit_per_user_per_hour INT NOT NULL DEFAULT 30,
    ticket_rate_limit INT NOT NULL DEFAULT 3,
    audit_retention_days INT NOT NULL DEFAULT 90,
    tool_flags JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMP NOT NULL DEFAULT now(),
    updated_by TEXT
);

CREATE TABLE IF NOT EXISTS <name>_mcp_audit (
    id BIGSERIAL PRIMARY KEY,
    tenant_id TEXT NOT NULL DEFAULT '00000000-0000-0000-0000-000000000001',
    ts TIMESTAMP NOT NULL DEFAULT now(),
    discord_user_id TEXT,
    tool_name TEXT NOT NULL,
    args_summary TEXT,
    response_bytes INT,
    response_preview TEXT,
    allowed BOOLEAN NOT NULL,
    deny_reason TEXT,
    latency_ms INT
);
CREATE INDEX IF NOT EXISTS idx_<name>_mcp_audit_ts ON <name>_mcp_audit (tenant_id, ts DESC);
CREATE INDEX IF NOT EXISTS idx_<name>_mcp_audit_user ON <name>_mcp_audit (tenant_id, discord_user_id, ts DESC);
CREATE INDEX IF NOT EXISTS idx_<name>_mcp_audit_tool ON <name>_mcp_audit (tenant_id, tool_name, ts DESC);

-- Seed a default config row with a freshly generated 32-byte hex key.
INSERT INTO <name>_mcp_config (tenant_id, hmac_key_current, tool_flags) VALUES
  ('00000000-0000-0000-0000-000000000001',
   encode(gen_random_bytes(32), 'hex'),
   '{}'::jsonb)
ON CONFLICT (tenant_id) DO NOTHING;
```

`pgcrypto` extension is needed for `gen_random_bytes`. On Postgres where the
venary user doesn't have CREATE EXTENSION, the operator must run
`CREATE EXTENSION pgcrypto;` as superuser once.

## Client side (the consumer process)

A complete Python httpx client lives at
`~/DEV/VeltSupport/hermes_home/plugins/vonix-minecraft/__init__.py`. Key
pieces:

```python
def _sign(method, path, body_bytes):
    ts = str(int(time.time() * 1000))
    body_hash = hashlib.sha256(body_bytes).hexdigest()
    canonical = f'{method}\n{path}\n{body_hash}\n{ts}'
    sig = hmac.new(KEY.encode(), canonical.encode(), hashlib.sha256).hexdigest()
    return sig, ts

def _call(name, args, discord_user_id):
    path = f'/mcp/<name>/tool/{name}'             # ← full path including mount prefix!
    url = BACKEND.rstrip('/') + f'/tool/{name}'
    body_bytes = json.dumps(body, separators=(',', ':')).encode()
    sig, ts = _sign('POST', path, body_bytes)
    r = httpx.post(url, headers={
        'Content-Type': 'application/json',
        'X-Velt-Signature': sig,
        'X-Velt-Timestamp': ts,
    }, content=body_bytes, timeout=5.0)
    ...
```

Refuse to register any tools if `os.environ['VONIX_MCP_HMAC_KEY']` is missing
or empty — log a single warning, return. Don't error out; the rest of the
client (web search, etc.) should still work.

## File permissions trap

If an agent (or any non-root process) writes new files to
`/var/www/VenaryService/public/` (admin SPA pages, JS, CSS), they land with
mode 600 by default. nginx runs as `www-data` and returns 403 → SPA shows
"Fragment missing — Couldn't load /admin-pages/<file>.html". After ANY write
to `public/`, run:

```bash
chmod -R a+rX /var/www/VenaryService/public/<your-new-files>
```

Existing files in `public/` are 644. Same gotcha applies to
`/var/www/VonixNetworkHome-v13-work/dist/` after each Astro build (already
documented in the main skill body under the PWA section).

## Smoke test order (run after every restart that touches the MCP module)

1. `systemctl restart venary && systemctl is-active venary`
2. `journalctl -u venary -n 30 --no-pager` — check for module load errors
3. `curl -s http://127.0.0.1:3199/mcp/<name>/health` — must return `status:"up"`
4. `node server/modules/<name>-mcp/_smoke-test.js` (with `VELT_HMAC_KEY=*** env)
   — checks HMAC verify (valid + invalid + clock skew), unknown tool, kill switch
5. Hit the admin dashboard's health card — must show green "Healthy" pill

If any step fails, do NOT enable the kill switch. Diagnose first.

## Reference implementation pointers

| Concern | File |
|---|---|
| Migration template | `server/db/migrations/018_velt_mcp.sql` |
| Router + dispatch order | `server/modules/velt-mcp/index.js` |
| HMAC algorithm details | `server/modules/velt-mcp/hmac.js` |
| Audit write pattern | `server/modules/velt-mcp/audit.js` |
| Per-user rate limit keyGenerator | `server/modules/velt-mcp/rate-limit.js` |
| Admin CRUD on config + audit + content | `server/modules/velt-mcp/admin-router.js` |
| Health proxy for admin dashboard | `server/modules/velt-mcp/admin-router.js::/backend-health` |
| Tool registry pattern | `server/modules/velt-mcp/tools/index.js` |
| Smoke test wiring | `server/modules/velt-mcp/_smoke-test.js` |
| Client (consumer) HMAC + dispatch | `~/DEV/VeltSupport/hermes_home/plugins/vonix-minecraft/__init__.py` |

## Open improvements (not yet implemented in velt-mcp)

- `audit_retention_days` is stored but not enforced. Add a daily cron:
  `DELETE FROM <name>_mcp_audit WHERE ts < now() - INTERVAL '<n> days'`.
- The discovery endpoint (`GET /mcp/<name>/tools`) lists everything in the
  registry, ignoring per-tool flags. Acceptable today (it's just tool names)
  but consider adding `?enabled_only=1` for cleaner client introspection.
- The Pterodactyl health check in `health.js` returns `unconfigured` until
  `pterodactyl_settings` is populated. Wire the admin UI's Minecraft section
  to populate it, then the health card flips from `unconfigured` to `up`.
