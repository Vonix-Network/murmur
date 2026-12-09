#!/usr/bin/env python3
"""Diff what an addon jar references against what a dependency jar actually provides.

Answers exactly one question before you write a compat mixin: which members does
this addon call that the installed dependency version no longer has? Feeds the
"Missing-symbol variant" section of the skill; replaces guessing from a single
stack frame.

Usage
-----
  python apidiff.py <path-to-javap> <dependency.jar> <addon.jar> [prefix]

  prefix defaults to the dependency's root package (e.g. it.hurts.sskirillss.relics).

Output
------
  MISSING_METHODS=<n>   then one `owner.NAME(descriptor)` per line - these are real,
                        because a method is resolved by name AND descriptor against
                        the class and its supertypes.
  MISSING_FIELDS=<n>    informational only: field descriptor comparison is unreliable
                        across javap builds, so confirm each one with `javap -p` by
                        hand before believing it. A field that the class visibly
                        declares is a script artifact, not an incompatibility.

How it works: batches `javap -p -s` over every class of the dependency to build a
name+descriptor map (with superclass/interface chains), then batches
`javap -p -c` over the addon and greps every Methodref/Fieldref.
"""
import collections
import re
import subprocess
import sys
import zipfile

BATCH = 60


def classes_in(jar):
    with zipfile.ZipFile(jar) as zf:
        return [n[:-6].replace("/", ".") for n in zf.namelist() if n.endswith(".class")]


def javap(javap_path, args, names):
    out = []
    for i in range(0, len(names), BATCH):
        chunk = names[i:i + BATCH]
        proc = subprocess.run([javap_path] + args + chunk,
                              capture_output=True, text=True, errors="replace")
        out.append(proc.stdout)
    return "\n".join(out)


DECL = re.compile(r'^(?:public |final |abstract |sealed |non-sealed )*'
                  r'(?:class|interface|record) ([\w.$]+)(?: extends ([\w.$]+))?'
                  r'(?: implements ([\w.,\s$]+?))?(?: <.*>)? \{$')
METHOD = re.compile(r'^  (?:\S+ )*(\S+)\(([^)]*)\);\s*$')
FIELD = re.compile(r'^  (?:\S+ )*(\S+);\s*$')


def parse_surface(text):
    """class -> {super, ifaces, methods:{name}, fields:{name}} from `javap -p -s`."""
    surface = {}
    cur = None
    pending = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("Compiled from"):
            cur, pending = None, None
            continue
        decl = DECL.match(line.strip())
        if decl:
            cur = decl.group(1)
            ifaces = [x.strip() for x in (decl.group(3) or "").split(",") if x.strip()]
            surface.setdefault(cur, {"super": decl.group(2), "if": ifaces,
                                     "methods": set(), "fields": set()})
            continue
        if cur is None:
            continue
        stripped = line.strip()
        if stripped.startswith("descriptor:"):
            desc = stripped.split(":", 1)[1].strip()
            if pending:
                kind, name = pending
                surface[cur]["methods" if kind == "m" else "fields"].add((name, desc))
            pending = None
            continue
        m = METHOD.match(line)
        if m:
            pending = ("m", m.group(1))
            continue
        f = FIELD.match(line)
        if f:
            pending = ("f", f.group(1))
            continue
    return surface


REF = re.compile(r'// (Method|InterfaceMethod|Field) ([\w.$/]+)\.([\w$<>]+):([^ \n]+)')


def parse_refs(text):
    refs = collections.defaultdict(set)
    for line in text.splitlines():
        for m in REF.finditer(line):
            kind = "f" if m.group(1) == "Field" else "m"
            refs[m.group(2).replace("/", ".")].add((kind, m.group(3), m.group(4)))
    return refs


def has_member(surface, cls, kind, name, desc, depth=0, seen=None):
    seen = seen or set()
    if cls in seen or depth > 8:
        return False
    seen.add(cls)
    entry = surface.get(cls)
    if entry is None:
        return False
    bucket = entry["methods"] if kind == "m" else entry["fields"]
    if kind == "m":
        if (name, desc) in bucket:
            return True
    else:
        # name-only for fields: descriptor text differs between javap builds
        if any(n == name for n, _ in bucket):
            return True
    if entry["super"] and has_member(surface, entry["super"], kind, name, desc, depth + 1, seen):
        return True
    return any(has_member(surface, i, kind, name, desc, depth + 1, seen) for i in entry["if"])


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    javap_path, dep_jar, addon_jar = sys.argv[1:4]
    prefix = sys.argv[4] if len(sys.argv) > 4 else None

    dep_names = classes_in(dep_jar)
    surface = parse_surface(javap(javap_path, ["-p", "-s", "-classpath", dep_jar], dep_names))
    if prefix is None:
        tops = collections.Counter(n.split(".")[0] for n in dep_names)
        prefix = tops.most_common(1)[0][0]

    addon_names = classes_in(addon_jar)
    refs = parse_refs(javap(javap_path, ["-p", "-c", "-classpath", addon_jar], addon_names))

    missing_methods, missing_fields = set(), set()
    for owner, members in refs.items():
        if not owner.startswith(prefix):
            continue
        for kind, name, desc in members:
            if has_member(surface, owner, kind, name, desc):
                continue
            (missing_methods if kind == "m" else missing_fields).add((owner, name, desc))

    print("DEPENDENCY_CLASSES=%d ADDON_CLASSES=%d PREFIX=%s" % (len(surface), len(addon_names), prefix))
    print("MISSING_METHODS=%d" % len(missing_methods))
    for owner, name, desc in sorted(missing_methods):
        print("  %s.%s%s" % (owner, name, desc))
    print("MISSING_FIELDS=%d  (informational - confirm by hand with javap -p)" % len(missing_fields))
    for owner, name, desc in sorted(missing_fields):
        print("  %s.%s :: %s" % (owner, name, desc))


if __name__ == "__main__":
    main()
