#!/usr/bin/env python3
"""Canonicalize test-code back-compat GuardianConfig / sub-record ctor calls.

Companion to fix_cell_ctors.py. That script targets producer code and threads
GETTERS (a.mixinHotEvents(), lf.forceSyncOnFlush()) because a live sub-record
is in scope. This script targets TEST code and injects LITERAL DEFAULTS + the
sub-record's own .defaults() factory calls, because tests build configs from
scratch and have no getter to thread.

Ships with:
  - Rewriter mode (default): rewrite files in place, restart scan after each
    successful rewrite (byte offsets shift). Prints per-file rewrite counts.
  - Verifier mode (--verify): report any remaining shim-arity call sites
    without editing. Fast feedback loop before ./gradlew.

Transformations covered:
  new GuardianConfig(9)   -> insert Storage.defaults(), Rollback.defaults() after purge; append "en_us"
  new GuardianConfig(10)  -> insert Storage.defaults(), Rollback.defaults() after purge
  new GuardianConfig(11)  -> insert Rollback.defaults() after storage
  new (GuardianConfig.)?Database(5)     -> append null, GuardianConfig.Hikari.defaults()
  new (GuardianConfig.)?Database(6)     -> append GuardianConfig.Hikari.defaults()
  new (GuardianConfig.)?LogFile(4)      -> append true (forceSyncOnFlush)
  new (GuardianConfig.)?Actions(18)     -> append 13 W5-07 CP-parity defaults + true (mixinHotEvents)
  new (GuardianConfig.)?Actions(31)     -> append true (mixinHotEvents)
  new (GuardianConfig.)?Permissions(2)  -> append java.util.Map.of() (perNodeOpLevels)

W5-07 tail values (must match record javadoc + GuardianConfig.defaults()):
  logNaturalBreaks=true, logTreeGrowth=true, logMushroomGrowth=true,
  logVineGrowth=true, logSculkSpread=true, logPortals=true,
  logWaterFlow=false, logLavaFlow=false, logFireExtinguish=true,
  logCampfireStart=true, logHopperMetaFilter=false,
  logDuplicateSuppression=true, logCancelledChat=false,
  mixinHotEvents=true

PITFALLS ENCODED IN THIS SCRIPT (do not "fix" them without reading
references/test-ctor-canonicalization-cc1.md first):

  1. Injected args carry NO inline `// comment`. A trailing `//` swallows the
     next comma at join time and breaks the ctor. Provenance goes in the
     commit message.
  2. After every successful rewrite the outer loop RESTARTS from a fresh
     pat.finditer — byte offsets shift, and a stale match list corrupts.
  3. String literals ("..."), char literals ('...'), // and /* */ comments
     are skipped by both the paren matcher and the arg splitter.
  4. Storage / Rollback / Hikari are nested types — always emit
     GuardianConfig.Storage.defaults() etc. (fully qualified) so callers
     without an explicit import still compile.

FOR A FUTURE WIDENING WAVE:

  1. Copy this script to a wave-specific name (e.g. fix_test_ctors_dd1.py).
  2. Add the newly widened record to PATTERNS with its pre-widening arity
     and a transform() that appends the correct literal default.
  3. Update the tail-value tables above.
  4. Run --verify first to size the sweep; then run without --verify to edit;
     then run --verify again to confirm zero remaining shim sites.
  5. In the same PR, add @Deprecated(since="<ver>", forRemoval=true) to the
     new shim overload in GuardianConfig.java — otherwise the sites will drift
     back next round because callers get no lint nudge.

Usage:
    python3 fix_test_ctors.py FILE [FILE ...]
    python3 fix_test_ctors.py --verify FILE [FILE ...]
"""

from __future__ import annotations

import argparse
import re
import sys
from typing import List, Tuple


