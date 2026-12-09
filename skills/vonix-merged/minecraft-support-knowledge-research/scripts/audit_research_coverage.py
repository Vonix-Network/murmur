#!/usr/bin/env python3
"""Read-only audit of /opt/veltsupport research coverage.

Usage:
    python3 scripts/audit_research_coverage.py
    python3 scripts/audit_research_coverage.py /opt/veltsupport

Prints concise metrics for mods.json, velt_mods.db, per-mod markdown stubs,
modpack/server coverage, duplicate jars, and high-priority missing per-mod docs.
"""
from __future__ import annotations

import collections
import itertools
import json
import pathlib
import re
import sqlite3
import sys
from typing import Iterable


def is_mod_source(source_path: str) -> bool:
    parts = pathlib.PurePosixPath(source_path).parts
    return (
        "mods" in parts
        or "processedMods" in parts
        or any(part.endswith("_client_only_mods") for part in parts)
    )


def metric_block(label: str, records: list[dict]) -> None:
    jars = [r["jar"].lower() for r in records]
    names = [r["name"].lower() for r in records]
    dup_jars = collections.Counter(jars)
    dup_names = collections.Counter(names)
    print(
        f"{label}: records={len(records)} "
        f"unique_jars={len(set(jars))} unique_names={len(set(names))} "
        f"source_paths={len(set(r['source_path'] for r in records))} "
        f"dup_jar_groups={sum(v > 1 for v in dup_jars.values())} "
        f"dup_jar_extra_rows={sum(v - 1 for v in dup_jars.values() if v > 1)} "
        f"dup_name_groups={sum(v > 1 for v in dup_names.values())}"
    )


def parse_frontmatter(path: pathlib.Path) -> dict[str, str]:
    lines = path.read_text(errors="replace").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            out[key.strip()] = value.strip()
    return out


def print_duplicates(records: list[dict]) -> None:
    by_jar: dict[str, list[dict]] = collections.defaultdict(list)
    for rec in records:
        by_jar[rec["jar"].lower()].append(rec)
    print("\nTop duplicate jars across mod dirs:")
    for jar, items in sorted(
        [(jar, items) for jar, items in by_jar.items() if len(items) > 1],
        key=lambda kv: (-len(kv[1]), kv[0]),
    )[:12]:
        sources = len({i["source_path"] for i in items})
        print(f"  {len(items):2d}x {jar} sources={sources}")


def print_source_overlap(records: list[dict]) -> None:
    by_source: dict[str, set[str]] = collections.defaultdict(set)
    for rec in records:
        by_source[rec["source_path"]].add(rec["jar"].lower())
    major = {p: jars for p, jars in by_source.items() if len(jars) >= 25}

    print("\nMajor mod source dirs (>=25 jars):")
    for path, count in collections.Counter(r["source_path"] for r in records).most_common():
        if count >= 25:
            print(f"  {count:3d} {path}")

    print("\nNear-duplicate source dirs:")
    for a, b in itertools.combinations(sorted(major), 2):
        inter = len(major[a] & major[b])
        union = len(major[a] | major[b])
        if inter >= 250 or inter / union >= 0.9:
            print(f"  {inter} shared / jaccard {inter / union:.3f}: {a} <-> {b}")


def print_markdown_coverage(base: pathlib.Path, all_records: list[dict], mod_records: list[dict]) -> None:
    mods_dir = base / "research/mods"
    modpack_dir = base / "research/modpacks"
    mds = list(mods_dir.glob("*.md"))
    stubs: list[pathlib.Path] = []
    substantive: list[pathlib.Path] = []
    for path in mds:
        text = path.read_text(errors="replace")
        if (
            "Auto-generated Velt knowledge page." in text
            and "Pending ingestion." in text
            and "Pending metadata sync." in text
            and "Pending recipe extraction." in text
        ):
            stubs.append(path)
        else:
            substantive.append(path)

    md_stems = {p.stem.lower() for p in mds}
    all_names = {r["name"].lower() for r in all_records}
    all_jstems = {r["jar"].lower().removesuffix(".jar") for r in all_records}
    mod_names = {r["name"].lower() for r in mod_records}
    mod_jstems = {r["jar"].lower().removesuffix(".jar") for r in mod_records}

    print("\nPer-mod markdown coverage:")
    print(f"  files={len(mds)} stubs={len(stubs)} substantive={len(substantive)}")
    print(
        f"  exact_matches_all_inventory={len(md_stems & (all_names | all_jstems))}/"
        f"{len({r['jar'].lower() for r in all_records})}"
    )
    print(
        f"  exact_matches_mod_dirs_only={len(md_stems & (mod_names | mod_jstems))}/"
        f"{len({r['jar'].lower() for r in mod_records})}"
    )
    if substantive:
        print("  substantive_files=" + ", ".join(p.name for p in substantive))

    pack_pages: list[tuple[str, dict[str, str]]] = []
    index_pages: list[str] = []
    for path in sorted(modpack_dir.glob("*.md")):
        fm = parse_frontmatter(path)
        if fm.get("vonix_server_name"):
            pack_pages.append((path.name, fm))
        else:
            index_pages.append(path.name)

    print("\nModpack/server markdown coverage:")
    print(
        f"  deep_dive_pack_pages={len(pack_pages)} "
        f"index/system_pages={len(index_pages)} total_md={len(pack_pages) + len(index_pages)}"
    )
    for name, fm in pack_pages:
        print(
            f"  {name}: server={fm.get('vonix_server_name')} "
            f"id={fm.get('vonix_server_id')} version={fm.get('vonix_version')} "
            f"status={fm.get('status')}"
        )
    print("  non-pack pages=" + ", ".join(index_pages))


