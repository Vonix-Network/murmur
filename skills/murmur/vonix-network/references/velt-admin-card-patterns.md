# Velt admin-card patterns — backend health rendering + Pterodactyl seeding

Two reusable patterns that landed during the 2026-06-22 admin/disadmin FUI redesign session. Both are general enough to apply outside Velt — any admin card that consumes a nested-object health response, or any Venary feature that needs Pterodactyl credentials.

## 1. Seeding `pterodactyl_settings` from existing Hermes MCP env (zero operator paste)

**When to use:** Velt Backend Health shows `deps.pterodactyl: "unconfigured"`. `vonix_mc_status` returns smartPing-only data. Admin Minecraft pages can't fetch real CPU/RAM from the panel. There's no admin UI for the `POST /api/pterodactyl/settings` endpoint.

**Why this works:** the host already has a working `pterodactyl-mcp` MCP server wired into Hermes for `thegamehosting.com`, with creds at `~/.hermes/.env` as `PTERODACTYL_PANEL_URL` and `PTERODACTYL_CLIENT_API_KEY`. Single source of truth — Venary, Velt MCP, and the Hermes Pterodactyl MCP all point at the same panel. No re-paste required.

**Seed script (run from `/var/www/VenaryService`):**

```bash
cd /var/www/VenaryService && /root/.nvm/versions/node/v22.22.2/bin/node -e '
  const fs = require("fs");
  const env = Object.fromEntries(
    fs.readFileSync("/root/.hermes/.env","utf8").split("\n")
      .filter(l => l && !l.startsWith("#") && l.includes("="))
      .map(l => { const i=l.indexOf("="); return [l.slice(0,i).trim(), l.slice(i+1).trim().replace(/^["]|["]$/g,"")]; })
  );
  const url = env.PTERODACTYL_PANEL_URL;
  const k = env.PTERODACTYL_CLIENT_API_KEY;
  if (!url || !k) { console.error("missing env"); process.exit(2); }
  const { spawnSync } = require("child_process");
  function ins(key, value){
    const r = spawnSync("sudo",["-u","postgres","psql","-d","venary_beta","-v","ON_ERROR_STOP=1","-c",
      "INSERT INTO pterodactyl_settings (key, value) VALUES ($tag$"+key+"$tag$, $tag$"+value+"$tag$) ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value"
    ], {stdio:["ignore","pipe","pipe"]});
    if (r.status!==0) { console.error("FAIL", key, r.stderr.toString()); process.exit(3); }
  }
  ins("base_url", url);
  ins("api_key", k);
  ins("server_id", "_dynamic");   // placeholder row that legacy validation expects
  console.log("seeded");
'
systemctl restart venary
curl -s http://127.0.0.1:3199/mcp/velt/health | python3 -m json.tool
```

