#!/usr/bin/env python3
"""Build a headless Forge client launch command.

Usage: forge-client-cmd.py <instance> <forge_id> <vanilla_id> <cp_file> <out_sh>

Substitutes the version json's argument placeholders, drops the game jar from -cp (Forge's
BootstrapLauncher supplies the `minecraft` module itself), and appends `client` to -DignoreList so
the automatic `client` module from any split client jar is filtered out.
"""
import json
import os
import sys

BASE, FORGE_ID, VANILLA_ID, CP_FILE, OUT = sys.argv[1:6]

forge = json.load(open(os.path.join(BASE, "versions", FORGE_ID, FORGE_ID + ".json")))
libdir = os.path.join(BASE, "libraries")
natives = os.path.join(BASE, "natives")

subs = {
    "${library_directory}": libdir,
    "${classpath_separator}": os.pathsep,
    # ${version_name} feeds -DignoreList entry "${version_name}.jar"; use the VANILLA id so the
    # raw game jar is excluded from automatic module derivation.
    "${version_name}": VANILLA_ID,
    "${natives_directory}": natives,
    "${launcher_name}": "headless",
    "${launcher_version}": "1",
    "${classpath}": open(CP_FILE).read().strip(),
}


def sub(s):
    for k, v in subs.items():
        s = s.replace(k, v)
    return s


def flatten(args):
    out = []
    for a in args:
        if isinstance(a, str):
            out.append(sub(a))
        elif isinstance(a, dict):
            ok = True
            for r in a.get("rules", []):
                if r.get("action") == "allow":
                    osn = r.get("os", {}).get("name")
                    if osn and osn != "linux":
                        ok = False
            if ok and a.get("value"):
                v = a["value"]
                out.extend(sub(x) for x in (v if isinstance(v, list) else [v]))
    return out


jvm_args = flatten(forge.get("arguments", {}).get("jvm", []))
jvm_args = [a + ",client" if a.startswith("-DignoreList=") else a for a in jvm_args]

game_args = flatten(forge.get("arguments", {}).get("game", []))
# assetIndex is version specific: 1.18 for 1.18.2, 1.19 for 1.19.2
overrides = {
    "--username": "TestPlayer",
    "--version": FORGE_ID,
    "--gameDir": BASE,
    "--assetsDir": os.path.join(BASE, "assets"),
    "--assetIndex": "1.18",
    "--uuid": "00000000000000000000000000000001",
    "--accessToken": "0",
    "--userType": "legacy",
    "--versionType": "release",
}
final_game, skip = [], False
for a in game_args:
    if skip:
        skip = False
        continue
    if a in overrides:
        final_game += [a, overrides[a]]
        skip = True
    else:
        final_game.append(a)
for k, v in overrides.items():
    if k not in final_game:
        final_game += [k, v]

extra = [
    "--add-opens", "java.base/java.lang.invoke=ALL-UNNAMED",
    "--add-opens", "java.base/java.lang=ALL-UNNAMED",
    "--add-opens", "java.base/java.util=ALL-UNNAMED",
    "--add-opens", "java.base/java.nio=ALL-UNNAMED",
]

java = os.path.join(os.environ.get("JAVA_HOME", "/usr/lib/jvm/java-17-openjdk-amd64"), "bin", "java")
cmd = [java, "-Xmx2G",
       f"-Djava.library.path={natives}",
       f"-Dorg.lwjgl.librarypath={natives}",
       *extra, *jvm_args,
       "-cp", subs["${classpath}"],
       forge.get("mainClass"), *final_game]

with open(OUT, "w") as fh:
    fh.write("#!/bin/sh\n" + " ".join(json.dumps(x) for x in cmd) + " \"$@\"\n")
os.chmod(OUT, 0o755)
print(f"wrote {OUT} ({len(cmd)} argv)")
