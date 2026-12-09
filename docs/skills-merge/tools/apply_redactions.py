#!/usr/bin/env python3
"""Post-conversion redactions (brief §6 secrets rule) — reproducible pipeline step.

R1: pterodactyl-game-server-ops — captured panel DB password in
    references/mysql-database-provisioning-acl.md (flagged to Pargon).
"""
import re
from pathlib import Path

OUT = Path(os.environ.get("MURMUR_REPO", Path(__file__).resolve().parents[3])) / "skills" / "murmur"

REDACTIONS = [
    {
        "skill": "pterodactyl-game-server-ops",
        "file": "references/mysql-database-provisioning-acl.md",
        "pattern": r'password="[^"]{12,}"',
        "replacement": 'password=<REDACTED-FLAGGED>',
        "reason": "captured Pterodactyl panel DB password in source reference (verbatim carry)",
    },
]

applied = []
for r in REDACTIONS:
    p = OUT / r["skill"] / r["file"]
    t = p.read_text()
    if r["replacement"] in t:
        applied.append((r["skill"], "already-applied"))
        continue
    t2, n = re.subn(r["pattern"], r["replacement"], t)
    assert n >= 1, f"redaction pattern not found in {p}"
    p.write_text(t2)
    # extend provenance comment on the skill manifest
    md = OUT / r["skill"] / "SKILL.md"
    s = md.read_text()
    m = re.search(r"<!-- provenance: [^\n]*-->", s)
    note = (f"; redaction: {r['file']} {r['reason']} -> "
            f"{r['replacement']} per brief §6 secrets rule (flagged to Pargon)")
    if m and "redaction:" not in m.group(0):
        s = s.replace(m.group(0), m.group(0)[:-4] + note + " -->")
        md.write_text(s)
    applied.append((r["skill"], n))

# ── Link repairs (loader fails closed on broken markdown links) ──────────────
# R2: research-paper-writing — optimized-split/*.md link to references/X.md;
#     the files actually sit at ../X.md relative to optimized-split/. Pure
#     link-path repair; prose untouched.
split_dir = OUT / "research-paper-writing" / "references" / "optimized-split"
fixed = 0
for f in sorted(split_dir.glob("*.md")):
    t = f.read_text()
    t2, n = re.subn(r"\((references/([A-Za-z0-9._-]+\.md))\)", r"(../\2)", t)
    if n:
        f.write_text(t2)
        fixed += n
md = OUT / "research-paper-writing" / "SKILL.md"
s = md.read_text()
m = re.search(r"<!-- provenance: [^\n]*-->", s)
if m and "link-repair" not in m.group(0):
    s = s.replace(m.group(0), m.group(0)[:-4] +
                  f"; link-repair: optimized-split/*.md relative targets references/X.md -> ../X.md ({fixed} links) -->")
    md.write_text(s)
applied.append(("research-paper-writing/link-repair", fixed))

# R3: github-readme-documentation — SKILL.md line 43 is a teaching example
#     whose placeholder target (path/to/file.md) reads as a broken link.
#     Rendered as an inline code span; words untouched.
md = OUT / "github-readme-documentation" / "SKILL.md"
s = md.read_text()
t2, n = re.subn(r"Relative link: \[text\]\(path/to/file\.md\)",
                "Relative link: `[text](path/to/file.md)` (example — not a live link)", s)
if n:
    md.write_text(t2)
    m = re.search(r"<!-- provenance: [^\n]*-->", s)
    if m and "link-repair" not in m.group(0):
        s2 = md.read_text()
        m2 = re.search(r"<!-- provenance: [^\n]*-->", s2)
        s2 = s2.replace(m2.group(0), m2.group(0)[:-4] +
                        "; link-repair: SKILL.md example placeholder link rendered as code span (loader fails closed on broken links) -->")
        md.write_text(s2)
# R2b: same file set — links to OTHER skill-root locations (templates/, assets/)
# resolved relative to optimized-split/ must climb to the skill root: ../../x
fixed2 = 0
for f in sorted(split_dir.glob("*.md")):
    t = f.read_text()
    t2, n = re.subn(r"\((?!(\.\./|http|https|#|mailto:))(templates/|assets/|scripts/|references/optimized-split/)([A-Za-z0-9._/-]*)\)",
                    r"(../../\1\3)", t)
    if n:
        f.write_text(t2)
        fixed2 += n
md = OUT / "research-paper-writing" / "SKILL.md"
s = md.read_text()
m = re.search(r"<!-- provenance: [^\n]*-->", s)
if m and "root-relative links" not in m.group(0):
    s = s.replace(m.group(0), m.group(0)[:-4] +
                  f"; link-repair: optimized-split/*.md skill-root-relative targets -> ../../ ({fixed2} links) -->")
    md.write_text(s)
applied.append(("research-paper-writing/link-repair-root", fixed2))

# R3b: the loader's link scan matches inline code spans too — split the example
# pattern so no [text](target) shape remains in the file.
md = OUT / "github-readme-documentation" / "SKILL.md"
s = md.read_text()
t2, n = re.subn(
    r"Relative link: `\[text\]\(path/to/file\.md\)` \(example — not a live link\)",
    "Relative link syntax: `[text]` plus `(path/to/file.md)` in parentheses — example, not a live link",
    s)
t3, n2 = re.subn(
    r"Relative link: \[text\]\(path/to/file\.md\)",
    "Relative link syntax: `[text]` plus `(path/to/file.md)` in parentheses — example, not a live link",
    t2)
if n + n2:
    md.write_text(t3)
    m = re.search(r"<!-- provenance: [^\n]*-->", t3)
    if m and "link-repair" not in m.group(0):
        s2 = md.read_text()
        m2 = re.search(r"<!-- provenance: [^\n]*-->", s2)
        s2 = s2.replace(m2.group(0), m2.group(0)[:-4] +
                        "; link-repair: SKILL.md example placeholder link split so no dead [x](y) shape remains -->")
        md.write_text(s2)
applied.append(("github-readme-documentation/link-repair-split", n + n2))

print(f"redactions+repairs applied: {applied}")
