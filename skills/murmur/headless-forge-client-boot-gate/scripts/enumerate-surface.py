#!/usr/bin/env python3
"""Enumerate what an abstract class truly requires a subclass to implement.

WHY: `javap -p Foo | grep abstract` shows only what Foo itself declares abstract. Everything
inherited from a superclass and every unsatisfied interface contract stays invisible, so the
required surface is under-counted and the compiler reveals the rest one error per build. This
parses class files directly -- no class loading, so no Minecraft/NeoForge runtime, no
classpath-of-2000-jars, no argv limits.

USAGE
    enumerate-surface.py <internal/class/Name> <jar-or-dir> [<jar-or-dir> ...]

EXAMPLE (ask what a direct subclass of a mod's entity base must implement):
    enumerate-surface.py net/magister/liberanimalium/chassis/FaunaBase \
        libs/faunaengine-1.3.jar client/mods-libraries.jar

OUTPUT: abstract methods still unimplemented, grouped by declaring type, with counts. Report the
result as boilerplate vs behaviour-decision when it feeds an estimate -- a behaviour-model factory
or a diet predicate is a design choice, not filler.
"""
import os
import struct
import sys
import zipfile

ACC_ABSTRACT = 0x0400
ACC_INTERFACE = 0x0200


class ClassFile:
    def __init__(self, data):
        self.d = data
        self.p = 0
        self._parse()

    def u1(self):
        v = self.d[self.p]
        self.p += 1
        return v

    def u2(self):
        v = struct.unpack(">H", self.d[self.p:self.p + 2])[0]
        self.p += 2
        return v

    def u4(self):
        v = struct.unpack(">I", self.d[self.p:self.p + 4])[0]
        self.p += 4
        return v

    def _parse(self):
        assert self.u4() == 0xCAFEBABE, "not a class file"
        self.u2(), self.u2()
        n = self.u2()
        self.cp = [None] * n
        i = 1
        while i < n:
            tag = self.u1()
            if tag == 1:
                ln = self.u2()
                self.cp[i] = self.d[self.p:self.p + ln].decode("utf8", "replace")
                self.p += ln
            elif tag in (7, 8, 16, 19, 20):
                self.cp[i] = ("ref", self.u2())
            elif tag == 15:
                self.u1()
                self.u2()
            elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
                self.p += 4
            elif tag in (5, 6):
                self.p += 8
                i += 1
            else:
                raise ValueError(f"cp tag {tag}")
            i += 1

        self.access = self.u2()
        self.this = self._cls(self.u2())
        sup = self.u2()
        self.super = self._cls(sup) if sup else None
        self.ifaces = [self._cls(self.u2()) for _ in range(self.u2())]

        for _ in range(self.u2()):          # fields
            self.u2(), self.u2(), self.u2()
            self._skip_attrs()

        self.methods = []
        for _ in range(self.u2()):
            acc = self.u2()
            name = self._utf(self.u2())
            desc = self._utf(self.u2())
            self._skip_attrs()
            self.methods.append((acc, name, desc))

    def _cls(self, idx):
        e = self.cp[idx]
        return self._utf(e[1]) if isinstance(e, tuple) else e

    def _utf(self, idx):
        e = self.cp[idx]
        return e if isinstance(e, str) else str(e)

    def _skip_attrs(self):
        for _ in range(self.u2()):
            self.u2()
            self.p += self.u4()


def build_index(paths):
    index = {}
    for p in paths:
        if os.path.isdir(p):
            for dp, _, fs in os.walk(p):
                for f in fs:
                    if f.endswith(".jar"):
                        _index_jar(os.path.join(dp, f), index)
        elif p.endswith(".jar"):
            _index_jar(p, index)
    return index


def _index_jar(path, index):
    try:
        z = zipfile.ZipFile(path)
    except Exception:
        return
    for n in z.namelist():
        if n.endswith(".class") and "$" not in n:
            index.setdefault(n[:-6], z)


def get(index, name):
    z = index.get(name)
    if z is None:
        return None
    try:
        return ClassFile(z.read(name + ".class"))
    except Exception:
        return None


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    target, paths = sys.argv[1], sys.argv[2:]
    index = build_index(paths)
    print(f"  indexed {len(index)} classes from {len(paths)} path(s)")

    required, concrete, seen, queue = {}, set(), set(), [target]
    while queue:
        name = queue.pop(0)
        if name in seen:
            continue
        seen.add(name)
        cf = get(index, name)
        if cf is None:
            continue
        for acc, mname, mdesc in cf.methods:
            if mname in ("<init>", "<clinit>"):
                continue
            sig = f"{mname}{mdesc}"
            (required.setdefault(sig, name) if acc & ACC_ABSTRACT else concrete.add(sig))
        if cf.super:
            queue.append(cf.super)
        queue.extend(cf.ifaces)

    missing = {s: o for s, o in required.items() if s not in concrete}
    print(f"  hierarchy walked: {len(seen)} types")
    print(f"  abstract reachable: {len(required)}   already satisfied: {len(required) - len(missing)}")
    print(f"\n  STILL REQUIRED for a direct subclass: {len(missing)}")

    by_owner = {}
    for sig, owner in missing.items():
        by_owner.setdefault(owner.split("/")[-1], []).append(sig)
    for owner in sorted(by_owner, key=lambda k: -len(by_owner[k])):
        print(f"\n  [{owner}]  {len(by_owner[owner])}")
        for s in sorted(by_owner[owner]):
            print(f"      {s}")


if __name__ == "__main__":
    main()