def find_matching_paren(src: str, open_pos: int) -> int:
    """Find matching ')' for '(' at open_pos. Respects strings, chars, //, /* */."""
    assert src[open_pos] == '('
    depth = 0
    i = open_pos
    n = len(src)
    while i < n:
        c = src[i]
        if c == '"':
            i += 1
            while i < n and src[i] != '"':
                if src[i] == '\\':
                    i += 2
                    continue
                i += 1
            i += 1
            continue
        if c == "'":
            i += 1
            while i < n and src[i] != "'":
                if src[i] == '\\':
                    i += 2
                    continue
                i += 1
            i += 1
            continue
        if c == '/' and i + 1 < n:
            if src[i + 1] == '/':
                while i < n and src[i] != '\n':
                    i += 1
                continue
            if src[i + 1] == '*':
                i += 2
                while i < n - 1 and not (src[i] == '*' and src[i + 1] == '/'):
                    i += 1
                i += 2
                continue
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def split_top_level_args(argstr: str) -> List[str]:
    """Split comma-separated args at top level. Strings/chars/comments preserved verbatim."""
    parts: List[str] = []
    depth = 0
    buf: List[str] = []
    i = 0
    n = len(argstr)
    while i < n:
        c = argstr[i]
        if c == '"':
            buf.append(c); i += 1
            while i < n and argstr[i] != '"':
                if argstr[i] == '\\':
                    buf.append(argstr[i]); i += 1
                    if i < n:
                        buf.append(argstr[i]); i += 1
                    continue
                buf.append(argstr[i]); i += 1
            if i < n:
                buf.append(argstr[i]); i += 1
            continue
        if c == "'":
            buf.append(c); i += 1
            while i < n and argstr[i] != "'":
                if argstr[i] == '\\':
                    buf.append(argstr[i]); i += 1
                    if i < n:
                        buf.append(argstr[i]); i += 1
                    continue
                buf.append(argstr[i]); i += 1
            if i < n:
                buf.append(argstr[i]); i += 1
            continue
        if c == '/' and i + 1 < n:
            if argstr[i + 1] == '/':
                while i < n and argstr[i] != '\n':
                    buf.append(argstr[i]); i += 1
                if i < n:
                    buf.append(argstr[i]); i += 1
                continue
            if argstr[i + 1] == '*':
                buf.append('/'); buf.append('*'); i += 2
                while i < n - 1 and not (argstr[i] == '*' and argstr[i + 1] == '/'):
                    buf.append(argstr[i]); i += 1
                if i < n - 1:
                    buf.append('*'); buf.append('/'); i += 2
                continue
        if c in '([{':
            depth += 1
            buf.append(c); i += 1; continue
        if c in ')]}':
            depth -= 1
            buf.append(c); i += 1; continue
        if c == ',' and depth == 0:
            parts.append(''.join(buf))
            buf = []
            i += 1
            continue
        buf.append(c); i += 1
    if buf:
        parts.append(''.join(buf))
    return parts


def detect_indent(argstr: str, arg_parts: List[str]) -> str:
    if not arg_parts:
        return "            "
    last = arg_parts[-1]
    idx = last.rfind('\n')
    if idx >= 0:
        return re.match(r'\s*', last[idx + 1:]).group(0)
    first = arg_parts[0]
    idx = first.find('\n')
    if idx >= 0:
        return re.match(r'\s*', first[idx + 1:]).group(0)
    return "            "


def make_default_arg(indent: str, is_multiline: bool, value: str) -> str:
    # NOTE: do NOT append inline `// comment` — a `//` swallows the trailing
    # comma we emit when joining args, breaking the ctor. Provenance lives in
    # the commit message and in the reference doc.
    if is_multiline:
        return f"\n{indent}{value}"
    return f" {value}"


# ---- Per-ctor transforms ----------------------------------------------------

def transform_guardianconfig(parts, indent, is_multiline, n):
    """Canonical order: db, queue, logFile, actions, perms, lookup, privacy,
    purge, storage, rollback, theme, language (12 args)."""
    if n == 11:
        rb = make_default_arg(indent, is_multiline, "GuardianConfig.Rollback.defaults()")
        return parts[:9] + [rb] + parts[9:]
    if n == 10:
        st = make_default_arg(indent, is_multiline, "GuardianConfig.Storage.defaults()")
        rb = make_default_arg(indent, is_multiline, "GuardianConfig.Rollback.defaults()")
        return parts[:8] + [st, rb] + parts[8:]
    if n == 9:
        st = make_default_arg(indent, is_multiline, "GuardianConfig.Storage.defaults()")
        rb = make_default_arg(indent, is_multiline, "GuardianConfig.Rollback.defaults()")
        lang = make_default_arg(indent, is_multiline, '"en_us"')
        return parts[:8] + [st, rb] + parts[8:] + [lang]
    return parts


def transform_database(parts, indent, is_multiline, n):
    """Canonical 7: type, file, jdbcUrl, user, password, migrationTarget, hikari."""
    if n == 5:
        return parts + [
            make_default_arg(indent, is_multiline, "null"),
            make_default_arg(indent, is_multiline, "GuardianConfig.Hikari.defaults()"),
        ]
    if n == 6:
        return parts + [make_default_arg(indent, is_multiline, "GuardianConfig.Hikari.defaults()")]
    return parts


def transform_logfile(parts, indent, is_multiline, n):
    """Canonical 5: enabled, directory, gzipRotated, retentionDays, forceSyncOnFlush."""
    if n == 4:
        return parts + [make_default_arg(indent, is_multiline, "true")]
    return parts


