# Loopback MCP: signing scheme, key rotation, and verification

The public `vonix_*` tools are served by the **velt-mcp** Node module (live runtime:
`venary.service`, code under `/var/www/VenaryService/server/modules/velt-mcp/`). It
listens on loopback `http://127.0.0.1:3199/mcp/velt`. Off-box callers get a flat 404.

## Routes
- `GET  /mcp/velt/health` — auth-free, kill-switch-free (used for liveness).
- `POST /mcp/velt/tool/:name` — tool call. HMAC-gated.
- `GET  /mcp/velt/tools` — list tool names (HMAC-gated).

Tools you'll use: `vonix_wiki_search`, `vonix_faq_search`, `vonix_wiki_get`,
`vonix_mc_server`, `vonix_mc_servers`, `vonix_mc_status`, `vonix_mod_search`,
`vonix_mod_info`, `vonix_modpack_mods`, `vonix_faq_by_category`, `vonix_faq_categories`.

## Response shape (v2)
```
{ ok:true, _schema_version:1, data:{ query, results:[ {slug,title,summary,public_url,updated_at}, ... ] } }
```
Note: results are under `data.results`, NOT a top-level `results` key.

## HMAC signing (the part that bites everyone)
Headers: `X-Velt-Signature` and `X-Velt-Timestamp` (Unix ms).

```
canonical = `${METHOD}\n${fullPath}\n${sha256Hex(rawBody)}\n${timestamp}`
signature = HMAC-SHA256(key, canonical)   // hex
```
- `METHOD` is uppercase (`POST`).
- `fullPath` is the **full** URL path, e.g. `/mcp/velt/tool/vonix_wiki_search`
  (NOT just `/tool/...`). Signing with the short path → 401 invalid_signature.
- `rawBody` is the exact request bytes (`Buffer.from(JSON.stringify(args))`).
- Replay window: 60s. Timestamp must be within ±60s of server time.
- Key: `hmac_key_current` from `velt_mcp_config` for tenant
  `00000000-0000-0000-0000-000000000001`.
  **The live database is `venary_prod`.** Historic scripts and loaders in this tree
  hardcode `venary_beta`, which does not exist on the current host — a name that
  looks canonical and fails only at run time. Read the live DB name before writing
  any psql command:
  ```bash
  sudo -u postgres psql -d venary_prod -tAc \
    "SELECT length(hmac_key_current) FROM velt_mcp_config WHERE tenant_id='00000000-0000-0000-0000-000000000001'"
  ```
  (The schema has only `hmac_key_current` / `hmac_key_previous` — no read-only split
  in this deployment. The full key authorizes read-only tools fine.)

## Key rotation (current + previous)

The verifier accepts `hmac_key_previous` inside a grace window, so rotation is a
DB-plus-env operation, not a downtime event:

1. Read the current key from `/etc/nyx.env` (never print it) and generate a new
   32-byte hex key in the same process.
2. `UPDATE velt_mcp_config SET hmac_key_previous = hmac_key_current,
   hmac_key_current = '<new>', updated_at = now() WHERE tenant_id = '...'` — pass the
   SQL on **stdin**, not argv, so the key cannot reach `ps` or shell history.
3. Rewrite `/etc/nyx.env` atomically (temp file + `os.replace`, preserving mode 600
   and `root:root`), then restart the consumer (`nyx.service`).
4. Verify the new key signs: a real tool call returns `ok`.
5. `UPDATE ... SET hmac_key_previous = NULL` to revoke the old key.
6. Verify revocation with a **random wrong key → 401**, not with the old value: any
   command that carries the old key re-exposes the secret you are rotating away
   from.

Pitfalls that cost a cycle each:
- **`_lib.js` caches `velt_mcp_config` for 5 seconds** and the HMAC middleware reads
  it per request, so a revocation check run immediately after the UPDATE can still
  see `hmac_key_previous`. Wait out the window before concluding the old key is
  live, or you will report a failed rotation that actually succeeded.
- Confirm the key is used by **one** service before rotating. Grep the host for the
  variable name: a second consumer means a coordinated rotation, and a missed one
  turns into a 401 outage.
- **Run the whole rotation in-process** (read → generate → UPDATE → write → restart →
  probe). A `sudo -u <svc> env KEY=value python3 ...` invocation prints the value in
  `ps`, which is how these keys end up in transcripts.
- The DB read-back and the HTTP probe need different identities: the service user
  usually cannot `sudo -u postgres psql`, so the SQL half must run as root while the
  probe runs as the service user.

### Not every provider key can be rotated by API

Check before promising a rotation:
- **G0I** exposes no key-management endpoint — `GET/POST /v1/api_keys` and `/v1/keys`
  are 404; the key can only be regenerated in the provider dashboard.
- **Tavily** has no rotation API either, and `GET /usage` returns plan and counters
  (`key`/`account` blocks: plan name, credit limit, usage) but **no account
  identity** — so a key inherited from an older deployment may be impossible to
  attribute to an account at all. When that happens, the honest options are: keep
  the working key (state the exposure plainly), or replace the provider with one the
  owner controls.
- Legacy credentials migrated between hosts are common here. Before telling an owner
  to rotate, establish provenance (which host, which file, which service) and whether
  an account is even identifiable.

## Working verifier
See `scripts/mcp_verify.js` — set `VELT_HMAC_KEY` to the key above, run
`node scripts/mcp_verify.js` (place it in `/var/www/VenaryService/server` so
`require('pg')` resolves if you extend it). It signs correctly and prints which
wiki slug + FAQ ids each test query resolves to.

## Retrieval is FULL-TEXT, not embeddings
`vonix_wiki_search` / `vonix_faq_search` run Postgres `to_tsvector('english', ...)`
full-text matching. This is **sparse/BM25-style**, NOT a vector/embedding lookup.
Consequences:
- New `velt_wiki_articles` (status='approved') / `velt_faq_entries` (is_public) rows are
  searchable **immediately** after INSERT — no reindex needed for them to appear.
- **`plainto_tsquery` ANDs every term and is the classic zero-result bug.** The
  shipped handler builds an explicit OR query instead —
  `to_tsquery('english', 'a | b | c')` with `ts_rank`, plus a `LIKE` substring
  fallback for multi-word nicknames FTS cannot stem. If a search returns zero rows on
  a natural question, verify which form the live handler uses before blaming the
  corpus: run both variants in psql side by side and compare counts.
- The `velt_bot_kb_embeddings` (pgvector) table is a SEPARATE optional rerank layer;
  it is NOT what the public search tools read. Don't treat "embeddings not rebuilt" as
  "content won't be found" — it will be found via FTS.
- To prove a row is retrievable at the SQL level (bypassing the MCP rate limiter),
  run the same `to_tsvector @@ to_tsquery` query directly in psql.
