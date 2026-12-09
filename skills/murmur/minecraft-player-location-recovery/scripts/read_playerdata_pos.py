#!/usr/bin/env python3
"""Read location fields from a playerdata `.dat` (attached file or downloaded copy).

Read-only: opens the file, prints fields, never writes. For editing use
`minecraft-player-progress-reset` -> scripts/edit_playerdata_pos.py.

Usage:
    read_playerdata_pos.py <file.dat> [--json]

Handles gzip NBT (playerdata), and reports the player UUID decoded from the
IntArray form Minecraft actually stores.
"""
import argparse
import gzip
import json
import struct
import sys
import uuid as U

try:
    import nbtlib
except ImportError:
    raise SystemExit('BLOCKED: nbtlib not installed for this interpreter')


def load(path):
    with open(path, 'rb') as fh:
        head = fh.read(2)
    if head == b'\x1f\x8b':
        with gzip.open(path, 'rb') as fh:
            raw = fh.read()
        import io
        buf = io.BytesIO(raw)
        return nbtlib.File.parse(buf)
    return nbtlib.load(path)


def decode_uuid(f):
    arr = f.get('UUID')
    if arr is None or len(arr) != 4:
        return None
    b = b''.join(struct.pack('>i', int(i)) for i in arr)
    return U.UUID(bytes=b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    f = load(a.file)
    uid = decode_uuid(f)
    ldl = f.get('LastDeathLocation')

    out = {
        'file': a.file,
        'uuid': str(uid) if uid else None,
        'data_version': int(f['DataVersion']) if 'DataVersion' in f else None,
        'dimension': str(f['Dimension']) if 'Dimension' in f else None,
        'pos': [float(v) for v in f['Pos']] if 'Pos' in f else None,
        'rotation': [float(v) for v in f['Rotation']] if 'Rotation' in f else None,
        'on_ground': int(f['OnGround']) if 'OnGround' in f else None,
        'health': float(f['Health']) if 'Health' in f else None,
        'xp_level': int(f['XpLevel']) if 'XpLevel' in f else None,
        'food_level': int(f['foodLevel']) if 'foodLevel' in f else None,
        'spawn': {
            'x': int(f['SpawnX']) if 'SpawnX' in f else None,
            'y': int(f['SpawnY']) if 'SpawnY' in f else None,
            'z': int(f['SpawnZ']) if 'SpawnZ' in f else None,
            'dimension': str(f['SpawnDimension']) if 'SpawnDimension' in f else None,
        },
        'last_death': None,
        'inventory_items': len(f['Inventory']) if 'Inventory' in f else None,
    }
    if ldl:
        out['last_death'] = {
            'pos': [int(v) for v in ldl['pos']],
            'dimension': str(ldl['dimension']),
        }

    if a.json:
        print(json.dumps(out, indent=1))
    else:
        print(f"file      {a.file}")
        print(f"uuid      {out['uuid']}   DataVersion {out['data_version']}")
        print(f"dimension {out['dimension']}")
        print(f"pos       {out['pos']}")
        print(f"rotation  {out['rotation']}   on_ground {out['on_ground']}")
        print(f"spawn     {out['spawn']}")
        print(f"last death {out['last_death']}")
        print(f"health {out['health']}  xp {out['xp_level']}  food {out['food_level']}  "
              f"inventory {out['inventory_items']} items")
    return 0


if __name__ == '__main__':
    sys.exit(main())
