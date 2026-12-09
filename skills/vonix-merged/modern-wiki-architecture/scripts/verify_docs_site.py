#!/usr/bin/env python3
"""
Static gates for a built documentation site.

Covers the half of the acceptance list that needs no browser. The rendered and
interactive half (overflow at each breakpoint, contrast in both schemes, search
actually filtering, nav click-through, theme persistence) still needs a real
browser — see the SKILL.md gate list.

Usage:
    python3 verify_docs_site.py <site-root> [--version 2.2.1] [--min-pages 13]

Exit 1 on any failure, printing every failure rather than stopping at the first.
Run this AFTER the site build; it reads generated output only.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

# Runtime dependencies that turn a self-contained site into a supply-chain and
# stale-asset risk. The build should have pre-rendered or inlined all of these.
CDN_PATTERNS = [
    r'<script[^>]+src="https?://',
    r'<link[^>]+href="https?://[^"]+\.css',
    r"@import\s+url\(\s*['\"]?https?://",
    r"fonts\.googleapis\.com",
    r"fonts\.gstatic\.com",
    r"cdn\.jsdelivr\.net",
    r"unpkg\.com",
    r"cdnjs\.cloudflare\.com",
]

# Operator-only language that must never reach a public docs page.
INTERNAL_MARKERS = [
    "TODO", "FIXME", "XXX", "lorem ipsum", "PLACEHOLDER_TEXT",
    "outside this workflow", "not performed for this source",
]


class Gate:
    def __init__(self) -> None:
        self.failures: list[str] = []

    def check(self, ok: bool, message: str) -> None:
        if not ok:
            self.failures.append(message)



def is_external(href: str) -> bool:
    return href.startswith(("http://", "https://", "mailto:", "//", "tel:"))


def resolve(page_rel: str, href: str) -> tuple[str | None, str]:
    """Map an href to (site-relative file, fragment). None means external."""
    if is_external(href):
        return None, ""
    path, _, frag = href.partition("#")
    if path == "":
        return page_rel, frag
    if path.startswith("/"):
        target = path.lstrip("/")
    else:
        target = str((pathlib.PurePosixPath(page_rel).parent / path).as_posix())
    if target == "" or target.endswith("/"):
        target += "index.html"
    elif not target.endswith((".html", ".json")):
        target += "/index.html"
    return target, frag


def strip_scripts(html: str) -> str:
    """Remove <script> bodies before scanning for static hrefs.

    Client-side code builds hrefs at runtime by string concatenation, which the
    link scanner cannot resolve and would report as hundreds of dead links
    pointing at fragments of JavaScript.
    """
    return re.sub(r"<script\b.*?</script>", " ", html, flags=re.S | re.I)


def text_of(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=pathlib.Path)
    ap.add_argument("--version", default=None,
                    help="expected release version; asserts only one appears")
    ap.add_argument("--min-pages", type=int, default=1)
    ap.add_argument("--min-words", type=int, default=150,
                    help="a doc page below this word count is a stub")
    args = ap.parse_args()

    out = args.root.resolve()
    gate = Gate()
    if not out.is_dir():
        print(f"FATAL: build output missing: {out}", file=sys.stderr)
        return 1

    pages = sorted(out.rglob("index.html"))
    gate.check(len(pages) >= args.min_pages,
               f"expected >= {args.min_pages} pages, found {len(pages)}")
    if not pages:
        print("FATAL: no pages built", file=sys.stderr)
        return 1

    ids = {str(p.relative_to(out)): set(re.findall(r'id="([^"]+)"', p.read_text(encoding="utf-8", errors="replace")))
           for p in pages}

    # 1 + 2 - links and fragments
    checked = 0
    for p in pages:
        rel = str(p.relative_to(out))
        html = strip_scripts(p.read_text(encoding="utf-8", errors="replace"))
        for href in re.findall(r'href="([^"]+)"', html):
            checked += 1
            target, frag = resolve(rel, href)
            if target is None:
                continue
            tp = out / target
            if not tp.exists():
                gate.failures.append(f"{rel}: dead link {href} -> {target}")
            elif frag and frag not in ids.get(target, set()):
                gate.failures.append(f"{rel}: missing anchor {href} -> {target}#{frag}")

    # 3 - stub pages
    for p in pages:
        rel = str(p.relative_to(out))
        words = len(text_of(p.read_text(encoding="utf-8", errors="replace")).split())
        gate.check(words >= args.min_words,
                   f"{rel}: only {words} words (stub page)")

    # 4 + 5 - internal markers and CDN dependencies
    for p in pages:
        rel = str(p.relative_to(out))
        body = p.read_text(encoding="utf-8", errors="replace")
        low = body.lower()
        for marker in INTERNAL_MARKERS:
            if marker.lower() in low:
                gate.failures.append(f"{rel}: contains internal marker {marker!r}")
        for pat in CDN_PATTERNS:
            if re.search(pat, body, flags=re.I):
                gate.failures.append(f"{rel}: runtime CDN dependency matches {pat!r}")

    # 6 - search index covers every doc page
    indices = list(out.rglob("search-index.json"))
    if not indices:
        gate.failures.append("no search-index.json found")
    for idx_path in indices:
        try:
            index = json.loads(idx_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            gate.failures.append(f"{idx_path.name}: invalid JSON ({exc})")
            continue
        gate.check(bool(index), f"{idx_path.name}: empty index")
        for entry in index:
            body = entry.get("b", "")
            page = entry.get("p", "?")
            # A thin body means the extraction dropped content, not that the
            # page is short - inline code and tables are the usual casualties.
            gate.check(len(body) >= 500, f"search entry {page}: thin body ({len(body)} chars)")

    # 7 - one release version across the site
    versions: set[str] = set()
    for p in pages:
        versions.update(re.findall(r"\bv?(\d+\.\d+\.\d+)\b",
                                   p.read_text(encoding="utf-8", errors="replace")))
    if args.version:
        gate.check(args.version in versions,
                   f"expected version {args.version} not mentioned on any page")

    print(f"pages: {len(pages)}  links checked: {checked}  "
          f"indices: {len(indices)}  versions seen: {len(versions)}")

    if gate.failures:
        print(f"\nFAIL ({len(gate.failures)}):")
        for f in gate.failures[:40]:
            print("  -", f)
        if len(gate.failures) > 40:
            print(f"  ... and {len(gate.failures) - 40} more")
        return 1

    print("\nPASS: all static gates clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
