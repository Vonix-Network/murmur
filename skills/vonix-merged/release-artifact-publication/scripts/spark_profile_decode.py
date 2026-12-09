#!/usr/bin/env python3
"""Decode a spark sampler profile straight from bytebin and decompose where tick time goes.

No spark web UI, no account. Give it a share key (the part after https://spark.lucko.me/)
and it fetches the raw protobuf, builds the generated modules once, and prints:

  1. headline stats (TPS, MSPT rolling averages, players, GC, cpu)
  2. top pool nodes by inclusive share
  3. per-mod attribution by *path* (catches work another mod runs inside your target)
  4. the subtree of any node you name with --node Class#method

Usage:
    python3 spark_profile_decode.py hhip3geFOY
    python3 spark_profile_decode.py KEY --node CuriosEventHandler#tick --depth 2
    python3 spark_profile_decode.py KEY --mods

First run needs `grpcio-tools` (pip install grpcio-tools) and network access to
raw.githubusercontent.com + bytebin.lucko.me. It caches the generated modules under
<tmp>/sparkproto so later runs are instant.

Why this exists: the naive walk is wrong in ways that cost real time.
  * ThreadNode.children is NOT a child list -- it is a flat POOL of StackTraceNode, and
    children_refs are INDICES into it. Recursing on .children raises AttributeError.
  * The same pool node is reachable from several parents (synthetic lambdas, shared
    frames). Build a first-parent map by DFS and treat it as representative.
  * percent = sum(node.times) / sum(root.times); `times` is one entry per time window.
"""

import argparse
import os
import sys
import tempfile
import urllib.request

BYTEBIN = "https://bytebin.lucko.me/{key}"
PROTO_BASE = ("https://raw.githubusercontent.com/lucko/spark/master/"
              "spark-common/src/main/proto/spark/")
PROTO_FILES = ("spark.proto", "spark_sampler.proto", "spark_heap.proto", "spark_ws.proto")


def ensure_modules():
    """Compile the spark protos once into a cache dir and return the module dir."""
    cache = os.path.join(tempfile.gettempdir(), "sparkproto")
    pkg = os.path.join(cache, "spark")
    if os.path.exists(os.path.join(cache, "spark_sampler_pb2.py")):
        return cache

    try:
        from grpc_tools import protoc  # noqa: F401
    except ImportError:
        sys.exit("need grpcio-tools: pip install grpcio-tools  (or run in a venv)")

    os.makedirs(pkg, exist_ok=True)
    protos = os.path.join(cache, "proto")
    os.makedirs(protos, exist_ok=True)
    for name in PROTO_FILES:
        dst = os.path.join(protos, name)
        if not os.path.exists(dst):
            with urllib.request.urlopen(PROTO_BASE + name) as r, open(dst, "wb") as f:
                f.write(r.read())

    from grpc_tools import protoc
    args = ["protoc", f"-I{protos}", f"--python_out={cache}"]
    args += [os.path.join(protos, n) for n in ("spark.proto", "spark_sampler.proto")]
    if protoc.main(args) != 0:
        sys.exit("protoc failed")
    return cache


def load(module_dir, key):
    sys.path.insert(0, module_dir)
    from spark import spark_sampler_pb2 as sp  # noqa: E402

    url = BYTEBIN.format(key=key)
    with urllib.request.urlopen(url) as r:
        raw = r.read()
    data = sp.SamplerData()
    data.ParseFromString(raw)
    return data


def build_index(data):
    """Return (pool, root_times, parent, kids) for the first thread."""
    thread = data.threads[0]
    pool = thread.children
    root = list(thread.times)
    total = sum(root)

    parent = {}

    def walk(idx, par):
        if idx in parent:
            return
        parent[idx] = par
        for ref in pool[idx].children_refs:
            walk(ref, idx)

    for ref in thread.children_refs:
        walk(ref, None)

    kids = {}
    for idx, par in parent.items():
        kids.setdefault(par, []).append(idx)
    return pool, root, total, parent, kids


def headline(data):
    md = data.metadata
    pm, ps, ss = md.platform_metadata, md.platform_statistics, md.system_statistics
    print(f"platform : {pm.name} {pm.version}  MC {pm.minecraft_version}  spark {pm.spark_version}")
    print(f"window   : {md.number_of_ticks} ticks, {len(data.time_windows)} window(s)")
    if pm.HasField("minecraft_version"):
        pass
    if ps.HasField("tps"):
        print(f"tps      : {ps.tps.last1m:.2f} / {ps.tps.last5m:.2f} / {ps.tps.last15m:.2f}")
    if ps.HasField("mspt"):
        m = ps.mspt.last5m
        print(f"mspt 5m  : median {m.median:.2f}  p95 {m.percentile95:.2f}  max {m.max:.2f}")
    if ps.HasField("player_count"):
        print(f"players  : {ps.player_count}")
    if ss.HasField("cpu"):
        print(f"cpu      : proc {ss.cpu.process_usage.last1m:.2f}  "
              f"sys {ss.cpu.system_usage.last1m:.2f}  threads {ss.cpu.threads}  "
              f"{ss.cpu.model_name}")
    for name, gc in ss.gc.items():
        print(f"gc       : {name}: total {gc.total}")


