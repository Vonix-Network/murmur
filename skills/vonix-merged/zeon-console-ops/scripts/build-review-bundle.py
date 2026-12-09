#!/usr/bin/env python3
"""Inline a page's /ui/ assets into one self-contained HTML file.

The pages are served with tags like <link href="/ui/x.css"> and
<script src="/ui/x.js">. A reviewer — or an offline check — needs the CSS and JS
beside the HTML, so this rewrites each reference into the file itself:

    <link rel=stylesheet href=/ui/x.css>  ->  <style>...</style>
    <script src=/ui/x.js></script>        ->  <script>...</script>

Usage:
    build-review-bundle.py <assets-dir> <page.html> <out.html> [--fixture F.js]

Two things make the bundle actually render; skipping either yields a blank page
that looks like a layout catastrophe:

1. The served page's CSP meta (`script-src 'self'`) correctly refuses an inline
   script, and inlining is the whole point. A review file is not served by the
   console, so the meta is removed and the removal is recorded in the file. The
   header the server sends stays in force on the real routes.

2. Under file:// every /api/* read fails and the shell mounts empty. Pass
   --fixture with a script that answers the reads with representative data and
   refuses writes with the server's own envelope shape, so a reviewer clicking
   Save sees the refusal path rather than a fake success. The fixture must carry a
   visible on-page marker so a fixture value is never mistaken for live data.

Assets that the page references but that are not in the directory are reported
rather than silently dropped.
"""

import re
import sys
from pathlib import Path


def inline(assets: Path, page_name: str, out: Path, fixture: Path | None) -> None:
    page = (assets / page_name).read_text(encoding='utf-8')
    dropped = []

    def repl_link(match: re.Match) -> str:
        name = match.group(1)
        path = assets / name
        if not path.is_file():
            dropped.append(name)
            return match.group(0)
        return '<style>\n/* ---- inlined from /ui/%s ---- */\n%s\n</style>' % (
            name, path.read_text(encoding='utf-8'))

    page = re.sub(r'<link[^>]*rel="stylesheet"[^>]*href="/ui/([^"]+)"[^>]*>', repl_link, page)
    page = re.sub(r'<link[^>]*href="/ui/([^"]+\.css)"[^>]*>', repl_link, page)

    def repl_script(match: re.Match) -> str:
        name = match.group(1)
        path = assets / name
        if not path.is_file():
            dropped.append(name)
            return match.group(0)
        body = path.read_text(encoding='utf-8')
        # A literal </script> inside a JS string would end the block early.
        body = body.replace('</script>', '<\\/script>')
        return '<script>\n/* ---- inlined from /ui/%s ---- */\n%s\n</script>' % (name, body)

    page = re.sub(r'<script[^>]*src="/ui/([^"]+\.js)"[^>]*>\s*</script>', repl_script, page)

    # Drop the CSP meta with a recorded reason (see module docstring, point 1).
    page = re.sub(
        r'<meta[^>]*http-equiv="Content-Security-Policy"[^>]*>',
        '<!-- review bundle: the served page\'s CSP meta is removed so inlined modules can run -->',
        page,
    )

    # The fixture must run BEFORE any page script, or the shell's first reads fail.
    if fixture is not None:
        body = fixture.read_text(encoding='utf-8')
        marker = re.search(r'<script', page)
        if marker:
            page = (page[:marker.start()] + '<script>\n' + body + '\n</script>\n'
                    + page[marker.start():])

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding='utf-8')
    print('wrote %s (%d KB)' % (out, len(page) // 1024))
    for name in sorted(set(dropped)):
        print('  left outside the bundle: /ui/%s' % name)
    leftovers = [n for n in set(re.findall(r'/ui/([A-Za-z0-9_.-]+)', page))
                 if not (assets / n).is_file()]
    for n in sorted(leftovers):
        print('  still referenced but not on disk: /ui/%s' % n)
    print('  external refs remaining: %d'
          % len(re.findall(r'(?:src|href)="(?:/ui/|https?://)[^"]+"', page)))


def main() -> None:
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    assets = Path(sys.argv[1]).resolve()
    page_name = sys.argv[2]
    out = Path(sys.argv[3]).resolve()
    fixture = None
    for i, a in enumerate(sys.argv):
        if a == '--fixture':
            fixture = Path(sys.argv[i + 1]).resolve()
    inline(assets, page_name, out, fixture)


if __name__ == '__main__':
    main()
