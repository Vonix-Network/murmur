#!/usr/bin/env python3
"""Cross-check a frontend nav/permission map against the backend's permission catalogue.

The defect this catches: a tab naming a permission the server never defines makes its
guard false forever, so the tab is hidden with no error anywhere and the operator
silently loses a feature. Superadmin test accounts usually bypass the check, so the
bug ships green.

Exit 1 when any nav key references an undefined permission.

Usage:
    check-nav-permissions.py <frontend-js> <backend-source> [--map NAME] [--perm-regex RE]

Defaults target the common shape: a JS object literal named TAB_PERMISSION whose values
are permission strings, and a Rust (or any) catalogue file where permission ids appear as
quoted dotted lowercase strings.

Examples:
    check-nav-permissions.py web/admin.js src/admin.rs
    check-nav-permissions.py web/nav.js src/auth.rs --map NAV_PERMISSION
"""
import argparse
import re
import sys


def extract_map(js: str, map_name: str) -> list[tuple[str, str]]:
    """Return [(nav_key, permission)] from `const <map_name> = { key: "perm", ... }`."""
    m = re.search(
        r"(?:const|let|var)\s+" + re.escape(map_name) + r"\s*=\s*\{(.*?)\n\s*\};?",
        js,
        re.S,
    )
    if not m:
        # Fall back to a brace-balanced scan so a one-line object still works.
        start = js.find(map_name)
        if start < 0:
            sys.exit(f"could not find {map_name} in the frontend source")
        brace = js.find("{", start)
        depth = 0
        for i in range(brace, len(js)):
            if js[i] == "{":
                depth += 1
            elif js[i] == "}":
                depth -= 1
                if depth == 0:
                    body = js[brace + 1 : i]
                    break
        else:
            sys.exit(f"unbalanced braces after {map_name}")
    else:
        body = m.group(1)

    # key: "perm"  — accept quoted or bare keys, and both quote styles.
    pairs = re.findall(
        r"['\"]?([A-Za-z0-9_-]+)['\"]?\s*:\s*['\"]([^'\"]+)['\"]", body
    )
    if not pairs:
        sys.exit(f"{map_name} parsed to zero entries — check the shape")
    return pairs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("frontend")
    ap.add_argument("backend")
    ap.add_argument("--map", default="TAB_PERMISSION", help="name of the JS map object")
    ap.add_argument(
        "--perm-regex",
        default=r'"([a-z][a-z0-9_]*\.[a-z0-9_.]+)"',
        help="regex capturing permission ids in the backend source",
    )
    args = ap.parse_args()

    js = open(args.frontend, encoding="utf-8", errors="replace").read()
    backend = open(args.backend, encoding="utf-8", errors="replace").read()

    wanted = extract_map(js, args.map)
    defined = set(re.findall(args.perm_regex, backend))

    print(f"nav entries demanding a permission: {len(wanted)}")
    print(f"permissions defined backend-side:   {len(defined)}")
    print()

    broken = []
    for key, perm in wanted:
        ok = perm in defined
        if not ok:
            broken.append((key, perm))
        print(f"  {'OK    ' if ok else 'BROKEN'} {key:<14} {perm}")

    print()
    if broken:
        print(f"BROKEN: {len(broken)} nav entr{'y' if len(broken) == 1 else 'ies'} reference a permission that does not exist:")
        for key, perm in broken:
            print(f"  {key}: {perm}")
        print()
        print("A key that can never be granted hides its tab permanently, for every role.")
        print("Fix the key, or add the permission to the backend catalogue.")
        return 1

    print("every nav entry's permission exists backend-side")
    return 0


if __name__ == "__main__":
    sys.exit(main())
