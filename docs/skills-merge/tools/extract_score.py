#!/usr/bin/env python3
"""Extract the fenced SKILL.md from a merge output, write candidate file,
run verbatim coverage vs the cluster's named sources. Reusable for bulk."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src")
from verbatim_check import coverage

SCRATCH = Path("/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src")
ROOTS = {"zeroclaw-registry": SCRATCH / "zeroclaw-skills",
         "hermes-oro": Path("/home/vibegonex/.hermes/profiles/oro/skills"),
         "hermes-default": Path("/home/vibegonex/.hermes/skills")}


def cluster_info(cid: str):
    """Read (name, members) from build_packet.CLUSTERS without importing the brief text."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bp", SCRATCH / "build_packet.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load build_packet.py")
    bp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bp)
    return bp.CLUSTERS[cid]


def extract_and_score(cid: str, out_path: Path, dest_dir: Path) -> dict:
    name, members = cluster_info(cid)
    text = out_path.read_text()
    blocks = re.findall(r"```markdown\n(.*?)```", text, re.DOTALL)
    if not blocks:
        blocks = re.findall(r"```\n(.*?)```", text, re.DOTALL)
    if not blocks:
        return {"cluster": cid, "error": "no fenced markdown block", "output_bytes": len(text)}
    body = blocks[0]
    cand = dest_dir / f"{cid}-candidate-SKILL.md"
    cand.write_text(body)
    fm = re.match(r"^---\n(.*?)\n---\n", body, re.DOTALL)
    prov = re.search(r"<!-- provenance: (.*?)-->", body[:2000], re.DOTALL)
    nm = re.search(r"name:\s*(.+)", fm.group(1)) if fm else None
    conflict = "## Source conflict (unresolved)" in body
    srcs = [ROOTS[lib] / rel / "SKILL.md" for lib, rel in members]
    c = coverage(cand, srcs)
    return {
        "cluster": cid, "name": nm.group(1).strip() if nm else None,
        "expected_name": name,
        "name_matches": bool(nm and nm.group(1).strip() == name),
        "frontmatter": bool(fm), "provenance": bool(prov),
        "conflict_section": conflict,
        "verbatim_pct": c["verbatim_pct"], "lines": c["total"],
        "seams": c.get("seam_count", 0),
        "candidate": str(cand),
    }


if __name__ == "__main__":
    cid = sys.argv[1]
    out_path = Path(sys.argv[2])
    dest = Path(sys.argv[3]) if len(sys.argv) > 3 else SCRATCH / "bulk-merge"
    dest.mkdir(parents=True, exist_ok=True)
    print(json.dumps(extract_and_score(cid, out_path, dest), indent=2))
