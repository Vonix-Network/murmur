#!/usr/bin/env python3
"""Resolve classpath + LWJGL natives for a headless Forge client instance.

Usage: forge-client-env.py <instance_dir> <forge_id> <vanilla_id> <lwjgl_version> <out_prefix>

Reads BOTH the vanilla and Forge version jsons (Forge `inheritsFrom` vanilla), downloads any
missing library from each entry's downloads.artifact.url, keeps exactly ONE LWJGL version, and
writes <out_prefix>-classpath.txt and <out_prefix>-natives.txt.
"""
import json
import os
import sys
import urllib.request

BASE = sys.argv[1]
FORGE_ID = sys.argv[2]
VANILLA_ID = sys.argv[3]
LWJGL_VER = sys.argv[4]
PREFIX = sys.argv[5]

vanilla = json.load(open(os.path.join(BASE, "versions", VANILLA_ID, VANILLA_ID + ".json")))
forge = json.load(open(os.path.join(BASE, "versions", FORGE_ID, FORGE_ID + ".json")))


def lib_path(name):
    parts = name.split(":")
    group, artifact, version = parts[0], parts[1], parts[2]
    classifier = "-" + parts[3] if len(parts) == 4 else ""
    return os.path.join(*group.split("."), artifact, version, f"{artifact}-{version}{classifier}.jar")


def fetch(path, url):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        urllib.request.urlretrieve(url, path)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"WARN download failed {url}: {exc}", file=sys.stderr)
        return False


cp = []
natives = []
for doc in (vanilla, forge):
    for lib in doc.get("libraries", []):
        name = lib.get("name", "")
        if not name:
            continue
        rel = lib_path(name)
        full = os.path.join(BASE, "libraries", rel)
        art = lib.get("downloads", {}).get("artifact")
        if art and not os.path.exists(full):
            fetch(full, art["url"])
        if not os.path.exists(full):
            continue
        # keep only the pinned LWJGL version
        if "/lwjgl" in full and LWJGL_VER not in full:
            continue
        cp.append(full)
        nats = lib.get("natives")
        if nats and nats.get("linux"):
            cl = lib.get("downloads", {}).get("classifiers", {}).get(nats["linux"])
            if cl:
                nf = os.path.join(BASE, "libraries", cl["path"])
                if not os.path.exists(nf):
                    fetch(nf, cl["url"])
                if os.path.exists(nf) and LWJGL_VER in nf:
                    natives.append(nf)

# dedupe preserving order
seen = set()
cp = [e for e in cp if not (e in seen or seen.add(e))]

open(f"{PREFIX}-classpath.txt", "w").write(":".join(cp))
open(f"{PREFIX}-natives.txt", "w").write(":".join(natives))
print(f"{PREFIX}: cp={len(cp)} natives={len(natives)}")
