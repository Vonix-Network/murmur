# vonix_paste — Implementation Reference

Added 2026-07-17. Gives Nyx a tool to upload long content to a public paste URL so Discord's 2000-char limit is never a blocker.

## Security status — do not deploy the original sample unchanged

The original implementation below documents the historical deployment, but a later audit found that it treats paste upload as a formatting helper rather than a public data-egress boundary. Before enabling it on a public bot:

- Scan or reject credential-shaped values, private IPs, internal paths, and other sensitive data **before** the third-party request. The final Discord-output scrubber runs too late to protect tool arguments.
- Ensure MCP audit serialization does not persist the raw `content` string or its first N characters; key-name-only redaction misses secrets embedded inside opaque text.
- Require explicit user confirmation before exporting user-supplied crash logs or diagnostics to a public anonymous service. Auto-pasting model-authored long answers can remain separate.
- Add a small upstream response-byte cap, a total wall-clock deadline, and strict validation that the returned URL has the expected scheme and host. A socket inactivity timeout alone is not a total deadline.
- Derive `discord_user_id` from trusted gateway/session context and overwrite any body-supplied value before rate limiting or audit attribution.
- Make activation reproducible: add an idempotent migration/config merge for `tool_flags.vonix_paste`, then verify backend registry, DB flag, plugin schema, trust-gate allowlist, and live dispatch as separate layers.

Keep any live flag disabled until these gates are implemented and tested. Use synthetic secret markers in tests; never test with real credentials.

## Backend: paste.rs

- Anonymous POST to `https://paste.rs/` with plain-text body
- Returns a public URL (`https://paste.rs/<id>`) in the response body
- No API key or account; do not assume undocumented rate limits, retention, privacy, or availability guarantees
- **Measured ceiling is 250 KB, not 10 KB.** 300 KB uploads complete (HTTP 201); 512 KB fails (503). Treat **HTTP 206 as a FAILURE** — it means the host truncated the body and the end of the content vanished. A 10 KB cap is what makes a long answer unlinkable and pushes the model into dumping it inline or refusing.
- `https://paste.rs/<id>` serves the raw text; `https://paste.rs/<id>.md` serves the same content rendered as HTML for a human reader. Normalise the link in code — the model cites the bare URL even when told to append `.md`.

## ⚠️ Critical pitfall: plugin TOOLS list is the LLM-visibility layer

On the legacy Hermes-plugin bot, the backend can return `HTTP 200` and the DB flag can be set
while **the bot still reports "I don't have a vonix_paste tool"**, because the
`(name, desc, schema)` tuple is missing from the plugin's `TOOLS = [...]` list.

On the standalone Python Nyx (`/opt/nyx`) the same class of gap has **two** model-side
gates, plus two backend ones — a new tool must be added to all of them, and each missing gate
has a different symptom (see `nyx-management` → "a corpus with no tool is unreachable"):
`tools/index.js` REGISTRY → `trust_gate.py` allowlist → `mcp.py` TOOLS tuple →
`nyx.yaml` tool list. Trust the MCP audit over the bot's prose: if the audit shows no call at
all, the model never had the tool, no matter what it says about permissions.

```
/opt/veltsupport/hermes_home/plugins/vonix-minecraft/__init__.py
```

This is what happened on first deploy of vonix_paste. The backend worked; the plugin didn't declare it to the LLM. Verify after adding any tool:

```bash
grep -c 'vonix_paste' /opt/veltsupport/hermes_home/plugins/vonix-minecraft/__init__.py
# Should be >= 2 (tuple name entry + description mention)
```

Then `chown veltsupport:veltsupport` the file and restart `veltsupport.service`.

## File: `/var/www/VenaryService/server/modules/velt-mcp/tools/paste.js`

