#!/usr/bin/env python3
"""Enumerate a class's TRUE abstract surface from BYTECODE — no class loading.

Why this exists: sizing a subclass surface by grepping `javap <Base> | grep abstract`
reports only methods the base class ITSELF declares abstract. Everything inherited
from superclasses (Animal, AgeableMob, TamableAnimal) and every unsatisfied interface
contract is invisible. The compiler then reveals those one error at a time, which is
useless for scoping a build — you plan for 3 methods and discover 6.

Loading the class with reflection instead pulls in the whole Minecraft/NeoForge/mod
runtime and dies on transitive deps (`NoClassDefFoundError: com/mojang/brigadier/Message`,
`cpw/mods/modlauncher/api/...`, `it/unimi/dsi/fastutil/...`). Parsing the class files
directly needs none of that.

Usage:
    python3 enumerate-surface.py <internal/class/Name> <jar> [<jar> ...]

    python3 enumerate-surface.py net/magister/liberanimalium/chassis/FaunaBase \
        mods/faunaengine-1.3+1.21.1-neoforge.jar \
        ~/.gradle/caches/.../neoforge-21.1.267.jar

The second jar supplies the vanilla classes (grab the ModDevGradle artifact under
`build/moddev/artifacts/<loader>.jar`, or the -client/-universal jar).

Output: the hierarchy walked, how many abstract methods are already satisfied, and the
exact list a direct subclass must implement, grouped by declaring type.
"""
import struct
import sys
import zipfile

ACC_ABSTRACT = 0x0400
ACC_INTERFACE = 0x0200


class ClassFile:
    def __init__(self, data):
        self.data = data
        self.pos = 0
        self.parse()

    def u1(self):
        v = self.data[self.pos]
        self.pos += 1
        return v

    def u2(self):
        v = struct.unpack(">H", self.data[self.pos:self.pos + 2])[0]
        self.pos += 2
        return v

    def u4(self):
        v = struct.unpack(">I", self.data[self.pos:self.pos + 4])[0]
        self.pos += 4
        return v

    def parse(self):
        assert self.u4() == 0xCAFEBABE
        self.u2()
        self.u2()
        cpcount = self.u2()
        self.cp = [None] * cpcount
        i = 1
        while i < cpcount:
            tag = self.u1()
            if tag == 1:
                n = self.u2()
                self.cp[i] = self.data[self.pos:self.pos + n].decode("utf8", "replace")
                self.pos += n
            elif tag in (7, 8, 16, 19, 20):
                self.cp[i] = ("ref", self.u2())
            elif tag == 15:
                self.u1()
                self.u2()
            elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
                self.pos += 4
            elif tag in (5, 6):
                self.pos += 8
                i += 1
            else:
                raise ValueError(f"constant-pool tag {tag}")
            i += 1

        self.access = self.u2()
        self.this = self.cls(self.u2())
        sup = self.u2()
        self.super = self.cls(sup) if sup else None
        self.interfaces = [self.cls(self.u2()) for _ in range(self.u2())]

        for _ in range(self.u2()):
            self.u2(); self.u2(); self.u2()
            self.skip_attributes()

        self.methods = []
        for _ in range(self.u2()):
            acc = self.u2()
            name = self.utf(self.u2())
            desc = self.utf(self.u2())
            self.skip_attributes()
            self.methods.append((acc, name, desc))

    def cls(self, idx):
        e = self.cp[idx]
        return self.utf(e[1]) if isinstance(e, tuple) else e

    def utf(self, idx):
        e = self.cp[idx]
        return e if isinstance(e, str) else str(e)

    def skip_attributes(self):
        for _ in range(self.u2()):
            self.u2()
            self.pos += self.u4()


def build_index(jars):
    index = {}
    for j in jars:
        try:
            z = zipfile.ZipFile(j)
        except Exception:
            continue
        for n in z.namelist():
            if n.endswith(".class") and "$" not in n:
                index.setdefault(n[:-6], z)
    return index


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
        print(__doc__)
        return 1
    target = sys.argv[1]
    index = build_index(sys.argv[2:])
    print(f"  indexed {len(index)} classes")

    required, concrete, visited, chain = {}, set(), set(), []
    queue = [target]
    while queue:
        name = queue.pop(0)
        if name in visited:
            continue
        visited.add(name)
        cf = get(index, name)
        if cf is None:
            continue
        if name != target:
            kind = "interface" if cf.access & ACC_INTERFACE else "class"
            chain.append(f"{name} ({kind})")
        for acc, mname, mdesc in cf.methods:
            if mname in ("<init>", "<clinit>"):
                continue
            sig = f"{mname}{mdesc}"
            if acc & ACC_ABSTRACT:
                required.setdefault(sig, name)
            else:
                concrete.add(sig)
        if cf.super:
            queue.append(cf.super)
        queue.extend(cf.interfaces)

    print(f"\n  hierarchy walked: {len(visited)} types")
    for c in chain:
        print(f"    - {c}")

    missing = {s: o for s, o in required.items() if s not in concrete}
    print(f"\n  abstract methods reachable   : {len(required)}")
    print(f"  satisfied by concrete impl   : {len(required) - len(missing)}")
    print(f"\n  STILL REQUIRED: {len(missing)}")

    by_owner = {}
    for sig, owner in missing.items():
        by_owner.setdefault(owner, []).append(sig)
    for owner in sorted(by_owner, key=lambda o: -len(by_owner[o])):
        print(f"\n  [{owner.split('/')[-1]}]  {len(by_owner[owner])}")
        for s in sorted(by_owner[owner]):
            print(f"      {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
