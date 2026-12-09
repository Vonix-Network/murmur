#!/usr/bin/env python3
"""Find which jar(s) contain a literal string inside .class entries.

Use to test whether a mod is really the source of a runtime message before
reading its code. Absence from the accused jar, plus presence in the vanilla
server jar, means the mod only *routed* someone else's message through its logger.

Usage:
    jar_string_scan.py DIR [DIR ...] --needle 'Not a list' [--needle '...'] \
        [--suffix .class] [--context 40]
    jar_string_scan.py DIR --needle X --suffix .json --suffix .toml

Output, tab-separated: jar<TAB>entry<TAB>needle<TAB>printable-window

Notes
  * Java compiles interpolated messages as a prefix literal ("Not a list: " +
    value), so search a prefix, not the finished sentence.
  * Searches raw bytes, so it works on obfuscated entries too.
  * A near-empty server-<ver>.jar is usually a stub; the timestamped
    server-<ver>-<stamp>-srg.jar carries the real class names.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

PRINTABLE = re.compile(rb'[ -~]')


def scan_jar(jar: Path, needles, suffixes, context: int):
    try:
        zf = zipfile.ZipFile(jar)
    except Exception as exc:  # unreadable zip is reported, not fatal
        yield (jar.name, '<ZIP_ERROR>', '', repr(exc))
        return
    with zf:
        for entry in zf.namelist():
            if suffixes and not entry.endswith(suffixes):
                continue
            try:
                blob = zf.read(entry)
            except Exception:
                continue
            for needle in needles:
                start = blob.find(needle)
                while start != -1:
                    lo = max(0, start - context)
                    hi = min(len(blob), start + len(needle) + context)
                    window = b''.join(
                        ch if PRINTABLE.match(ch) else b'.' for ch in blob[lo:hi]
                    ).decode('ascii', 'replace')
                    yield (jar.name, entry, needle.decode('utf-8', 'replace'), window)
                    start = blob.find(needle, start + 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('roots', nargs='+', help='directories to scan for *.jar')
    ap.add_argument('--needle', action='append', required=True,
                    help='literal to search for; repeatable')
    ap.add_argument('--suffix', action='append', default=None,
                    help='entry suffix filter (default .class); repeatable')
    ap.add_argument('--context', type=int, default=40,
                    help='printable bytes either side of a hit (default 40)')
    args = ap.parse_args(argv)

    needles = [n.encode() for n in args.needle]
    suffixes = tuple(args.suffix) if args.suffix else ('.class',)

    jars = []
    for root in args.roots:
        root_path = Path(root)
        if root_path.is_file() and root_path.suffix == '.jar':
            jars.append(root_path)
        elif root_path.is_dir():
            jars.extend(sorted(root_path.glob('*.jar')))
        else:
            print(f'skip (not found): {root}', file=sys.stderr)

    if not jars:
        print('no jars found', file=sys.stderr)
        return 2

    hits = 0
    for jar in jars:
        for row in scan_jar(jar, needles, suffixes, args.context):
            print('\t'.join(row))
            hits += 1

    print(f'\n--- scanned {len(jars)} jar(s), {hits} hit(s) ---', file=sys.stderr)
    return 0 if hits else 1  # non-zero exit = literal absent everywhere


if __name__ == '__main__':
    sys.exit(main())
