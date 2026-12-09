#!/usr/bin/env python3
"""Sweep the 8 cells' GuardianCommands.java to fix non-canonical sub-record ctors.

CURRENT WAVE: AA1 (v1.3.4)
  - LogFile(4 → 5): appends `, lf.forceSyncOnFlush()`
  - Actions(18 → 32): appends 13 W1 fields + mixinHotEvents via `a.<getter>()`

For a FUTURE widening wave:
  1. Update RECORD_CANONICAL entries in count_ctor_args.py first (as documentation).
  2. Copy this script to a wave-specific name (e.g. fix_cell_ctors_bb1.py).
  3. Update TAILS + the `if args == <pre-widening>` guards to the new pre/post arity.
  4. Run against a git worktree, then run count_ctor_args.py to verify zero
     non-canonical/legacy sites remain under mc-*/*/common/GuardianCommands.java.

Usage:
    python3 fix_cell_ctors.py /path/to/worktree-root

Only touches files under a `common` directory named `GuardianCommands.java`.
Other files (Guardian.java, ConfigLoader.java, MigrateDbCommand.java, tests) are
intentionally NOT touched — see references/vg-1.3.4-aa1-subrecord-canonical.md
for the scope rationale.
"""
import os
import sys

# Trailing fields to inject into 18-arg Actions calls to bring them to 32-arg.
ACTIONS_W1_TAIL = (
    ", a.logNaturalBreaks(), a.logTreeGrowth(), a.logMushroomGrowth(), "
    "a.logVineGrowth(), a.logSculkSpread(), a.logPortals(), "
    "a.logWaterFlow(), a.logLavaFlow(), a.logFireExtinguish(), "
    "a.logCampfireStart(), a.logHopperMetaFilter(), a.logDuplicateSuppression(), "
    "a.logCancelledChat(), a.mixinHotEvents()"
)

# Trailing field to inject into 4-arg LogFile calls to bring them to 5-arg.
LOGFILE_TAIL = ", lf.forceSyncOnFlush()"


def inject_into_arity(src, marker, tail, target_arity):
    """Find every `new GuardianConfig.<X>(` matching marker, count args, and if the
    site's arg count equals target_arity, inject `tail` immediately before the
    matching close paren. Returns (new_src, injections).
    """
    out = []
    idx = 0
    injections = 0
    m_start = 0
    while True:
        pos = src.find(marker, m_start)
        if pos < 0:
            break
        out.append(src[idx:pos + len(marker)])
        # Count args + find close paren of THIS ctor call
        i = pos + len(marker)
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
        args = commas + 1 if src[pos + len(marker):i].strip() else 0
        body = src[pos + len(marker):i]
        out.append(body)
        if args == target_arity:
            out.append(tail)
            injections += 1
        out.append(')')
        idx = i + 1
        m_start = i + 1
    out.append(src[idx:])
    return ''.join(out), injections


def fix_file(path):
    with open(path) as f:
        src = f.read()
    orig = src
    src, actions_fixed = inject_into_arity(
        src, 'new GuardianConfig.Actions(', ACTIONS_W1_TAIL, target_arity=18)
    src, logfile_fixed = inject_into_arity(
        src, 'new GuardianConfig.LogFile(', LOGFILE_TAIL, target_arity=4)
    if src != orig:
        with open(path, 'w') as f:
            f.write(src)
    return logfile_fixed, actions_fixed


def main():
    if len(sys.argv) < 2:
        print('usage: fix_cell_ctors.py <worktree-root>', file=sys.stderr)
        sys.exit(2)
    root = sys.argv[1]
    total_lf, total_act, total_files = 0, 0, 0
    for dp, dns, fns in os.walk(root):
        if 'common' not in dp.split(os.sep):
            continue
        for fn in fns:
            if fn != 'GuardianCommands.java':
                continue
            fp = os.path.join(dp, fn)
            lf, act = fix_file(fp)
            print(f'{fp}\tLogFile={lf}\tActions={act}')
            total_lf += lf
            total_act += act
            total_files += 1
    print(f'---\nfiles touched: {total_files}')
    print(f'total LogFile fixes: {total_lf}')
    print(f'total Actions fixes: {total_act}')
    # AA1 expected: 8 cells × (1 LogFile + 14 Actions) = 8 LogFile + 112 Actions.
    # If your total_files != 8, you're pointing at the wrong root or a cell is
    # missing GuardianCommands.java. If Actions != 112, either a cell has already
    # been fixed, or the case-arm count has changed since AA1.


if __name__ == '__main__':
    main()