**Why Node + spawnSync, not bash + psql:**
- The api_key never appears in shell argv (it's passed via `spawnSync` argument array which goes straight to the syscall, not through `/bin/sh` parsing).
- `$tag$...$tag$` Postgres dollar-quoting avoids the SQL-injection escape dance for keys that may contain quotes / backslashes.
- Reading `.env` with a Node parser handles `KEY="value"` and `KEY=value` consistently (the bash parser breaks on the former).

**Verification (presence-only — never `SELECT value` from this table):**

```bash
sudo -u postgres psql -d venary_beta -tAc "SELECT key FROM pterodactyl_settings ORDER BY key;"
# expect:  api_key
#          base_url
#          server_id
```

`SELECT value` or `SELECT *` trips the trust-gate's SQL credential-dump guard because the `api_key` column matches `\bapi_?key\b`. You don't need to read the value to confirm the seed worked — the COUNT(*) and column-list-only queries are sufficient. The Velt health endpoint flipping `deps.pterodactyl` from `unconfigured` to `up` after `systemctl restart venary` is the real verification.

**Generalizes to:** any Venary module that reads config from a `*_settings` key/value table and accepts credentials via either the admin UI or env-seeded rows. Same pattern applies to future `vonai_settings`, `tradurai_panel_settings`, etc.

## 2. Nested-object render pattern for admin Backend Health cards

**When to use:** an admin card consumes a health/status endpoint whose response shape is a nested object (deps map, config map, etc.). Naive `JSON.stringify(v)` rendering on object values produces inline blobs in `<dd>` cells that look like raw debug output. Operator will flag this immediately.

**Canonical implementation:** `/var/www/VenaryService/public/js/admin/pages/velt-dashboard.js::loadHealth()` (shipped 2026-06-22, commit `21fbb1a`). Supporting CSS in `/var/www/VenaryService/public/css/components/admin-velt.css` under `/* Backend health: nested deps/config rendering */`.

**Renderer recipe (copy-paste-modify):**

```js
// Status pill class for individual dep entries (up/down/degraded/unconfigured)
const depPill = (state) => {
  const s = String(state || '').toLowerCase();
  const cls = s === 'up' ? 'ok'
            : s === 'down' ? 'off'
            : s === 'degraded' ? 'warn'
            : 'muted'; // unconfigured / unknown
  return `<span class="admin-pill admin-pill--${cls}"><span class="admin-pill__dot"></span>${escapeHtml(s || 'unknown')}</span>`;
};

// Pretty-printer for nested values
const renderValue = (key, v) => {
  if (v == null) return '<span class="u-mono u-muted">—</span>';
  if (typeof v !== 'object') {
    // Friendly uptime: turn seconds → "1h 5m 22s (3922)"
    if (key === 'uptime_s' && Number.isFinite(+v)) {
      const n = +v;
      const h = Math.floor(n / 3600);
      const m = Math.floor((n % 3600) / 60);
      const s = n % 60;
      const parts = [];
      if (h) parts.push(h + 'h');
      if (m || h) parts.push(m + 'm');
      parts.push(s + 's');
      return `<span class="u-mono">${escapeHtml(parts.join(' '))} <span class="u-muted" style="margin-left:6px;font-size:11px;">(${n})</span></span>`;
    }
    if (typeof v === 'boolean') {
      return `<span class="admin-pill admin-pill--${v ? 'ok' : 'muted'}"><span class="admin-pill__dot"></span>${v ? 'true' : 'false'}</span>`;
    }
    return `<span class="u-mono">${escapeHtml(String(v))}</span>`;
  }
  // Object: render as inline rows
  if (key === 'deps') {
    return `<div class="velt-health__deps">` + Object.entries(v).map(([dk, dv]) =>
      `<div class="velt-health__dep-row"><span class="velt-health__dep-label">${escapeHtml(dk)}</span>${depPill(dv)}</div>`
    ).join('') + `</div>`;
  }
  // Generic nested object (e.g. config): inline kv chips
  return `<div class="velt-health__kv-grid">` + Object.entries(v).map(([dk, dv]) => {
    const inner = typeof dv === 'boolean'
      ? `<span class="admin-pill admin-pill--${dv ? 'ok' : 'muted'}"><span class="admin-pill__dot"></span>${dv ? 'true' : 'false'}</span>`
      : `<span class="u-mono">${escapeHtml(String(dv))}</span>`;
    return `<div class="velt-health__kv-row"><span class="velt-health__kv-label">${escapeHtml(dk)}</span>${inner}</div>`;
  }).join('') + `</div>`;
};

// Pretty label per known key — extend per use case
const labels = {
  status: 'Status',
  version: 'Version',
  uptime_s: 'Uptime',
  deps: 'Dependencies',
  config: 'Configuration',
};

// Render
host.innerHTML = `
  <div class="velt-health__line">
    <span class="admin-pill admin-pill--${ok ? 'ok' : 'off'}">
      <span class="admin-pill__dot"></span>${ok ? 'Healthy' : 'Unhealthy'}
    </span>
  </div>
  <dl class="admin-drawer-kv velt-health__kv" style="padding:12px 16px;margin:0;">
    ${Object.entries(r || {}).slice(0, 8).map(([k, v]) =>
      `<dt>${escapeHtml(labels[k] || k)}</dt><dd>${renderValue(k, v)}</dd>`
    ).join('')}
  </dl>`;
```

**Supporting CSS classes** (paste into the consuming card's CSS file):

```css
.velt-health__kv dt {
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-3, #8A7CA5);
  font-weight: 600;
  padding: 8px 0 4px;
}
.velt-health__kv dd { margin: 0 0 10px; padding: 0; font-size: 13px; color: var(--text-1, #F5F0FF); }
.velt-health__deps { display: flex; flex-wrap: wrap; gap: 6px 10px; }
.velt-health__dep-row {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 4px 10px 4px 8px;
  border-radius: 999px;
  background: rgba(124, 58, 237, 0.06);
  border: 1px solid rgba(192, 132, 252, 0.14);
}
.velt-health__dep-label {
  font-size: 11px; font-weight: 600; text-transform: lowercase;
  color: var(--text-2, #B8A8D4);
  font-family: var(--font-mono, JetBrains Mono, ui-monospace, monospace);
}
.velt-health__kv-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 6px 12px;
}
.velt-health__kv-row {
  display: flex; justify-content: space-between; align-items: center;
  gap: 10px; padding: 4px 0;
  border-bottom: 1px solid rgba(192, 132, 252, 0.06);
}
.velt-health__kv-row:last-child { border-bottom: 0; }
.velt-health__kv-label {
  font-size: 11px; font-weight: 600; text-transform: lowercase;
  color: var(--text-3, #8A7CA5);
  font-family: var(--font-mono, JetBrains Mono, ui-monospace, monospace);
}

/* Pill variants used by backend health (in case admin-pill--warn / --muted aren't already defined) */
.admin-pill.admin-pill--warn {
  background: rgba(251, 191, 36, 0.14);
  border: 1px solid rgba(251, 191, 36, 0.32);
  color: #FBBF24;
}
.admin-pill.admin-pill--warn .admin-pill__dot { background: #FBBF24; }
.admin-pill.admin-pill--muted {
  background: rgba(184, 168, 212, 0.10);
  border: 1px solid rgba(184, 168, 212, 0.22);
  color: var(--text-3, #8A7CA5);
}
.admin-pill.admin-pill--muted .admin-pill__dot { background: var(--text-3, #8A7CA5); }
```

**Reuse for:**
- Appeals service health card
- Pterodactyl resource snapshots (CPU/RAM/disk maps)
- Discord-bot uptime card (deps: api, gateway, voice; config: shard count, intent flags)
- Tradurai api/worker/vault health composite card
- Any future `/health` endpoint exposed via admin

The labels map is the only thing that needs per-use customization. Everything else generalizes via the recursive renderer.

## Pitfall — Velt health endpoint must be reached via the admin proxy, not direct loopback

The Velt MCP at `/mcp/velt/health` is loopback-only — nginx doesn't proxy it on the admin subdomain. Admin UI cards MUST call `/api/admin/velt/backend-health` (the admin-router-side proxy in `server/modules/velt-mcp/admin-router.js`), NOT `/mcp/velt/health` directly. Wrong path returns the admin SPA HTML fallback (`admin.html`) instead of JSON, which then crashes any consumer that does `JSON.parse(response)` or `r.status === 'up'`. The mistake is easy to make in `velt-dashboard.js` because the file imports both `api` and `VeltApi` — `api.get('/backend-health')` would hit `/api/backend-health` (wrong), `VeltApi.get('/backend-health')` hits `/api/admin/velt/backend-health` (correct).

**Smell test:** if a "Backend health" card shows the literal text `<!DOCTYPE html>` or the page title appearing as the value of a field, the loopback URL is being called directly. Switch to the admin-proxy import.