def transform_permissions(parts, indent, is_multiline, n):
    """Canonical 3: useLuckPerms, defaultOpLevel, perNodeOpLevels."""
    if n == 2:
        return parts + [make_default_arg(indent, is_multiline, "java.util.Map.of()")]
    return parts


ACTIONS_W5_LIST = [
    "true",   # logNaturalBreaks
    "true",   # logTreeGrowth
    "true",   # logMushroomGrowth
    "true",   # logVineGrowth
    "true",   # logSculkSpread
    "true",   # logPortals
    "false",  # logWaterFlow  (CP default off, expensive)
    "false",  # logLavaFlow   (CP default off, expensive)
    "true",   # logFireExtinguish
    "true",   # logCampfireStart
    "false",  # logHopperMetaFilter (opt-in)
    "true",   # logDuplicateSuppression
    "false",  # logCancelledChat (opt-in)
]


def transform_actions(parts, indent, is_multiline, n):
    if n == 18:
        extras = [make_default_arg(indent, is_multiline, v) for v in ACTIONS_W5_LIST]
        extras.append(make_default_arg(indent, is_multiline, "true"))  # mixinHotEvents
        return parts + extras
    if n == 31:
        return parts + [make_default_arg(indent, is_multiline, "true")]  # mixinHotEvents
    return parts


PATTERNS = [
    (re.compile(r"\bnew\s+GuardianConfig\s*\("), [9, 10, 11], transform_guardianconfig, "GuardianConfig"),
    (re.compile(r"\bnew\s+(?:GuardianConfig\.)?Database\s*\("), [5, 6], transform_database, "Database"),
    (re.compile(r"\bnew\s+(?:GuardianConfig\.)?LogFile\s*\("), [4], transform_logfile, "LogFile"),
    (re.compile(r"\bnew\s+(?:GuardianConfig\.)?Actions\s*\("), [18, 31], transform_actions, "Actions"),
    (re.compile(r"\bnew\s+(?:GuardianConfig\.)?Permissions\s*\("), [2], transform_permissions, "Permissions"),
]


# ---- Driver -----------------------------------------------------------------

def _iter_shim_sites(src: str):
    """Yield (pattern_name, line_no, arg_count) for every shim call in src."""
    for pat, arities, _xf, name in PATTERNS:
        for m in pat.finditer(src):
            op = m.end() - 1
            cp = find_matching_paren(src, op)
            if cp < 0:
                continue
            argstr = src[op + 1:cp]
            parts = split_top_level_args(argstr)
            if parts and not parts[-1].strip():
                parts = parts[:-1]
            n = len(parts) if any(p.strip() for p in parts) else 0
            if n in arities:
                line = src[:m.start()].count('\n') + 1
                yield name, line, n


def verify_file(path: str) -> int:
    with open(path, 'r', encoding='utf-8') as f:
        src = f.read()
    n = 0
    for name, line, arity in _iter_shim_sites(src):
        print(f"SHIM {path}:{line} {name}({arity}-arg)")
        n += 1
    return n


def transform_file(path: str) -> int:
    with open(path, 'r', encoding='utf-8') as f:
        src = f.read()

    total = 0
    for pat, arities, xf, _name in PATTERNS:
        while True:
            changed = False
            for m in list(pat.finditer(src)):
                op = m.end() - 1
                cp = find_matching_paren(src, op)
                if cp < 0:
                    continue
                argstr = src[op + 1:cp]
                parts = split_top_level_args(argstr)
                if parts and not parts[-1].strip():
                    parts = parts[:-1]
                n = len(parts) if any(p.strip() for p in parts) else 0
                if n not in arities:
                    continue
                indent = detect_indent(argstr, parts)
                is_multiline = '\n' in argstr
                new_parts = xf(parts, indent, is_multiline, n)
                if is_multiline:
                    new_arg = ','.join(new_parts)
                else:
                    new_arg = ', '.join(p.strip() for p in new_parts)
                src = src[:op + 1] + new_arg + src[cp:]
                total += 1
                changed = True
                # Byte offsets have shifted — restart the scan from scratch.
                break
            if not changed:
                break

    with open(path, 'w', encoding='utf-8') as f:
        f.write(src)
    return total


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--verify', action='store_true',
                    help='Report shim call sites without editing.')
    ap.add_argument('files', nargs='+')
    args = ap.parse_args()

    grand = 0
    if args.verify:
        for p in args.files:
            grand += verify_file(p)
        print(f"shim sites remaining: {grand}")
        sys.exit(0 if grand == 0 else 1)

    for p in args.files:
        c = transform_file(p)
        print(f"{c:3d} {p}")
        grand += c
    print(f"TOTAL: {grand}")


if __name__ == '__main__':
    main()