def print_db_metrics(db_path: pathlib.Path) -> None:
    print("\nvelt_mods.db:")
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        for table in ["mods", "embedding_chunks", "mod_metadata"]:
            print(f"  {table}_rows={cur.execute('SELECT COUNT(*) FROM ' + table).fetchone()[0]}")
        print(
            "  unique_jars="
            + str(cur.execute("SELECT COUNT(DISTINCT lower(jar)) FROM mods").fetchone()[0])
            + " unique_names="
            + str(cur.execute("SELECT COUNT(DISTINCT lower(name)) FROM mods").fetchone()[0])
            + " dup_jar_groups="
            + str(
                cur.execute(
                    "SELECT COUNT(*) FROM (SELECT lower(jar), COUNT(*) c FROM mods GROUP BY lower(jar) HAVING c>1)"
                ).fetchone()[0]
            )
        )
        print(
            "  metadata_names="
            + str(cur.execute('SELECT group_concat(mod_name, ",") FROM mod_metadata').fetchone()[0])
        )
    finally:
        conn.close()


def print_priority_gaps(records: list[dict], md_stems: set[str]) -> None:
    patterns: dict[str, list[str]] = {
        "Create ecosystem": [r"\bcreate[-_]", r"createaddition", r"createore", r"kubejs-create"],
        "Applied Energistics 2 / AE2 addons": [r"appliedenergistics", r"\bae2", r"advancedae", r"extendedae", r"megacells"],
        "Mekanism": [r"\bmekanism"],
        "Ars Nouveau / addons": [r"ars_nouveau", r"ars[-_ ]?nouveau", r"ars_creo", r"ars_elemental", r"ars_ocultas"],
        "FTB Quests/Teams/Library": [r"ftb-quests", r"ftb-library", r"ftb-teams", r"ftb-xmod"],
        "KubeJS / scripting": [r"\bkubejs", r"\brhino", r"crafttweaker"],
        "JEI/JER/EMI recipe lookup": [r"jei-", r"justenoughitems", r"justenoughresources", r"\bemi[-_%+]"],
        "Sophisticated Backpacks/Storage": [r"sophisticatedbackpacks", r"sophisticatedstorage", r"sophisticatedcore"],
        "Farmer's Delight ecosystem": [r"farmersdelight", r"farm.?delight", r"brewinandchewin", r"veggiesdelight", r"alexsdelight"],
        "Iron's Spells / spell addons": [r"irons_spellbooks", r"gtbcs_spell", r"somakespells", r"too_many_bows"],
        "Thermal / CoFH": [r"thermal", r"cofh_core", r"ensorcellation"],
        "Apotheosis / Apothic suite": [r"apotheosis", r"apothic"],
        "Cataclysm bosses": [r"cataclysm"],
        "EnderIO": [r"enderio"],
        "Botania": [r"botania"],
    }
    rows = []
    for label, pats in patterns.items():
        regexes = [re.compile(p) for p in pats]
        hits = [r for r in records if any(rx.search((r["jar"] + " " + r["name"]).lower()) for rx in regexes)]
        if not hits:
            continue
        srcs = len({h["source_path"] for h in hits})
        jars = len({h["jar"].lower() for h in hits})
        exact_md = sum(
            1
            for h in hits
            if h["name"].lower() in md_stems or h["jar"].lower().removesuffix(".jar") in md_stems
        )
        priority = srcs * 10 + jars + len(hits) / 10
        rows.append((priority, label, srcs, jars, len(hits), exact_md, sorted({h["jar"] for h in hits})[:3]))

    print("\nTop high-priority missing substantive per-mod docs:")
    for _, label, srcs, jars, row_count, exact_md, examples in sorted(rows, reverse=True)[:15]:
        print(
            f"  {label}: sources={srcs} unique_jars={jars} rows={row_count} "
            f"stub/exact_md={exact_md} examples={examples}"
        )


def main(argv: list[str]) -> int:
    base = pathlib.Path(argv[1] if len(argv) > 1 else "/opt/veltsupport")
    mods_path = base / "research/generated/mods.json"
    db_path = base / "research/generated/velt_mods.db"
    records = json.loads(mods_path.read_text())
    mod_records = [r for r in records if is_mod_source(r.get("source_path", ""))]
    non_mod_records = [r for r in records if not is_mod_source(r.get("source_path", ""))]

    metric_block("mods_json_all", records)
    metric_block("mods_json_mod_dirs_only", mod_records)
    metric_block("mods_json_non_mod_dirs", non_mod_records)
    srcjar = collections.Counter((r["source_path"], r["jar"].lower()) for r in records)
    print("exact_duplicate_source_jar_groups=", sum(v > 1 for v in srcjar.values()))

    print_duplicates(mod_records)
    print_source_overlap(mod_records)
    print_markdown_coverage(base, records, mod_records)
    print_db_metrics(db_path)
    md_stems = {p.stem.lower() for p in (base / "research/mods").glob("*.md")}
    print_priority_gaps(mod_records, md_stems)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
