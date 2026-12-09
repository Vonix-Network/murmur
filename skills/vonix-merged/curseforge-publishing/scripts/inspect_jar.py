#!/usr/bin/env python3
"""Inspect a Minecraft mod jar and extract everything the CurseForge MCP needs.

Usage:
    inspect_jar.py <path-to-jar>

Outputs JSON:
  {
    "path", "size_bytes", "sha256",
    "loader": "forge|neoforge|fabric|quilt|unknown",
    "mod_id", "version", "display_name",
    "mc_dependency": "<raw dep string or null>",
    "java_class_major": 65,
    "java_version_label": "Java 21",
    "has_client_assets": true,
    "has_server_only_markers": false,
    "warnings": [...]
  }

Use this as step 1 of the publish workflow. Compare every field to the upload
metadata you're about to send before calling upload_project_file.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

CLASS_MAJOR_TO_JAVA = {
    52: "Java 8",
    53: "Java 9",
    54: "Java 10",
    55: "Java 11",
    56: "Java 12",
    57: "Java 13",
    58: "Java 14",
    59: "Java 15",
    60: "Java 16",
    61: "Java 17",
    62: "Java 18",
    63: "Java 19",
    64: "Java 20",
    65: "Java 21",
    66: "Java 22",
    67: "Java 23",
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_member(zf: zipfile.ZipFile, name: str) -> str | None:
    try:
        return zf.read(name).decode("utf-8", errors="replace")
    except KeyError:
        return None


def _parse_mods_toml(text: str) -> dict:
    """Cheap TOML extraction targeted at Forge/NeoForge mods.toml shape."""
    out: dict = {}
    mod_id = re.search(r'modId\s*=\s*"([^"]+)"', text)
    version = re.search(r'version\s*=\s*"([^"]+)"', text)
    display = re.search(r'displayName\s*=\s*"([^"]+)"', text)
    loader_version = re.search(r'loaderVersion\s*=\s*"([^"]+)"', text)
    if mod_id:
        out["mod_id"] = mod_id.group(1)
    if version:
        out["version"] = version.group(1)
    if display:
        out["display_name"] = display.group(1)
    if loader_version:
        out["loader_version_range"] = loader_version.group(1)
    # MC dep range: walk [[dependencies.<modid>]] blocks for modId="minecraft"
    blocks = re.split(r'\[\[dependencies\.[^\]]+\]\]', text)
    for blk in blocks:
        if 'modId="minecraft"' in blk.replace(" ", "") or 'modId = "minecraft"' in blk:
            ver = re.search(r'versionRange\s*=\s*"([^"]+)"', blk)
            if ver:
                out["mc_dependency"] = ver.group(1)
                break
    return out


def _parse_fabric_json(text: str) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {}
    out: dict = {}
    if "id" in data:
        out["mod_id"] = data["id"]
    if "version" in data:
        out["version"] = data["version"]
    if "name" in data:
        out["display_name"] = data["name"]
    depends = data.get("depends", {}) or {}
    if "minecraft" in depends:
        out["mc_dependency"] = str(depends["minecraft"])
    if "fabricloader" in depends:
        out["loader_version_range"] = str(depends["fabricloader"])
    return out


def _read_class_major(zf: zipfile.ZipFile) -> int | None:
    for name in zf.namelist():
        if name.endswith(".class") and not name.startswith("META-INF/"):
            try:
                raw = zf.read(name)
            except Exception:
                continue
            if len(raw) >= 8 and raw[:4] == b"\xca\xfe\xba\xbe":
                # bytes 6-7 are major version (big-endian)
                return int.from_bytes(raw[6:8], "big")
    return None


def _resolve_jar_version_token(zf: zipfile.ZipFile, raw: str) -> str:
    """Forge's version="${file.jarVersion}" reads from MANIFEST.MF Implementation-Version."""
    if raw != "${file.jarVersion}":
        return raw
    mf = _read_member(zf, "META-INF/MANIFEST.MF") or ""
    m = re.search(r"^Implementation-Version:\s*(.+)$", mf, re.MULTILINE)
    if m:
        return m.group(1).strip() + "  (resolved from MANIFEST.MF)"
    return raw + "  (UNRESOLVED — check MANIFEST.MF)"


def inspect(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(str(path))
    result: dict = {
        "path": str(path.resolve()),
        "size_bytes": path.stat().st_size,
        "sha256": _sha256(path),
        "loader": "unknown",
        "warnings": [],
    }

    # Filename red flags
    bad_suffixes = ("-dev.jar", "-sources.jar", "-all.jar", "-SNAPSHOT.jar", "-javadoc.jar")
    for s in bad_suffixes:
        if path.name.endswith(s):
            result["warnings"].append(f"filename ends in {s} — likely a dev artifact, NOT the publishable jar")

    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())

        # Loader detection — priority: NeoForge file beats Forge file if both present
        loader_meta: dict = {}
        if "META-INF/neoforge.mods.toml" in names:
            result["loader"] = "neoforge"
            txt = _read_member(zf, "META-INF/neoforge.mods.toml") or ""
            loader_meta = _parse_mods_toml(txt)
        elif "META-INF/mods.toml" in names:
            result["loader"] = "forge"
            txt = _read_member(zf, "META-INF/mods.toml") or ""
            loader_meta = _parse_mods_toml(txt)
        elif "fabric.mod.json" in names:
            result["loader"] = "fabric"
            txt = _read_member(zf, "fabric.mod.json") or ""
            loader_meta = _parse_fabric_json(txt)
        elif "quilt.mod.json" in names:
            result["loader"] = "quilt"
            txt = _read_member(zf, "quilt.mod.json") or ""
            loader_meta = _parse_fabric_json(txt)
        else:
            result["warnings"].append("no recognized mod manifest found (mods.toml / neoforge.mods.toml / fabric.mod.json / quilt.mod.json)")

        result.update(loader_meta)
        if "version" in result:
            with zipfile.ZipFile(path) as zf2:
                result["version"] = _resolve_jar_version_token(zf2, result["version"])

        # Java class version
        major = _read_class_major(zf)
        if major is None:
            result["warnings"].append("no .class files found — is this actually a mod jar?")
        else:
            result["java_class_major"] = major
            result["java_version_label"] = CLASS_MAJOR_TO_JAVA.get(major, f"Java class major {major}")

        # Client / server presence heuristics
        mod_id = result.get("mod_id", "")
        result["has_client_assets"] = any(n.startswith(f"assets/{mod_id}/") for n in names) if mod_id else any(n.startswith("assets/") for n in names)
        result["has_server_only_markers"] = any(
            n.startswith("data/") and not n.startswith(f"data/{mod_id}/assets") for n in names
        )

    return result


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: inspect_jar.py <path-to-jar>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1]).expanduser()
    try:
        result = inspect(path)
    except FileNotFoundError as e:
        print(json.dumps({"error": f"not found: {e}"}))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
