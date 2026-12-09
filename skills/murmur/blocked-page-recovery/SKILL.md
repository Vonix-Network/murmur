---
name: blocked-page-recovery
description: Use when a fetch fails or a bulk page sweep is throttled.
license: MIT
author: Hermes Agent
version: 1.1.0
category: web
---

<!-- provenance: hermes-oro:web/blocked-page-recovery sha256:4b015e21d49e1c31; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Blocked-Page Recovery

When a page won't fetch — 403/429, Cloudflare "Just a moment...", a paywall,
or a bot-detection interstitial — don't give up and don't loop on the same
URL. Third-party services often hold a **copy** of the page. Work down this
ladder, cheapest first.

## The ladder

```
1. Wayback Machine  — archive.org "available" API  (snapshot + timestamp)
2. archive.today    — domain rotation: archive.ph → .md → .li → .is
3. Jina Reader      — jina_extract tool (keyless), then direct curl if key set
4. API-first pivot  — /api/, /v1/, .json, RSS, sitemap; then OCR image-only pages
5. Real browser     — browser tool as the last, most expensive resort
6. Sequential retry — throttled hosts: fetch serially with backoff, validate by content
```

Run it in one shot with the bundled script:

```bash
python3 scripts/recover_page.py "https://example.com/blocked-article" --json
```

