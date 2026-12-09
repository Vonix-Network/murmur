#!/usr/bin/env python3
"""Read-only entity scanner for a Minecraft world save.

Answers "what entities are in this save, where, and how old" without touching
the world. Stdlib only. Designed for modded saves where a mob is piling up.

Usage:
    python3 entity_scan.py /path/to/world [entity_id ...]

Examples:
    python3 entity_scan.py ./world
    python3 entity_scan.py ./world iceandfire:lightning_dragon iceandfire:dragon_egg

Optional args are entity ids to sample in detail. With no args every id is
tallied. Reads <world>/entities/r.*.mca. Never writes.

IMPORTANT: run against a FIXTURE first (scripts/mca_fixture.py). A zero from this
script is indistinguishable from a parser bug until a synthetic save with known
contents has been recovered exactly.
"""

import gzip
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG = 0, 1, 2, 3, 4
TAG_FLOAT, TAG_DOUBLE, TAG_BYTE_ARRAY = 5, 6, 7
TAG_STRING, TAG_LIST, TAG_COMPOUND = 8, 9, 10
TAG_INT_ARRAY, TAG_LONG_ARRAY = 11, 12


class Reader:
    """Bounded NBT reader. Never reads past the decompressed payload."""

    def __init__(self, data):
        self.b = data
        self.i = 0
        self.n = len(data)

    def _take(self, k):
        if self.i + k > self.n:
            raise ValueError('truncated NBT at %d (len %d)' % (self.i, self.n))

    def u1(self):
        self._take(1)
        v = self.b[self.i]
        self.i += 1
        return v

    def _int(self, fmt, k):
        self._take(k)
        v = struct.unpack_from(fmt, self.b, self.i)[0]
        self.i += k
        return v

    def i1(self):
        return self._int('>b', 1)

    def i2(self):
        return self._int('>h', 2)

    def u2(self):
        return self._int('>H', 2)

    def i4(self):
        return self._int('>i', 4)

    def i8(self):
        return self._int('>q', 8)

    def f4(self):
        return self._int('>f', 4)

    def f8(self):
        return self._int('>d', 8)

    def string(self):
        n = self.u2()
        self._take(n)
        v = self.b[self.i:self.i + n].decode('utf-8', 'replace')
        self.i += n
        return v

    def payload(self, t):
        if t == TAG_BYTE:
            return self.i1()
        if t == TAG_SHORT:
            return self.i2()
        if t == TAG_INT:
            return self.i4()
        if t == TAG_LONG:
            return self.i8()
        if t == TAG_FLOAT:
            return self.f4()
        if t == TAG_DOUBLE:
            return self.f8()
        if t == TAG_BYTE_ARRAY:
            n = self.i4()
            self._take(n)
            v = self.b[self.i:self.i + n]
            self.i += n
            return v
        if t == TAG_STRING:
            return self.string()
        if t == TAG_LIST:
            et = self.u1()
            n = self.i4()
            if et == TAG_END:
                return []
            return [self.payload(et) for _ in range(n)]
        if t == TAG_COMPOUND:
            out = {}
            while True:
                tt = self.u1()
                if tt == TAG_END:
                    return out
                name = self.string()
                out[name] = self.payload(tt)
        if t == TAG_INT_ARRAY:
            n = self.i4()
            return [self.i4() for _ in range(n)]
        if t == TAG_LONG_ARRAY:
            n = self.i4()
            return [self.i8() for _ in range(n)]
        raise ValueError('unknown tag %d at %d' % (t, self.i))


def parse_nbt(data):
    r = Reader(data)
    t = r.u1()
    if t != TAG_COMPOUND:
        raise ValueError('root tag is %d, expected compound' % t)
    r.string()
    return r.payload(TAG_COMPOUND)


def iter_chunks(path):
    """Yield (chunk_x, chunk_z, nbt_or_None) for each present chunk.

    None means the chunk was present but failed to parse; the caller must count
    those rather than skip them, because a silent skip turns a parser bug into a
    confident 'no entities in this save'.
    """
    raw = path.read_bytes()
    if len(raw) < 8192:
        return
    for idx in range(1024):
        off = struct.unpack_from('>I', raw, idx * 4)[0]
        sector, count = off >> 8, off & 0xFF
        if sector == 0 or count == 0:
            continue
        start = sector * 4096
        if start + 5 > len(raw):
            continue
        length = struct.unpack_from('>I', raw, start)[0]
        comp = raw[start + 4]
        # Exact payload slice: the length field counts the compression byte.
        body = raw[start + 5:start + 4 + length]
        try:
            if comp == 1:
                plain = gzip.decompress(body)
            elif comp == 2:
                plain = zlib.decompress(body)
            elif comp == 3:
                plain = body
            else:
                continue
        except Exception:
            yield idx % 32, idx // 32, None
            continue
        try:
            yield idx % 32, idx // 32, parse_nbt(plain)
        except Exception:
            yield idx % 32, idx // 32, None


def walk_entities(node, out):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == 'Entities' and isinstance(v, list):
                out.extend(e for e in v if isinstance(e, dict))
            else:
                walk_entities(v, out)
    elif isinstance(node, list):
        for v in node:
            walk_entities(v, out)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    world = Path(sys.argv[1])
    focus = sys.argv[2:]
    entdir = world / 'entities'
    if not entdir.is_dir():
        print('ERROR: %s has no entities/ directory' % world, file=sys.stderr)
        return 2

    totals = Counter()
    per_region = defaultdict(Counter)
    unreadable = 0
    samples = defaultdict(list)

    for region in sorted(entdir.glob('r.*.mca')):
        if region.stat().st_size == 0:
            continue
        for cx, cz, nbt in iter_chunks(region):
            if nbt is None:
                unreadable += 1
                continue
            ents = []
            walk_entities(nbt, ents)
            for e in ents:
                eid = e.get('id')
                if not isinstance(eid, str):
                    continue
                totals[eid] += 1
                per_region[region.name][eid] += 1
                if eid in focus and len(samples[eid]) < 6:
                    samples[eid].append({'region': region.name,
                                         'chunk': (cx, cz),
                                         'keys': sorted(k for k in e)})

    print('=== unreadable chunks: %d ===' % unreadable)
    if unreadable:
        print('    (non-zero means parsing failed somewhere; fix that before')
        print('     trusting any count below)')

    print()
    print('=== entity totals ===')
    for eid, n in totals.most_common(40):
        print('%8d  %s' % (n, eid))
    if not totals:
        print('(none)  <-- if the fixture also reports none, the parser is wrong')

    print()
    print('=== by region file ===')
    for reg, c in sorted(per_region.items()):
        print(reg)
        for eid, n in c.most_common():
            print('   %8d  %s' % (n, eid))

    for eid in focus:
        print()
        print('=== %s ===' % eid)
        print('count: %d' % totals.get(eid, 0))
        for s in samples[eid]:
            print('  ', s)

    return 0


if __name__ == '__main__':
    sys.exit(main())