```js
'use strict';
const https = require('https');
const { ok, fail } = require('../_lib');
// Measured: paste.rs completes 300 KB (201) and fails at 512 KB (503). 250 KB is the practical
// cap; a 10 KB cap makes long answers unlinkable and pushes the model into dumping inline.
const MAX_BYTES = 250 * 1024;

function uploadToPasteRs(text) {
    return new Promise((resolve, reject) => {
        const body = Buffer.from(text, 'utf8');
        const options = {
            hostname: 'paste.rs', port: 443, path: '/', method: 'POST',
            headers: { 'Content-Type': 'text/plain; charset=utf-8', 'Content-Length': body.length },
        };
        const req = https.request(options, (res) => {
            let data = '';
            res.on('data', (chunk) => { data += chunk; });
            res.on('end', () => {
                const url = data.trim();
                if (res.statusCode >= 200 && res.statusCode < 300 && url.startsWith('https://')) {
                    resolve(url);
                } else {
                    reject(new Error(`paste.rs ${res.statusCode}: ${url.slice(0, 200)}`));
                }
            });
        });
        req.on('error', reject);
        req.setTimeout(8000, () => { req.destroy(new Error('paste.rs timeout')); });
        req.write(body);
        req.end();
    });
}

async function vonix_paste(args) {
    const content = String(args?.content || '').trimEnd();
    if (!content) return fail('bad_request', 'content is required');
    const byteLen = Buffer.byteLength(content, 'utf8');
    if (byteLen > MAX_BYTES) return fail('bad_request', `content too large (${byteLen} bytes > ${MAX_BYTES} max)`);
    let url;
    try { url = await uploadToPasteRs(content); }
    catch (err) { return fail('upstream_error', `Failed to create paste: ${err.message}`); }
    return ok({ url, bytes: byteLen });
}

module.exports = { vonix_paste };
```

## REGISTRY entry (tools/index.js)

```js
const paste = require('./paste');
// ... in REGISTRY:
vonix_paste: { handler: paste.vonix_paste, requires_flag: 'vonix_paste', schema_version: 1, rate_class: 'standard' },
```

## Plugin TOOLS tuple (__init__.py) — DO NOT SKIP

```python
(
    "vonix_paste",
    (
        "Upload text to a public paste site and return a shareable URL. "
        "Use whenever: (a) the user explicitly asks for a paste or link, "
        "(b) your answer would be a wall of text (mod list, guide, "
        "step-by-step, crash log analysis, full changelog, story). Write the "
        "ENTIRE content, then reply with a summary plus the link. 250 KB limit."
    ),
    {
        "type": "object",
        "properties": {
            "content": {
                "type": "string",
                "description": "The full text to paste. Max 250 KB.",
            },
        },
        "required": ["content"],
    },
),
```

Add this tuple to `TOOLS = [...]` in `__init__.py` before the closing `]`, then `chown veltsupport:veltsupport` and restart `veltsupport.service`.

## DB flag

```sql
UPDATE velt_mcp_config
SET tool_flags = tool_flags || '{"vonix_paste": true}'::jsonb,
    updated_at = now(), updated_by = 'hermes-ops'
WHERE tenant_id = '00000000-0000-0000-0000-000000000001';
-- NOTE: tenant_id is the UUID, NOT the string 'vonix' — UPDATE 0 if wrong
```

## config.yaml (Nyx allowed_tools)

Add `- vonix_paste` to `trust_gate_public.allowed_tools` list.

## Handing over a STORED page: `vonix_paste_article`

`vonix_paste` takes text the MODEL wrote. That is the wrong shape for an exhaustive reference
that already exists in the knowledge base — the model cannot regenerate tens of kilobytes in
one completion, so it summarises and tells the player the rest is "too big to paste".

Add a sibling that reads the stored body and uploads it verbatim:

