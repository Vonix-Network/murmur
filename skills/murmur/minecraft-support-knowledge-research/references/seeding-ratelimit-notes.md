# Seeding gotchas, rate-limit testing, and the embeddings myth

## 1) Seeding: use parameterized Node, NOT hand-escaped SQL
Wiki/FAQ bodies contain lots of apostrophes (`'` in "Night Fury's", "Bewilderbeast's").
Hand-built `INSERT ... VALUES ('...')` SQL breaks the instant a body apostrophe isn't
doubled — and `ON CONFLICT (question)` fails because there's no unique constraint on
`question` (see main SKILL.md). Two reliable patterns:

**Pattern A — Node + `pg`, run as the `postgres` OS user (peer auth, no password):**
```js
// place in /var/www/VenaryService/server so require('pg') resolves
const { Pool } = require('pg');
const pool = new Pool({ user:'postgres', host:'/var/run/postgresql', database:'venary_beta' });
// INSERT ... ON CONFLICT DO NOTHING with $1..$N placeholders
await pool.query(
  `INSERT INTO velt_wiki_articles (slug,title,body_markdown,status,is_public,tenant_id,related_mc_server_id,updated_by)
   VALUES ($1,$2,$3,'approved',true,$4,$5,'kb-addons-2026-07-09')
   ON CONFLICT (slug) DO UPDATE SET body_markdown=EXCLUDED.body_markdown, updated_by=EXCLUDED.updated_by`,
  [slug,title,body,tenant,serverId]);
```
Run: `sudo -u postgres node seed_script.js`. This reuses the exact same peer auth the
live `venary` service uses — no secret file reading required.

**Pattern B — generate SQL with Python (`psycopg2` not installed; use the `execute()`
param style) or write the .sql and apply via `sudo -u postgres psql -f`.** If you must
emit literal SQL, build it in Python with `psycopg2.sql`/`mogrify` so quoting is correct
— never string-concatenate apostrophe-laden markdown by hand.

**Idempotency:** `ON CONFLICT (slug) DO UPDATE ...` for wiki (slug is the natural key).
For FAQ, there's no unique key, so guard with `WHERE NOT EXISTS (SELECT 1 FROM
velt_faq_entries WHERE tenant_id=$1 AND question=$2)` in the query, or upsert on a
dedicated `updated_by`/`source_ref` tag you control.

**Ownership:** after writing generated `.sql` files, `chmod 0644` and
`chown veltsupport:veltsupport` so the service user can read/re-run them.

**Column-type gotchas (verified 2026-07-10):**
- `velt_faq_entries.tags` is **`text[]`** (array), NOT text. Insert with
  `ARRAY['a','b','c']`, never a comma string — a bare string throws
  `malformed array literal`. `search_keywords` IS plain text.
- `velt_wiki_articles` unique key is **`(tenant_id, slug)`** — use
  `ON CONFLICT (tenant_id, slug)`, not `ON CONFLICT (slug)`.

**Pattern A can fail with `SASL: client password must be a string`.** When the
`pg` client resolves to a TCP connection (e.g. running from the velt-mcp module
dir where it expects DB creds via env) instead of the peer socket, it demands a
password. Do NOT go reading the module's secret env to get one. Fall back to
**Pattern B with PostgreSQL dollar-quoting** — generate the `.sql` in Python
using `$tag$...$tag$` around each apostrophe-laden body (assert the tag isn't in
the content), then apply via `sudo -u postgres psql -v ON_ERROR_STOP=1 -f`. Peer
auth needs no password and dollar-quoting sidesteps all apostrophe escaping.

## 2) REINDEX IS OPTIONAL FOR RETRIEVAL — correction to old guidance
The main SKILL.md "Pipeline overview" and "Reindex embeddings" sections imply content
isn't live until reindexed. **That was wrong for the public search path.** The public
`vonix_*` tools use Postgres full-text search (`to_tsvector @@ plainto_tsquery`), so:
- Approved wiki / public FAQ rows are findable **the instant they're inserted** — no
  embedding rebuild required.
- `velt_bot_kb_embeddings` (pgvector) is only a secondary rerank layer; absence of
  embeddings does NOT block retrieval.
- Reindex remains useful for the dense/rerank path and for `mc_servers` changes, but
  never block a "is the content live?" verification on it. Verify via the MCP battery
  (scripts/mcp_verify.js) or direct psql FTS instead.

## 3) Rate-limit testing pitfall (the classic trap)
`vonix_*` tools are rate-limited at **30 requests/hour per `discord_user_id`** (config
`rate_limit_per_user_per_hour` in `velt_mcp_config`). The `hermes chat -Q` smoke-test
harness sends a FIXED default user id, so **every test call you make this session shares
one bucket**. Hammering ~12 queries exhausts it, and then ALL subsequent live smoke
tests return "rate-limited" — even a single fresh call. This looks like a knowledge gap
but is purely a test artifact; real Discord users each get their own bucket.

**Symptoms it's the limiter, not the data:** bot says "tools are rate-limited /
temporarily throttled" or "all my lookup tools are rate-limited", or the MCP battery
suddenly returns all `(none)` after having returned correct hits earlier in the session.

**What to do:**
- Verify data presence via **direct psql FTS** (bypasses the limiter entirely) — that's
  the authoritative proof the row exists and matches.
- Or use the signed MCP battery **once, early**, before you exhaust the bucket; capture
  its output as the retrieval proof.
- Do NOT conclude "content isn't indexed" from a throttled response.
- If you must live-test the bot repeatedly, space calls out (the window is hourly) and
  prefer the MCP battery over `hermes chat` for volume testing.

## 4) Bot fallback hardening when vonix_* is throttled
If the bot falls back to inventing franchise/movie lore (e.g. HTTYD "Red Death",
movie-canon spawns) when its tools are briefly unavailable, that's a SOUL.md bug.
Patch `SOUL.md` `<tool_grounding>` with a rule: when a vonix tool returns rate-limit /
"try again later", do NOT fall back to generic franchise lore or invent pack specifics;
say the lookup is temporarily busy and point to the ticket channel. See the live patch
in `/opt/veltsupport/hermes_home/SOUL.md` rule 6.
