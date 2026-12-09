#!/usr/bin/env python3
"""Fail on line endings and whitespace that break a Windows-authored -> Linux deploy.

Copy into a repo as scripts/check_text_hygiene.py and run as a CI gate.

Why this exists as a gate rather than a style note: a CRLF shebang has already produced
`bash: /root/x.sh: /bin/bash^M: bad interpreter` (reads like a missing file, not a line
ending), and a CR inside an env file is silently appended to the value -- `. file` yields
`https://host/v1\r` and every provider call dies with "URL can't contain control
characters" while the config looks correct.

Checks every text file, no network, no third-party deps:
  1. no CR bytes (CRLF or stray CR)
  2. final newline present
  3. no trailing whitespace (markdown exempt: two spaces are a hard break)
  4. no UTF-8 BOM

Usage:  python3 check_text_hygiene.py [root]
Exit:   0 clean; 1 with findings printed to stdout.

Prove it gates before trusting it: write a file containing `key=value\r\n`, run it, expect
exit 1 and the filename in the output; delete the file and expect PASS.
"""

from __future__ import annotations

import pathlib
import sys

SKIP_DIRS = {".git", "target", "node_modules", "baseline", "dist", "build", ".gradle"}
TEXT_SUFFIXES = {
    ".rs", ".toml", ".yaml", ".yml", ".json", ".sh", ".md", ".py", ".js", ".mjs",
    ".ts", ".tsx", ".css", ".html", ".service", ".conf", ".env", ".example", ".txt",
}
TEXT_NAMES = {
    "NOTICE", "LICENSE", "Dockerfile", "Cargo.lock", "install.sh",
    ".editorconfig", ".gitignore", "rust-toolchain.toml", "Makefile",
}
MARKDOWN = {".md"}


def is_text_file(path: pathlib.Path) -> bool:
    return path.name in TEXT_NAMES or path.suffix in TEXT_SUFFIXES


def iter_files(root: pathlib.Path):
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file() and is_text_file(path):
            yield path


def main(argv: list[str]) -> int:
    root = pathlib.Path(argv[1] if len(argv) > 1 else ".").resolve()
    findings: list[str] = []
    checked = 0

    for path in iter_files(root):
        checked += 1
        raw = path.read_bytes()
        rel = path.relative_to(root)

        if raw.startswith(b"\xef\xbb\xbf"):
            findings.append(f"{rel}: UTF-8 BOM")

        if b"\r" in raw:
            first = raw.index(b"\r")
            line = raw[:first].count(b"\n") + 1
            findings.append(f"{rel}:{line}: carriage return (CRLF line ending)")

        if raw and not raw.endswith(b"\n"):
            findings.append(f"{rel}: no final newline")

        if path.suffix not in MARKDOWN:
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                findings.append(f"{rel}: not valid UTF-8")
                continue
            for lineno, line in enumerate(text.splitlines(), start=1):
                if line != line.rstrip():
                    findings.append(f"{rel}:{lineno}: trailing whitespace")

    print(f"checked {checked} files under {root}")
    if findings:
        print(f"FAIL ({len(findings)} findings)")
        for f in findings[:50]:
            print(f"  {f}")
        if len(findings) > 50:
            print(f"  ... and {len(findings) - 50} more")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
