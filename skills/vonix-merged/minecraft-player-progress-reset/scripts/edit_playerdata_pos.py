#!/usr/bin/env python3
"""Offline playerdata NBT position/dimension edit. Returns a drop-in <uuid>.dat.

Usage:
    edit_playerdata_pos.py <input.dat> [--pos X Y Z] [--dim minecraft:overworld]
                           [--spawn X Y Z] [--out-dir DIR]

Writes:
    <out-dir>/<uuid>.dat   edited, reproducible gzip header
    <out-dir>/original.dat untouched copy of the input
    <out-dir>/DIFF.txt     old -> new for every changed field, plus preservation list

Prints a verification report and exits non-zero if the edit is not clean.
"""
import argparse
import gzip
import hashlib
import io
import os
import shutil
import struct
import sys
import uuid as U

import nbtlib
from nbtlib.tag import Double, String, List as NList

PRESERVE = ['Health', 'foodLevel', 'XpLevel', 'XpTotal', 'SpawnX', 'SpawnY', 'SpawnZ',
            'SpawnDimension', 'DataVersion', 'playerGameType']


def sha256(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def decode_uuid(f):
    b = b''.join(struct.pack('>i', int(i)) for i in f['UUID'])
    return U.UUID(bytes=b)


def roundtrip_ok(path):
    """Pure re-serialize must reproduce the original uncompressed stream."""
    f = nbtlib.load(path)
    buf = io.BytesIO()
    f.write(buf, byteorder=f.byteorder)
    raw = buf.getvalue()
    orig = gzip.decompress(open(path, 'rb').read())
    if len(raw) != len(orig):
        return False, f'length mismatch {len(raw)} vs {len(orig)}'
    if raw == orig:
        return True, 'byte-identical'
    i = 0
    n = min(len(raw), len(orig))
    while i < n and raw[i] == orig[i]:
        i += 1
    return False, f'first divergence at byte {i} of {n}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input')
    ap.add_argument('--pos', nargs=3, type=float)
    ap.add_argument('--dim')
    ap.add_argument('--spawn', nargs=3, type=int)
    ap.add_argument('--out-dir', default='.')
    a = ap.parse_args()

    ok, detail = roundtrip_ok(a.input)
    print('round-trip:', detail)
    if not ok:
        print('FAIL: serializer is not transparent for this file; refusing to edit.', file=sys.stderr)
        return 2

    f = nbtlib.load(a.input)
    uid = decode_uuid(f)
    print('uuid:', uid, '| DataVersion:', f.get('DataVersion'), '| keys:', len(f.keys()))

    before = {k: str(f[k]) for k in f.keys()}

    if a.pos:
        f['Pos'] = NList[Double]([Double(float(v)) for v in a.pos])
    if a.dim:
        f['Dimension'] = String(a.dim)
    if a.pos and not a.dim:
        print('WARN: Pos changed without --dim. Dimensions are one unit;'
              ' the player may land at those coords in the wrong world.', file=sys.stderr)
    if a.spawn:
        f['SpawnX'], f['SpawnY'], f['SpawnZ'] = (nbtlib.Int(a.spawn[0]),
                                                nbtlib.Int(a.spawn[1]),
                                                nbtlib.Int(a.spawn[2]))

    os.makedirs(a.out_dir, exist_ok=True)
    orig_copy = os.path.join(a.out_dir, 'original.dat')
    if os.path.abspath(orig_copy) != os.path.abspath(a.input):
        shutil.copy2(a.input, orig_copy)

    out = os.path.join(a.out_dir, f'{uid}.dat')
    buf = io.BytesIO()
    f.write(buf, byteorder=f.byteorder)
    with open(out, 'wb') as fh:
        with gzip.GzipFile(filename='', fileobj=fh, mode='wb', mtime=0, compresslevel=9) as gz:
            gz.write(buf.getvalue())

    chk = nbtlib.load(out)
    diffs = [(k, before[k], str(chk[k])) for k in before if before[k] != str(chk[k])]
    added = set(chk.keys()) - set(before)
    dropped = set(before) - set(chk.keys())

    lines = [f'input  {a.input}  {os.path.getsize(a.input)}B  sha256={sha256(a.input)}',
             f'output {out}  {os.path.getsize(out)}B  sha256={sha256(out)}',
             f'uuid {uid}  keys {len(chk)}',
             f'changed fields: {len(diffs)}']
    for k, o, n in diffs:
        lines.append(f'  {k}:\n    old: {o[:120]}\n    new: {n[:120]}')
    lines.append('added tags: ' + (', '.join(sorted(added)) or 'none'))
    lines.append('dropped tags: ' + (', '.join(sorted(dropped)) or 'none'))
    lines.append('preserved:')
    for k in PRESERVE:
        lines.append(f'  {k} = {chk.get(k)}')
    lines.append(f'Inventory {len(chk["Inventory"])} items, EnderItems {len(chk["EnderItems"])} items')
    lines.append('siblings NOT touched: .dat_old, .cosarmor (refresh .dat_old before applying)')

    report = '\n'.join(lines)
    print(report)
    with open(os.path.join(a.out_dir, 'DIFF.txt'), 'w') as fh:
        fh.write(report + '\n')

    if added or dropped:
        print('FAIL: key set changed', file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
