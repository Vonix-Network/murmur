#!/usr/bin/env python3
"""Resolve a modpack's jars -> CurseForge projectID/fileID without an API key.

CurseForge holds headless browsers at its Cloudflare interstitial and our profile token is a
site token (uploads + game versions only), so api.curseforge.com is out. api.cfwidget.com is
keyed by slug, answers without a challenge, and lists every file with its real name and id.

Slug source: the Modrinth index entry's `downloads` URL carries the Modrinth project id; that
project's `slug` is usually the same slug CurseForge uses.

Usage:
  python cf_resolve_cfwidget.py <path-to-modrinth.index.json> [out-dir]

Outputs cf_map.json (resolved) and cf_unresolved.json (mirror gaps -- report them, never guess).
Match order: exact filename -> normalized filename -> same MC/loader + name overlap >= 0.75.
Exit code 2 means some jars are unresolved, which is normal (partial mirror coverage).
"""
import json, os, re, sys, time, urllib.error, urllib.request

UA = {"User-Agent": "cf-resolver/1.0 (modpack tooling)", "Accept": "application/json"}


def get_json(url, tries=4, allow_404=True):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404 and allow_404:
                return None
            if e.code in (429, 503):
                time.sleep(6 * (i + 1))
                continue
            return {"__error__": str(e.code)}
        except Exception:
            time.sleep(3 * (i + 1))
    return {"__error__": "timeout"}


def normalize(name):
    s = re.sub(r"\.jar$", "", name.lower())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def match_file(project, jar):
    files = project.get("files") or []
    for f in files:
        if (f.get("name") or "").lower() == jar.lower():
            return f, "exact"
    want = normalize(jar)
    for f in files:
        if normalize(f.get("name", "")) == want:
            return f, "normalized"
    tokens = set(w for w in want.split() if len(w) > 2)
    scored = []
    for f in files:
        vers = str(f.get("versions", []))
        if "NeoForge" not in vers or not re.search(r"1\.\d+(\.\d+)?", vers):
            continue
        ft = set(w for w in normalize(f.get("name", "")).split() if len(w) > 2)
        if tokens and ft:
            scored.append((len(tokens & ft) / len(tokens), f))
    scored.sort(key=lambda x: -x[0])
    if scored and scored[0][0] >= 0.75:
        return scored[0][1], "token"
    return None, "miss"


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    index_path = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.getcwd()
    cache_dir = os.path.join(out_dir, "cfwidget_cache")
    os.makedirs(cache_dir, exist_ok=True)
    index = json.load(open(index_path, encoding="utf-8"))

    def project_for(slug):
        path = os.path.join(cache_dir, re.sub(r"[^a-z0-9_.-]", "_", slug) + ".json")
        if os.path.exists(path):
            return json.load(open(path, encoding="utf-8"))
        d = get_json("https://api.cfwidget.com/minecraft/mc-mods/%s?files=true" % slug)
        time.sleep(0.5)
        if isinstance(d, dict) and d.get("id"):
            json.dump(d, open(path, "w", encoding="utf-8"))
            return d
        return None

    resolved, unresolved, slugs = {}, {}, {}
    for entry in index["files"]:
        jar = os.path.basename(entry["path"])
        mid = entry.get("modrinthProject") or ""
        if not mid:
            m = re.search(r"cdn\.modrinth\.com/data/([^/]+)/versions/", " ".join(entry.get("downloads", [])))
            mid = m.group(1) if m else ""
        slug = None
        if mid:
            if mid not in slugs:
                meta = get_json("https://api.modrinth.com/v2/project/" + mid)
                slugs[mid] = meta.get("slug") if isinstance(meta, dict) else None
            slug = slugs[mid]
        project = project_for(slug) if slug else None
        if not project:
            unresolved[jar] = {"reason": "no cfwidget project", "slug": slug}
            continue
        f, how = match_file(project, jar)
        if not f:
            unresolved[jar] = {"reason": "no matching file", "project": project["id"], "slug": slug}
            continue
        resolved[jar] = {"projectID": project["id"], "fileID": f["id"], "fileName": f.get("name"),
                         "project": project.get("title"), "confidence": how}

    json.dump(resolved, open(os.path.join(out_dir, "cf_map.json"), "w", encoding="utf-8"), indent=1)
    json.dump(unresolved, open(os.path.join(out_dir, "cf_unresolved.json"), "w", encoding="utf-8"), indent=1)
    exact = sum(1 for v in resolved.values() if v["confidence"] in ("exact", "normalized"))
    print("resolved=%d (exact=%d token=%d) unresolved=%d"
          % (len(resolved), exact, len(resolved) - exact, len(unresolved)))
    for jar, info in sorted(unresolved.items()):
        print("  UNRESOLVED %-52s %s" % (jar[:52], info.get("reason")))
    return 0 if not unresolved else 2


if __name__ == "__main__":
    raise SystemExit(main())
