#!/usr/bin/env python3
"""Count args of `new GuardianConfig.X(...)` calls throughout the VG codebase.

Handles nested parens and quoted strings so that inner commas (parseBool(v, k))
don't inflate the count. Strips `//` line comments and `/* */` block comments
(including javadoc) FIRST so that `{@code new GuardianConfig.Actions(18-arg)}`
mentions in doc-comments don't get flagged as source-code call sites — a
false-positive class that bit the Round-7 review before this fix.
Classifies each site as CANONICAL / LEGACY-N / NON-CANONICAL-N vs the record's
canonical arity from `GuardianConfig.java`.

Usage:
    python3 count_ctor_args.py /path/to/VonixGuardian-repo-or-worktree

Output: one line per non-canonical site.
    <relative-path>:<line>\t<Record>(<N>) canonical=<M> <STATUS>

Update RECORD_CANONICAL when a new sub-record is added or an existing one widens.
Values are (canonical_arg_count, [known_legacy_arg_counts]). Any arg count NOT in
{canonical} ∪ legacy is reported as NON-CANONICAL — a real defect.

Sites intentionally excluded from post-fix cleanup expectations:
  - `core/src/test/**` — tests use legacy shims by design; they are the compilation
    shims the record javadoc documents.
  - `core/src/main/java/network/vonix/guardian/core/storage/dbmigrate/MigrateDbCommand.java`
    — uses `Database(6-arg)` intentionally (null migrationTarget for the destination).
"""
import os
import re
import sys

# Canonical arities as of v1.3.6. UPDATE THIS DICT when a record widens.
RECORD_CANONICAL = {
    'Database': (7, [5, 6]),           # v1.3.1 X6 added Hikari (7); legacy 5 pre-migrationTarget, 6 pre-Hikari
    'Hikari': (4, []),
    'MigrationTarget': (5, []),
    'Queue': (3, []),
    'LogFile': (5, [4]),               # v1.3.1 X6 added forceSyncOnFlush
    'Actions': (32, [18, 31]),         # W5-07 widened 18→31, W4 widened 31→32
    'Permissions': (3, [2]),           # W3-B8 added perNodeOpLevels
    'Lookup': (4, []),
    'Privacy': (2, []),
    'Purge': (4, []),
    'Storage': (1, []),                # v1.3.1 X1
    'Rollback': (1, []),               # v1.3.1 X8
}


def strip_comments_preserving_lines(src):
    """Replace `//` line comments and `/* ... */` block comments with spaces,
    preserving newlines so line numbers stay accurate. Strings are respected —
    a `//` inside a "..." literal is not treated as a comment.
    """
    out = []
    i = 0
    n = len(src)
    in_str = False
    str_char = None
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ''
        if in_str:
            out.append(c)
            if c == '\\' and i + 1 < n:
                out.append(nxt)
                i += 2
                continue
            if c == str_char:
                in_str = False
            i += 1
            continue
        if c in ('"', "'"):
            in_str = True
            str_char = c
            out.append(c)
            i += 1
            continue
        if c == '/' and nxt == '/':
            # Line comment: replace up to (not including) the newline with spaces.
            j = src.find('\n', i)
            if j == -1:
                out.append(' ' * (n - i))
                break
            out.append(' ' * (j - i))
            i = j
            continue
        if c == '/' and nxt == '*':
            # Block comment (includes javadoc /** ... */): replace whole span
            # with spaces, keeping newlines so line numbers survive.
            j = src.find('*/', i + 2)
            if j == -1:
                # Unterminated block comment — replace to end.
                for ch in src[i:]:
                    out.append('\n' if ch == '\n' else ' ')
                break
            for ch in src[i:j + 2]:
                out.append('\n' if ch == '\n' else ' ')
            i = j + 2
            continue
        out.append(c)
        i += 1
    return ''.join(out)


def count_args(src, start):
    """Return (arg_count, close_paren_index). start points AFTER the opening `(`."""
    i = start
    depth = 1
    commas = 0
    in_str = False
    str_char = None
    while i < len(src) and depth > 0:
        c = src[i]
        if in_str:
            if c == '\\':
                i += 2
                continue
            if c == str_char:
                in_str = False
        else:
            if c in ('"', "'"):
                in_str = True
                str_char = c
            elif c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
            elif c == ',' and depth == 1:
                commas += 1
        i += 1
    # Empty parens = 0 args
    body = src[start:i].strip()
    args = 0 if not body else commas + 1
    return args, i


def scan_java(path):
    with open(path) as f:
        src = f.read()
    # Strip comments FIRST so javadoc `{@code new GuardianConfig.Actions(18-arg)}`
    # mentions can never masquerade as source-code call sites.
    src = strip_comments_preserving_lines(src)
    findings = []
    pat = re.compile(r'\bnew\s+GuardianConfig\.(\w+)\s*\(')
    for m in pat.finditer(src):
        record = m.group(1)
        if record not in RECORD_CANONICAL:
            continue
        args, _ = count_args(src, m.end())
        line_no = src[:m.start()].count('\n') + 1
        canonical, legacy = RECORD_CANONICAL[record]
        if args == canonical:
            status = 'CANONICAL'
        elif args in legacy:
            status = f'LEGACY-{args}'
        else:
            status = f'NON-CANONICAL-{args}'
        findings.append((line_no, record, args, canonical, status))
    return findings


def main():
    if len(sys.argv) < 2:
        print('usage: count_ctor_args.py <repo-root>', file=sys.stderr)
        sys.exit(2)
    root = sys.argv[1]
    for dp, dns, fns in os.walk(root):
        # Skip build outputs and VCS
        if any(seg in dp for seg in ('/build/', '/.gradle', '/out/', '/.git')):
            continue
        for fn in fns:
            if not fn.endswith('.java'):
                continue
            fp = os.path.join(dp, fn)
            for ln, rec, args, canon, status in scan_java(fp):
                if status.startswith('CANONICAL'):
                    continue
                rel = os.path.relpath(fp, root)
                print(f'{rel}:{ln}\t{rec}({args}) canonical={canon} {status}')


if __name__ == '__main__':
    main()
