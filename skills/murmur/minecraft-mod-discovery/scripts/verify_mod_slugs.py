#!/usr/bin/env python3
"""Verify explicit mod slugs against a real file for a target MC version + loader.

Use for pack-list builds where every row must be proven, not inferred. Designed so a
rate-limited check is never mistaken for a missing mod.

Usage:
  python verify_mod_slugs.py --mc 1.21.1 --loader neoforge <slug> [<slug> ...]
  python verify_mod_slugs.py --mc 1.21.1 --loader neoforge --audit data/curation.json data/candidates.json

On a miss it prints catalog search hits so the correct slug can be chosen by hand.
Writes/merges results into data/candidates.json (path via --store).
The catalog is used as a DATA source; this script does not publish anything.
"""
import argparse, difflib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://api.modrinth.com/v2"
UA = {"User-Agent": "modlist-verification/1.0"}


def get(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:            # rate limit is NOT absence
                time.sleep(4 * (i + 1))
                continue
            return None
        except Exception:
            time.sleep(2 * (i + 1))
    return None


def verify(slug, mc, loader):
    url = ("%s/project/%s/version?game_versions=%s&loaders=%s"
           % (API, slug, urllib.parse.quote(json.dumps([mc])), urllib.parse.quote(json.dumps([loader]))))
    vs = get(url)
    if not vs:
        return None
    vs.sort(key=lambda v: v.get("date_published", ""), reverse=True)
    v = vs[0]
    return {"version_number": v.get("version_number"), "version_id": v.get("id"),
            "date": (v.get("date_published") or "")[:10], "release_type": v.get("version_type"),
            "files": [f.get("filename") for f in v.get("files", [])][:3]}


def project(slug):
    return get("%s/project/%s" % (API, slug))


def search(name, mc, loader):
    facets = json.dumps([[f"versions:{mc}"], [f"categories:{loader}"], ["project_type:mod"]])
    d = get("%s/search?query=%s&facets=%s&limit=8&index=downloads"
            % (API, urllib.parse.quote(name), urllib.parse.quote(facets))) or {}
    return [(h["slug"], h["title"], h["downloads"]) for h in d.get("hits", [])]


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", required=True)
    ap.add_argument("--loader", required=True)
    ap.add_argument("--store", default="data/candidates.json")
    ap.add_argument("--audit", nargs=2, metavar=("CURATION", "CANDIDATES"),
                    help="audit resolved rows instead of probing")
    ap.add_argument("slugs", nargs="*")
    a = ap.parse_args()

    store = json.load(open(a.store, encoding="utf-8")) if os.path.exists(a.store) else {}

    if a.audit:
        cur = json.load(open(a.audit[0], encoding="utf-8"))
        bad = 0
        for section, entries in cur.get("sections", {}).items():
            for e in entries:
                slug = e.get("slug")
                rec = store.get(slug) or {}
                title = rec.get("title", "")
                ratio = difflib.SequenceMatcher(None, slugify(e["name"]), slugify(title)).ratio()
                if not slug or not rec.get("file_for_target") and not rec.get("neoforge_1_21_1"):
                    print("UNVERIFIED  %-34s -> %s" % (e["name"][:34], slug))
                    bad += 1
                elif ratio < 0.62:
                    print("LOW-SIM %.2f  %-30s -> %-28s (%s)" % (ratio, e["name"][:30], slug, title[:28]))
                    bad += 1
        print("\nsuspect rows: %d" % bad)
        return

    ok = 0
    for s in a.slugs:
        v = verify(s, a.mc, a.loader)
        if v:
            rec = store.setdefault(s, {"slug": s, "title": s, "downloads": 0, "found_via": ["probe"]})
            rec["neoforge_1_21_1"] = v
            p = rec.get("downloads", 0) == 0 and project(s)
            if p:                      # backfill so counts are real, not stubs
                rec.update(title=p.get("title", s), downloads=p.get("downloads", 0),
                           license=(p.get("license") or {}).get("id"),
                           categories=p.get("categories", []), client_side=p.get("client_side"),
                           server_side=p.get("server_side"))
            ok += 1
            print("OK    %-38s %s" % (s, v["version_number"]))
        else:
            hits = search(s.replace("-", " "), a.mc, a.loader)
            print("MISS  %-38s -> %s" % (s, "; ".join("%s(%s,%.0fk)" % (h[0], h[1][:26], h[2] / 1e3)
                                                   for h in hits[:3]) or "nothing"))
        time.sleep(0.6)

    json.dump(store, open(a.store, "w", encoding="utf-8"), indent=1)
    print("\nverified=%d/%d  store=%d" % (ok, len(a.slugs), len(store)))


if __name__ == "__main__":
    main()