def top_nodes(pool, root, total, limit):
    print(f"\n-- top {limit} pool nodes (inclusive %) --")
    rows = []
    for i, n in enumerate(pool):
        pct = sum(n.times) / total * 100 if total else 0.0
        win = [round(n.times[k] / root[k] * 100, 2) if root[k] else 0.0
               for k in range(len(root))]
        rows.append((pct, win, n.class_name, n.method_name))
    rows.sort(reverse=True)
    for pct, win, cls, meth in rows[:limit]:
        print(f"{pct:7.2f}%  win={win}  {cls}#{meth}")


SKIP_PREFIXES = (
    "java.", "javax.", "jdk.", "sun.", "net.minecraft.", "net.minecraftforge.",
    "com.mojang.", "org.spongepowered.", "io.netty.", "org.apache.", "it.unimi.",
    "com.google.", "org.slf4j.", "org.joml.", "org.lwjgl.", "oshi.", "net.kyori.",
    "org.jetbrains.", "kotlin.", "com.ibm.", "net.objecthunter.", "org.objectweb.",
    "org.openjdk.", "com.electronwill.", "gnu.trove", "com.sun.", "native",
)


def mod_of(cls):
    if not cls or cls.startswith(SKIP_PREFIXES) or "." not in cls:
        return None
    return ".".join(cls.split(".")[:2])


def mod_view(pool, root, total, parent, kids, limit):
    """Attribute SELF time to every mod on the call path.

    This is the view that exposes 'another mod's code running inside my target': a target
    mod's handler can carry 10% while owning only 1% of its own code.
    """
    agg = {}

    def self_time(idx):
        own = sum(pool[idx].times)
        child = sum(sum(pool[c].times) for c in kids.get(idx, []))
        return max(own - child, 0.0)

    def walk(idx, on_path):
        mod = mod_of(pool[idx].class_name)
        path = on_path | {mod} if mod else on_path
        st = self_time(idx)
        if st > 0:
            for m in path:
                agg[m] = agg.get(m, 0.0) + st
        for c in kids.get(idx, []):
            walk(c, path)

    for i in range(len(pool)):
        if parent.get(i) is None:
            walk(i, frozenset())

    print(f"\n-- per-mod SELF time along the path (top {limit}) --")
    for name, val in sorted(agg.items(), key=lambda kv: -kv[1])[:limit]:
        print(f"{val / total * 100 if total else 0:7.2f}%  {name}")


def show_node(pool, root, total, kids, spec, depth):
    cls_want, _, meth_want = spec.partition("#")

    def matches(n):
        if meth_want and n.method_name != meth_want:
            return False
        return cls_want in n.class_name

    hits = [i for i, n in enumerate(pool) if matches(n)]
    if not hits:
        print(f"\n!! no node matching {spec}")
        return
    hits.sort(key=lambda i: -sum(pool[i].times))
    for root_idx in hits[:3]:
        pct = sum(pool[root_idx].times) / total * 100 if total else 0.0
        print(f"\n-- {spec}  incl {pct:.2f}% --")

        def rec(i, d):
            for c in sorted(kids.get(i, []), key=lambda x: -sum(pool[x].times)):
                cp = sum(pool[c].times) / total * 100 if total else 0.0
                if cp < 0.03:
                    continue
                n = pool[c]
                print("  " * (d + 1) + f"{cp:6.3f}%  {n.class_name}#{n.method_name}")
                if d + 1 < depth:
                    rec(c, d + 1)

        rec(root_idx, 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key", help="spark share key, e.g. hhip3geFOY")
    ap.add_argument("--node", action="append", default=[],
                    metavar="Class#method", help="dump this node's subtree (repeatable)")
    ap.add_argument("--depth", type=int, default=2, help="subtree depth for --node (default 2)")
    ap.add_argument("--mods", action="store_true", help="include the per-mod self-time view")
    ap.add_argument("--top", type=int, default=25, help="rows in the top-nodes list")
    args = ap.parse_args()

    data = load(ensure_modules(), args.key)
    headline(data)
    pool, root, total, parent, kids = build_index(data)
    top_nodes(pool, root, total, args.top)
    if args.mods:
        mod_view(pool, root, total, parent, kids, args.top)
    for spec in args.node:
        show_node(pool, root, total, kids, spec, args.depth)


if __name__ == "__main__":
    main()