The script tries each route in order, validates every body (see "Fake
successes" below), and prints the first genuine hit with its provenance.

## Provenance discipline (non-negotiable)

Every recovered copy carries a provenance you MUST preserve when citing:

| Route | Provenance | How to cite |
|-------|-----------|-------------|
| Wayback / archive.today | `snapshot` | Cite WITH the snapshot date: "as archived 2026-08-06". Never present a snapshot as the live page — it may be stale. |
| Jina Reader | `live` | Server-side re-render of the live page; cite normally. |
| Live fetch / browser | `live` | Cite normally. |

If the user needs *current* data (prices, availability, breaking news), a
snapshot is context, not an answer — say so explicitly and note its age.

## Manual routes

### 1. Wayback Machine (best provenance, try first)

```bash
# Discovery: returns closest snapshot URL + timestamp as JSON
curl -sL "https://archive.org/wayback/available?url={URL}"
# Then fetch archived_snapshots.closest.url
```

For enumerating many snapshots (or recovering deleted pages), the CDX index:

```bash
curl -sL "https://web.archive.org/cdx/search/cdx?url={URL}&output=json&limit=10"
```

CDX intermittently returns 503 under load — if it does, fall back to the
`available` API; don't retry-hammer it.

Works for: any publicly crawled URL. Fails for: robots-blocked sites,
never-crawled URLs, JS-only SPAs (snapshots don't render).

### 2. archive.today (paywalls, deleted content)

User-submitted archives — often has paywalled news articles Wayback lacks.
Rate-limits aggressively (429) and rotates domains, so iterate:

```bash
for d in archive.ph archive.md archive.li archive.is; do
  curl -sL --max-time 20 "https://$d/newest/{URL}" -o ~/.hermes/cache/scratch/page.html \
    -w "%{http_code}" && break
done
```

**Validate the body, not the status code** — a 429 still ships several KB of
rate-limit HTML that looks like a success to a size check alone.

### 3. Jina Reader (live server-side render)

`r.jina.ai` re-renders the live page in a real browser server-side and
returns markdown. Two routes in:

- **The `jina_extract` tool** — preferred. It handles the reader hop for you and
  needs no key from the agent. Use it for JS-rendered pricing/config pages that
  `web_extract` returns empty for.
- **Direct curl**, which does need a key:

```bash
curl -s -H "Authorization: Bearer $JINA_API_KEY" "https://r.jina.ai/{URL}"
```

Handles JS SPAs that archives can't. If the tool route returns content, use it —
do not assume the route is unavailable just because no key is configured. The
result header reports which upstream actually served it
(`default_backend_unchanged=...`), so check that before citing it as a live render.

### 4. API-first pivot

WAFs protect the HTML surface far more aggressively than the data endpoints
behind it. After 2-3 blocked attempts on a site, stop fighting the HTML and
look for:

- `/api/...`, `/graphql`, or `.json` variants of the page URL
- An RSS/Atom feed (`/feed`, `/rss`, `<link rel="alternate">` in any copy
  you did recover)
- A sitemap (`/sitemap.xml`) revealing canonical URLs that may not be gated

**Vary the path prefix, not just the path.** A WAF frequently blocks `/api/*`
while leaving the API-versioned prefix wide open. On one host `/api/pricing`,
`/api/models` and `/models.json` all 403'd while `/v1/models` returned 200 with
full per-model pricing. Probe several prefixes (`/api/`, `/v1/`, `/v2/`,
bare root) for the same resource before concluding the API is gated.

**Next.js App Router** pages embed their data in the flight payload when the
JSON route is closed. Unescape and brace-match rather than regexing minified JS:

```python
s = html.replace('\\"', '"').replace('\\\\', '\\')
i = s.find('"models":[{"id"')
start = s.index('[', i - 1)   # walk forward counting [ ] to the match, then json.loads
```

**Image-only pages: OCR them.** Rate cards, config screenshots and pricing grids
posted as images still parse. Grab body images only — banners and signatures are
ads for other products and OCR into convincing nonsense. `--psm 4` suits
multi-column tables far better than the default:

```bash
tesseract card.png - --psm 4
```

## Fake successes — routes that LIE

These return HTTP 200 with a plausible body that is NOT the page. The script
rejects them automatically; reject them manually too:

- **Google Cache is dead** (since mid-2024). `webcache.googleusercontent.com`
  returns 200 + tens of KB, but it's a Google Search interstitial with a JS
  redirect, not a cache. Never use it.
- **AMP caches** (`*.cdn.ampproject.org`) mostly return a ~300-byte
  `<title>Redirecting</title>` meta-refresh stub pointing back at the
  original (blocked) URL. Treating that as success creates a fetch loop.
- **Rate-limit bodies**: archive.today 429 pages are multi-KB HTML. Check for
  the target's actual content (title words, expected strings), not just size.

Detection heuristics the script applies: body under a per-route byte floor;
meta-refresh/JS-redirect stubs whose target is the original host; interstitial
titles ("Just a moment", "Redirecting", "Google Search", "Attention Required").

## Bulk page sweeps on a throttled host

When the task is dozens or hundreds of listing pages rather than one URL, the
bottleneck is the host's rate limiter, not any single failure.

- **Do not parallelise.** `xargs -P 8` triggered nginx `429` within a dozen pages
  where the identical requests succeeded serially. Throttles are per-connection-rate,
  and concurrency is the thing they are built to catch.
- **A 429 body is a few hundred bytes of HTML**, so `$(wc -c)` and HTTP status are
  both useless as success signals. Validate by counting the element you actually
  need on the page — and set the floor low enough for real but sparse pages.
- **Retry with escalating sleep**, then a fixed gap between pages:

```bash
for n in $(seq 1 $LAST); do
  for try in 1 2 3 4; do
    curl -sSL --max-time 45 -A "$UA" -o pg$n.html "$BASE?page=$n"
    c=$(grep -c 'href="[^"]*Thread-' pg$n.html)
    [ "$c" -ge 10 ] && break || sleep $((try*5))
  done
  sleep 1.2
done
```

- **Dedupe before analysing.** Sticky/important threads repeat on every page, so raw
  link counts overstate the corpus by ~30%. Report unique counts, and cross-check the
  page total against the pagination links rather than trusting an early estimate.
- **Re-verify a background sweep before reporting.** If the sweep was promoted to a
  background process, confirm every page file is non-thin and the unique count matches
  before citing figures — an interrupted sweep silently yields a plausible subset.

## Proxy relays: don't

Generic "web proxy" relays are man-in-the-middle by construction. Never send
cookies or Authorization headers through one, and don't use them for anything
the user will rely on — provenance is unverifiable. Prefer archives, which at
least timestamp their copies.
