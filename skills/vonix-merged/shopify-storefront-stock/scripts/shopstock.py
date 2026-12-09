#!/usr/bin/env python3
"""Stock checker for Shopify stores via the public Storefront GraphQL API.

One command: discovers the storefront token, crawls a collection (or the whole
catalog), and prints in-stock / sold-out products. Everything is retried,
paginated and cached, so a full run is one tool call.

Usage:
  shopstock.py --store aceultra.club --collection disposable
  shopstock.py --store aceultra.club --collection disposable --out /tmp/disp.json
  shopstock.py --store aceultra.club --all --min 5      # whole catalog
  shopstock.py --store aceultra.club --collection carts --json

Exit codes: 0 ok, 2 could not discover token, 3 API/pagination failed.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

API_VERSIONS = ["2025-07", "2025-04", "2024-10", "2024-07"]
CACHE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "shopstock_token_cache.json")


# ---------------------------------------------------------------- transport
def http(url, headers=None, data=None, timeout=60):
    cmd = ["curl", "-s", "-m", str(timeout), "-w", "\n%{http_code}", url]
    for k, v in (headers or {}).items():
        cmd += ["-H", f"{k}: {v}"]
    if data is not None:
        cmd += ["-X", "POST", "--data-binary", "@-"]
    p = subprocess.run(cmd, input=(data or ""), capture_output=True, text=True)
    body, _, code = p.stdout.rpartition("\n")
    try:
        code = int(code)
    except ValueError:
        code = 0
    return code, body


def gql(store, token, query, variables=None, version=None, tries=8):
    """POST a GraphQL query, retrying on throttle / bad JSON / HTTP errors.

    Returns the `data` object. Raises RuntimeError after exhausting retries.
    """
    versions = [version] if version else API_VERSIONS
    last = ""
    for attempt in range(tries):
        v = versions[min(attempt, len(versions) - 1)]
        url = f"https://{store}/api/{v}/graphql.json"
        body = json.dumps({"query": query, "variables": variables or {}})
        code, raw = http(
            url,
            {"X-Shopify-Storefront-Access-Token": token, "Content-Type": "application/json"},
            body,
        )
        try:
            doc = json.loads(raw)
        except Exception:
            doc = None
        # a schema/field error will never be fixed by retrying
        if isinstance(doc, dict) and doc.get("errors"):
            codes = {e.get("extensions", {}).get("code") for e in doc["errors"]}
            if codes & {"undefinedField", "syntax", "invalid", "BAD_REQUEST"}:
                raise RuntimeError(f"GraphQL schema error: {json.dumps(doc['errors'])[:300]}")
        if isinstance(doc, dict) and doc.get("data"):
            return doc["data"]
        last = raw[:300] if doc is None else json.dumps(doc)[:300]
        # UNSUPPORTED_MEDIA_TYPE on a bad token/version combo: stop early next loop
        time.sleep(min(2 + attempt * 2, 15))
    raise RuntimeError(f"GraphQL failed after {tries} tries: {last}")


# ---------------------------------------------------------------- token discovery
TOKEN_PATTERNS = [
    r'storefront_access_token"\s*:\s*"([0-9a-f]{32})',
    r'"storefront_access_token":"([0-9a-f]{32})"',
    r'X-Shopify-Storefront-Access-Token"\s*:\s*"([^"]+)"',
    r'storefrontAccessToken["\']?\s*[:=]\s*["\']([0-9a-f]{32})',
    r'"publicStorefrontToken"\s*:\s*"([^"]+)"',
    r'"accessToken":"([0-9a-f]{32})"',
]


def cached_token(store):
    try:
        with open(CACHE) as f:
            return json.load(f).get(store)
    except Exception:
        return None


def save_token(store, token):
    try:
        with open(CACHE) as f:
            d = json.load(f)
    except Exception:
        d = {}
    d[store] = token
    try:
        with open(CACHE, "w") as f:
            json.dump(d, f)
        os.chmod(CACHE, 0o600)
    except Exception:
        pass


def discover_token(store, force=False):
    if not force:
        t = cached_token(store)
        if t:
            return t
    code, html = http(f"https://{store}/", timeout=45)
    if code != 200 and not html:
        raise RuntimeError(f"could not fetch https://{store}/ (HTTP {code})")
    for pat in TOKEN_PATTERNS:
        m = re.search(pat, html)
        if m:
            tok = m.group(1)
            save_token(store, tok)
            return tok
    # last resort: re-fetch with a browser-ish UA (some themes inject script later)
    code, html = http(
        f"https://{store}/",
        {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"},
        timeout=45,
    )
    for pat in TOKEN_PATTERNS:
        m = re.search(pat, html)
        if m:
            save_token(store, m.group(1))
            return m.group(1)
    raise RuntimeError("no storefront access token found in store HTML")


# ---------------------------------------------------------------- crawl
def crawl(store, token, scope, page_size, sleep, verbose):
    """scope = ('collection', handle) or ('all', None). Returns list of products."""
    out, after, page = [], None, 0
    while True:
        if scope[0] == "collection":
            # collectionByHandle takes a literal handle in the Storefront API
            q = """query($n:Int,$a:String){
              collectionByHandle(handle:%s){ products(first:$n,after:$a){
                pageInfo{hasNextPage endCursor}
                edges{ node{ id title handle availableForSale vendor
                  priceRange{minVariantPrice{amount currencyCode}} } } } } }""" % json.dumps(scope[1])
            data = gql(store, token, q, {"n": page_size, "a": after})
            col = data.get("collectionByHandle")
            if not col:
                raise RuntimeError(
                    f"collection {scope[1]!r} not found — run with --list-collections to see handles"
                )
            conn = col["products"]
        else:
            q = """query($n:Int,$a:String){ products(first:$n,after:$a){
                pageInfo{hasNextPage endCursor}
                edges{ node{ id title handle availableForSale vendor
                  priceRange{minVariantPrice{amount currencyCode}} } } } }"""
            data = gql(store, token, q, {"n": page_size, "a": after})
            conn = data["products"]
        out += [e["node"] for e in conn["edges"]]
        page += 1
        if verbose:
            sys.stderr.write(f"  page {page}: {len(out)} products\n")
        if not conn["pageInfo"]["hasNextPage"]:
            break
        after = conn["pageInfo"]["endCursor"]
        time.sleep(sleep)
    return out


def list_collections(store, token):
    q = """query{ collections(first:100){ edges{ node{ title handle } } } }"""
    data = gql(store, token, q)
    return [e["node"] for e in data["collections"]["edges"]]


def main():
    ap = argparse.ArgumentParser(description="Shopify storefront stock checker")
    ap.add_argument("--store", required=True, help="e.g. aceultra.club")
    ap.add_argument("--collection", help="collection handle, e.g. disposable")
    ap.add_argument("--all", action="store_true", help="crawl full catalog instead of a collection")
    ap.add_argument("--list-collections", action="store_true")
    ap.add_argument("--page-size", type=int, default=100)
    ap.add_argument("--sleep", type=float, default=1.5, help="seconds between pages")
    ap.add_argument("--out", help="write full product list JSON here")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    ap.add_argument("--no-cache", action="store_true", help="ignore cached token")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    verbose = not a.quiet

    store = re.sub(r"^https?://", "", a.store).strip("/")
    token = discover_token(store, force=a.no_cache)
    if verbose:
        sys.stderr.write(f"token discovered for {store}\n")

    if a.list_collections:
        for c in list_collections(store, token):
            print(f"{c['handle']:<28} {c['title']}")
        return 0

    if not a.collection and not a.all:
        ap.error("pass --collection <handle> or --all")

    scope = ("collection", a.collection) if a.collection else ("all", None)
    products = crawl(store, token, scope, a.page_size, a.sleep, verbose)

    instock = [p for p in products if p.get("availableForSale")]
    oos = [p for p in products if not p.get("availableForSale")]
    label = a.collection or "full catalog"

    if a.out:
        with open(a.out, "w") as f:
            json.dump(products, f, indent=1)
        if verbose:
            sys.stderr.write(f"wrote {len(products)} products to {a.out}\n")

    if a.json:
        print(json.dumps(
            {"store": store, "scope": label, "total": len(products),
             "in_stock": instock, "sold_out": oos}, indent=1))
        return 0

    print(f"{store} / {label}: {len(instock)} in stock of {len(products)} total "
          f"({len(oos)} sold out)\n")
    print("IN STOCK")
    for p in instock:
        price = p.get("priceRange", {}).get("minVariantPrice", {})
        amt = f"{float(price['amount']):.2f} {price.get('currencyCode','')}".strip() if price else ""
        print(f"- {p['title']} | {p['handle']} | {amt}")
    if oos:
        print("\nSOLD OUT")
        for p in oos:
            print(f"- {p['title']} | {p['handle']}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as e:
        sys.stderr.write(f"ERROR: {e}\n")
        sys.exit(3)
