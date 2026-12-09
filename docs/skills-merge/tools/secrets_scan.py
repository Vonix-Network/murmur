#!/usr/bin/env python3
"""Credential-like value scanner for skill files (brief §6 secrets rule).

Scans a tree for credential-shaped values. Finds are FLAGGED with path+line;
nothing is redacted automatically — flags go to the report for Pargon.
Tuned to avoid paths/hostnames (allowed workflow detail).
"""
import re
import sys
from pathlib import Path

PATTERNS = [
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("openai-sk", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("private-key-block", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("password-assign", re.compile(r"(?i)\b(password|passwd|secret)\b\s*[:=]\s*['\"](?!$)(?!\{)(?!\{\{|(?i:change|me|placeholder|example|xxx|<)[^'\"]{4,})[^'\"]{4,}['\"]")),
    ("api-key-assign", re.compile(r"(?i)\bapi[_-]?key\b\s*[:=]\s*['\"](?!$)(?!\{)(?!\{\{|(?i:your|xxx|<|\$\{)[^'\"]{8,})[^'\"]{8,}['\"]")),
    ("bearer-token", re.compile(r"\bBearer\s+[A-Za-z0-9_-]{25,}\b")),
    ("bot-token", re.compile(r"\b[0-9]{8,12}:[A-Za-z0-9_-]{35,}\b")),
]

EXCLUDE_DIRS = {".git", "node_modules", "target"}
ALLOW_LIST_HINTS = ("$(", "${", "{{", "<your", "YOUR_", "changeme", "example", "REDACTED")


def scan(root: Path):
    flags = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        if p.suffix in (".png", ".jpg", ".jar", ".ico", ".woff", ".ttf", ".pdf", ".zip", ".gz", ".bin"):
            continue
        try:
            text = p.read_text(errors="replace")
        except Exception:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for name, pat in PATTERNS:
                m = pat.search(line)
                if m and not any(h.lower() in m.group(0).lower() for h in ALLOW_LIST_HINTS):
                    flags.append((name, str(p), i, m.group(0)[:60]))
    return flags


if __name__ == "__main__":
    root = Path(sys.argv[1])
    flags = scan(root)
    print(f"FLAGS={len(flags)}")
    for name, path, line, snippet in flags:
        print(f"{name}\t{path}:{line}\t{snippet}")
