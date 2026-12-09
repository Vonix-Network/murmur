#!/usr/bin/env python3
"""Generate a synthetic entities/*.mca containing known entities.

The negative control for entity_scan.py. A save scanner that reports zero is
indistinguishable from "the save really has none" until this proves the scanner
can recover a known non-zero count. Run this, run the scanner on it, and require
the counts to match the printed expectation exactly.

Usage:
    python3 mca_fixture.py /tmp/fixture_world
    python3 entity_scan.py /tmp/fixture_world

NBT encoding rules this gets right (each one has cost real time to rediscover):
  * a NAMED tag     = tag_id + name(len+bytes) + payload
  * a LIST ELEMENT  = payload only  (no tag id, no name)
  * a list header   = element_tag_id + int32 length
  * a compound ends with TAG_END (0x00)
  * root           = 0x0A + name + fields + 0x00
Getting the element form wrong yields bytes no parser can read, and the scanner
then gets blamed for the fixture's bug.

Region layout: 4096-byte location table (offset<<8 | sector_count per chunk),
4096-byte timestamp table, then sector-aligned blobs of
uint32 length + uint8 compression (1=gzip, 2=zlib, 3=none) + payload.
"""

import struct
import sys
import zlib
from pathlib import Path


def s(v):
    b = v.encode('utf-8')
    return struct.pack('>H', len(b)) + b


def named(tag_id, name, payload):
    return bytes([tag_id]) + s(name) + payload


def p_int(v):
    return struct.pack('>i', v)


def p_byte(v):
    return struct.pack('>b', v)


def p_string(v):
    return s(v)


def p_list(elem_tag, elems):
    out = bytes([elem_tag]) + struct.pack('>i', len(elems))
    for e in elems:
        out += e
    return out


def p_compound(fields):
    return b''.join(fields) + bytes([0])


def entity(entity_id, extra=None):
    fields = [named(8, 'id', p_string(entity_id))]
    fields.extend(extra or [])
    return p_compound(fields)


def build(out_dir):
    ent = Path(out_dir) / 'entities'
    ent.mkdir(parents=True, exist_ok=True)

    # Known contents: 3 dragons (2 without a home marker, 1 with), 1 egg entity.
    elems = [
        entity('iceandfire:lightning_dragon',
               [named(3, 'AgeTicks', p_int(1800000)),
                named(3, 'Age', p_int(0)),
                named(1, 'HasHomePosition', p_byte(0))]),
        entity('iceandfire:lightning_dragon',
               [named(3, 'AgeTicks', p_int(600000)),
                named(3, 'Age', p_int(0)),
                named(1, 'HasHomePosition', p_byte(0))]),
        entity('iceandfire:lightning_dragon',
               [named(3, 'AgeTicks', p_int(1200000)),
                named(3, 'Age', p_int(0)),
                named(1, 'HasHomePosition', p_byte(1))]),
        entity('iceandfire:dragon_egg',
               [named(3, 'DragonAge', p_int(100))]),
    ]

    root = p_compound([named(9, 'Entities', p_list(10, elems))])
    chunk_nbt = bytes([10]) + s('') + root

    payload = zlib.compress(chunk_nbt)
    length = len(payload) + 1
    block = struct.pack('>I', length) + bytes([2]) + payload
    sectors = (len(block) + 4095) // 4096
    block += b'\x00' * (sectors * 4096 - len(block))

    header = struct.pack('>I', (2 << 8) | sectors)
    header += b'\x00' * (4096 - len(header))
    (ent / 'r.0.0.mca').write_bytes(header + b'\x00' * 4096 + block)

    print('wrote %s' % (ent / 'r.0.0.mca'))
    print('EXPECT from entity_scan.py:')
    print('  iceandfire:lightning_dragon = 3   (HasHomePosition true=1 false=2)')
    print('  iceandfire:dragon_egg       = 1')
    print('  unreadable chunks           = 0')


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    build(sys.argv[1])
    return 0


if __name__ == '__main__':
    sys.exit(main())
