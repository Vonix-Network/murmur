---
name: shopify-storefront-stock
description: Check product availability and stock on a Shopify store through its public Storefront GraphQL API when normal site pages are blocked or JS-rendered. One bundled script does token discovery, pagination, retries and the in-stock/sold-out report in a single tool call.
category: skills
---

<!-- provenance: hermes-default:skills/shopify-storefront-stock sha256:189421a0d5acff41; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Shopify Storefront stock checks

Use when you need to know what is in stock on a Shopify store: a collection's
availability, the whole catalog, or a single brand. Also use when the store's HTML
pages are blocked, throttled, or serve JS shells.

## Fast path (preferred)

`scripts/shopstock.py` in this skill directory does the entire job. One command:

```bash
S=<skill_dir>/scripts/shopstock.py
python3 $S --store aceultra.club --collection disposable          # report + prices
python3 $S --store aceultra.club --collection disposable --out /tmp/disp.json
python3 $S --store aceultra.club --list-collections               # find handles
python3 $S --store aceultra.club --all --json                     # whole catalog, JSON
```

Resolve `<skill_dir>` with `dirname` of this SKILL.md, e.g.
`/home/vibegonex/.hermes/skills/skills/shopify-storefront-stock/scripts/shopstock.py`.

Output: `"<store> / <scope>: N in stock of M total"`, then `IN STOCK` and `SOLD OUT`
sections as `- Title | handle | price`. `--out` writes the full product JSON so later
questions (per-brand counts, prices, handles for links) are answered by reading a file,
not re-crawling. Run it as a background job when the scope is large; 274 products takes
~20 s, which fits a normal call.

Token caching: the script stores the discovered token in
`$TMPDIR/shopstock_token_cache.json` (0600), so repeat runs skip the HTML fetch. Pass
`--no-cache` if the token goes stale (store re-themes, 401-ish errors).

The token is a public client-side theme token, not a secret. Never echo its value;
refer to it as "the storefront token".

## What the script already handles

- Token discovery from store HTML, including a browser-UA second fetch.
- API version fallback `2025-07 → 2025-04 → 2024-10 → 2024-07`.
- Cursor pagination, 100 per page, 1.5 s between pages.
- Retry with backoff on throttling, empty bodies and non-JSON output.
- Immediate failure (no retry) on GraphQL schema errors, so a bad query does not burn 8 attempts.

## Manual fallback

Only when the script is unavailable. Two things that cost time if rediscovered:

1. Token: `curl -s https://<store>/ | grep -o 'storefront_access_token":"[0-9a-f]*'`,
   also check `<script id="shopify-features">{"accessToken": ...}`.
2. Call `POST https://<store>/api/2024-07/graphql.json` with
   `X-Shopify-Storefront-Access-Token` and `Content-Type: application/json`.

## Pitfalls

- `collectionByHandle` takes a **literal handle**, not a variable. Passing
  `handle:$h` fails. Build the query with the handle JSON-encoded into the string.
- `(after: "")` returns an empty/erroneous page. Omit `$a` entirely for the first page,
  or pass an explicit cursor only when you have one.
- `productsCount` does not exist on `Collection` in modern Storefront API. Do not ask for it.
- Brace-balance is where ad-hoc queries silently break: `collectionByHandle{products{pageInfo, edges{node{...}}}}`
  closes with exactly 5 braces, not 6. A query with one extra `}` returns UNSUPPORTED_MEDIA_TYPE.
- `availableForSale` is per product, aggregated across variants: a product shows in stock
  if any variant is purchasable. `quantityAvailable` is usually `null`; never rely on it.
- Price lives at `priceRange.minVariantPrice` (amount is a string like `"30.0"`).
- `UNSUPPORTED_MEDIA_TYPE` as an error code means a malformed request (bad braces, wrong
  content type, wrong API version), not a bad token.
- A collection is not the whole catalog: items can be filed under several collections, so
  "not in Disposable" does not mean the store lacks it. Use `--all` when coverage matters.
- Single-tool-call shell calls have a ~30 s budget. Use `background=true` for full-catalog crawls.

## Reference data (aceultra.club)

Store run by Ace Ultra (`byelctrfy.myshopify.com`). Collection handles: `premium-flower`,
`gang-special`, `byob`, `lsd-dmt-shrooms`, `accessories`, `disposable`, `carts`, `edibles`,
`concentrates`, `flower-pre-packaged`, `pre-rolls`, `sale`. Disposable holds ~274 products,
edibles ~187.