```js
async function vonix_paste_article(args) {
    const many = Array.isArray(args?.slugs) ? args.slugs : [];
    const single = String(args?.slug || args?.article || '').trim();
    const wanted = (many.length ? many : [single]).map(x => String(x).trim()).filter(Boolean);
    if (!wanted.length) return fail('bad_request', 'slug or slugs is required');
    if (wanted.length > 5) return fail('bad_request', 'at most 5 slugs per call');
    // per slug: SELECT slug, title, body_markdown FROM velt_wiki_articles WHERE slug = ?
    //           uploadToPasteRs(body) -> push {slug, ok, url|error}
    // return ok({ articles: pasted, count: pasted.filter(p => p.ok).length });
}
```

Rules that make it actually get used:

- **Several slugs per call (cap ~5).** One page per call makes "read them all with wiki_get"
the model's natural plan; it then exhausts the per-turn call cap and answers with an apology.
- **Persona states the order**: one `vonix_wiki_search`, then paste FIRST. Never read pages
before pasting.
- **Per-item results** (`{slug, ok, url|error}`) so one upstream 503 does not lose the other
pages; retry only the failed slug.
- **Ban the excuse in prose**: never "too big to paste", "too long for Discord", "can't fit".
The real negative is different and must be worded as such — "the pack data doesn't record this".
- Verify by fetching each URL and comparing byte length to the stored `body_markdown`.

## SOUL.md guidance block

```
**Long content / paste:** When your answer is long (mod lists, guides, crash logs, stories) and
would exceed a readable Discord message, call `vonix_paste` with the ENTIRE text as `content`,
then reply with a short summary plus the link. Use `vonix_paste_article` when the reference
already exists in the wiki — paste the stored page instead of rewriting it.

Never claim content is too big to paste: the cap is 250 KB, which no support answer reaches.
Summarising a stored page is a defect, not a kindness.
```

## Post-deploy steps (complete sequence)

1. Add `paste.js` handler to `velt-mcp/tools/`
2. Add REGISTRY entry to `tools/index.js`
3. Add plugin TOOLS tuple to `__init__.py` ← **most commonly missed**
4. Add DB flag via SQL above
5. Add to `config.yaml` allowed_tools
6. Add SOUL.md guidance block
7. `chown veltsupport:veltsupport` all touched files
8. `systemctl restart venary` (picks up new JS tool)
9. `systemctl restart veltsupport` (picks up config + plugin changes)
10. Run smoke test below

## Smoke test

```bash
VELT_HMAC_KEY=$(sudo -u postgres psql -d venary_beta -tAc \
  "SELECT hmac_key_current FROM velt_mcp_config WHERE tenant_id='00000000-0000-0000-0000-000000000001'" \
  | tr -d '[:space:]')   # <-- tr required; psql adds trailing newline that breaks createHmac

node -e "
const crypto = require('crypto');
const KEY = process.env.VELT_HMAC_KEY;
const BASE = 'http://127.0.0.1:3199/mcp/velt';
function sha256Hex(b){ return crypto.createHash('sha256').update(b).digest('hex'); }
function hmacHex(k,m){ return crypto.createHmac('sha256',k).update(m).digest('hex'); }
(async()=>{
  const tool = 'vonix_paste';
  const args = { content: 'Nyx paste tool smoke test' };
  const ts = Date.now().toString();
  const body = Buffer.from(JSON.stringify(args));
  const fullPath = '/mcp/velt/tool/' + tool;
  const canonical = 'POST\n' + fullPath + '\n' + sha256Hex(body) + '\n' + ts;
  const sig = hmacHex(KEY, canonical);
  const headers = {'Content-Type':'application/json','x-velt-signature':sig,'x-velt-timestamp':ts};
  const r = await fetch(BASE + '/tool/' + tool, {method:'POST',headers,body});
  console.log('HTTP', r.status, await r.text());
})().catch(e=>{ console.error(e.message); process.exit(1); });
"
```

Expected: `HTTP 200 {"ok":true,"_schema_version":1,"data":{"url":"https://paste.rs/...","bytes":N}}`
Verify URL is live: `curl -s https://paste.rs/<id>`
