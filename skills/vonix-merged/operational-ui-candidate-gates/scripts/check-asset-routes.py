#!/usr/bin/env python3
"""Assert every asset a page references is actually served by the router.

Use in apps that EMIT assets rather than statically serving a directory — a Rust
`include_str!`, a Go `embed.FS`, a bundled single binary. In that shape a new
`web/foo.js` is invisible until someone adds a route for it, and the failure is
silent at every other layer:

  file exists on disk            ✓
  asset-hash generator picks it  ✓   (it globs the directory)
  build succeeds                 ✓
  test suite passes              ✓
  deploy succeeds                ✓
  page loads and renders         ✓
  the referenced URL            404

So the page ships markup that references a script which never arrives, and the
feature is inert with no error anywhere the operator can see.

Usage
-----
    check-asset-routes.py --src crates/api/src/main.rs \
                          --web crates/web/web \
                          --route-pattern '.route\(\s*"([^"]+)"' \
                          --directory-prefix /fonts/ --directory-prefix /icons/

Exits 1 listing (a) page references with no matching route and (b) references
to files that do not exist. Both directions matter: the first is the shipped
bug, the second is a typo that 404s the same way.

PROVE THE GATE: delete one route and require exit 1 naming that exact asset
before trusting a green run. A path-checker that never went red has not been
exercised.
"""
import argparse
import os
import re
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="router source file to scan")
    ap.add_argument("--web", required=True, help="directory of served page assets")
    ap.add_argument(
        "--route-pattern",
        default=r'\.route\(\s*"([^"]+)"',
        help="regex with one capture group yielding a registered route path",
    )
    ap.add_argument(
        "--directory-prefix",
        action="append",
        default=[],
        help="asset URL prefix served by a whole-directory handler (repeatable)",
    )
    ap.add_argument(
        "--skip-prefix",
        action="append",
        default=["/api/"],
        help="reference prefix that is an endpoint, not an asset (repeatable)",
    )
    args = ap.parse_args()

    src = open(args.src, encoding="utf-8").read()
    routes = set(re.findall(args.route_pattern, src))

    # `src=`/`href=` local absolute references, query string stripped.
    ref_re = re.compile(r'(?:src|href)="(/[^"?]+)(?:\?[^"]*)?"')
    missing, dangling, checked = [], [], 0

    for name in sorted(os.listdir(args.web)):
        if not name.endswith(".html"):
            continue
        html = open(os.path.join(args.web, name), encoding="utf-8").read()
        for ref in ref_re.findall(html):
            if any(ref.startswith(p) for p in args.directory_prefix):
                continue
            if any(ref.startswith(p) for p in args.skip_prefix):
                continue
            # A trailing slash or a dotless leaf is a page route, not an asset.
            if ref.endswith("/") or not os.path.basename(ref).count("."):
                continue
            checked += 1
            if ref not in routes:
                missing.append(f"{name}: {ref}")
            if not os.path.exists(os.path.join(args.web, ref.lstrip("/"))):
                dangling.append(f"{name}: {ref}")

    print(f"local asset references checked: {checked}")
    print(f"routes registered in {args.src}: {len(routes)}")

    failed = False
    if missing:
        failed = True
        print("\nMISSING ROUTE (page references an asset nothing serves):")
        for m in missing:
            print("  -", m)
    if dangling:
        failed = True
        print("\nDANGLING REFERENCE (page references a file that does not exist):")
        for d in dangling:
            print("  -", d)

    if failed:
        return 1
    print("\nevery referenced asset is both present and routed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
