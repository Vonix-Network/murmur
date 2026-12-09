#!/usr/bin/env python3
"""Tolerant FTB Quests SNBT -> readable progression markdown extractor.

SNBT is NBT-text (unquoted keys, d/b/L/f numeric suffixes, no commas between
members, legacy color codes like &6). We do NOT need a full NBT parser: per
chapter we extract the chapter title and an ordered list of quests with their
title + description prose + task summaries. A brace-depth scan is sufficient.

Pack-authored questbook progression is the one thing the jars CANNOT provide
-> the highest-value KB gap fill. Run this ON THE BOX against local staging /
pterodactyl-volume copies so raw SNBT (200KB-2.8MB per pack) never enters the
agent context.

Usage: extract_quests_snbt.py <chapters_dir> <out_dir> "<Pack Name>"
  <chapters_dir> : a dir of *.snbt chapter files, e.g.
    /root/staging/<pack>/.../config/ftbquests/quests/chapters
Output: one <chapter>.md per chapter + _index.json in <out_dir>, plus a JSON
summary {pack, chapters_written, total_quests, chapters} to stdout.

Pitfall: do NOT pipe stdout into an inline `python3 -c '...'` formatter from a
bash for-loop/heredoc — nested quote escaping breaks. Pipe to `tail` instead.
"""
import re, sys, os, glob, json

SRC = sys.argv[1] if len(sys.argv) > 1 else "/opt/veltsupport/research/quests_raw/ftb_architects"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/opt/veltsupport/research/enriched/quests/ftb_architects"
PACK = sys.argv[3] if len(sys.argv) > 3 else "FTB Architects Exodus"
os.makedirs(OUT, exist_ok=True)


def _flatten_component(node):
    """Recursively flatten a Minecraft raw-text component (str | dict | list)
    into plain text. Drops clickEvent/hoverEvent and formatting keys, keeps
    `text` and recurses into `extra`. This is the correct fix for embedded
    JSON text components — a regex collapse leaks raw JSON on nested arrays."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, (int, float, bool)):
        return str(node)
    if isinstance(node, list):
        return "".join(_flatten_component(x) for x in node)
    if isinstance(node, dict):
        # a component that is *only* an interactive scroll/command button = noise
        if "clickEvent" in node and node.get("text", "").strip().lower() in (
            "replay scroll", "scroll", "replay", ""):
            return ""
        out = str(node.get("text", ""))
        if "extra" in node:
            out += _flatten_component(node["extra"])
        return out
    return ""


def strip_codes(s):
    if s is None:
        return ""
    # 1) undo SNBT over-escaping so embedded JSON is parseable
    t = s.replace('\\"', '"').replace("\\n", " ")
    # 2) if the value is (or contains) a JSON text component, flatten it
    st = t.strip()
    if st and st[0] in "[{":
        try:
            t = _flatten_component(json.loads(st))
        except Exception:
            def _sub(m):
                try:
                    return _flatten_component(json.loads(m.group(0)))
                except Exception:
                    return ""
            t = re.sub(r'[\[{].*[\]}]', _sub, t)
    # 3) legacy color/format codes + escaped-ampersand artifacts
    t = re.sub(r"&[0-9a-fk-or]", "", t)
    t = re.sub(r"\\+&\\*", "&", t).replace("&&", "&")  # \&\ / \\&\\ -> &
    return t.strip()


def extract_field_list(block, field):
    """Return list of string entries from a `field: [ "a" "b" ... ]` region."""
    m = re.search(field + r"\s*:\s*\[", block)
    if not m:
        return []
    i = m.end(); depth = 1; buf = ""
    while i < len(block) and depth:
        c = block[i]
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
        if depth:
            buf += c
        i += 1
    return [strip_codes(x) for x in re.findall(r'"((?:[^"\\]|\\.)*)"', buf)]


def extract_title(block):
    m = re.search(r'title:\s*"((?:[^"\\]|\\.)*)"', block)
    return strip_codes(m.group(1)) if m else None


def split_quests(text):
    """Yield the substring of each top-level quest object within quests:[ ... ]."""
    m = re.search(r"quests:\s*\[", text)
    if not m:
        return
    i = m.end(); depth = 1; start = None; qdepth = 0
    while i < len(text) and depth:
        c = text[i]
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
        elif c == "{":
            if qdepth == 0:
                start = i
            qdepth += 1
        elif c == "}":
            qdepth -= 1
            if qdepth == 0 and start is not None:
                yield text[start:i + 1]; start = None
        i += 1


index = []
for path in sorted(glob.glob(os.path.join(SRC, "*.snbt"))):
    raw = open(path, encoding="utf-8", errors="replace").read()
    fname = os.path.splitext(os.path.basename(path))[0]
    # chapter title = the top-level `title:` at brace-depth 1 (NOT the last
    # title: in the file — that is the last quest's title). default = filename.
    chap_title = fname
    depth = 0; j = 0
    while j < len(raw):
        c = raw[j]
        if c == "{" or c == "[":
            depth += 1
        elif c == "}" or c == "]":
            depth -= 1
        elif depth == 1 and raw[j:j + 7] == "title: ":
            m2 = re.match(r'title:\s*"((?:[^"\\]|\\.)*)"', raw[j:])
            if m2:
                chap_title = strip_codes(m2.group(1))
        j += 1
    lines = [f"# {PACK} — Questbook Chapter: {chap_title}\n",
             f"*Source: live server FTB Quests chapter `{fname}.snbt` (pack-authored progression).*\n"]
    n = 0
    for q in split_quests(raw):
        qt = extract_title(q)
        desc = extract_field_list(q, "description")
        if not qt:
            tt = re.findall(r'title:\s*"((?:[^"\\]|\\.)*)"', q)
            qt = strip_codes(tt[0]) if tt else "(untitled step)"
        if not qt and not desc:
            continue
        n += 1
        lines.append(f"\n## {qt}")
        for d in desc:
            if d.strip():
                lines.append(d)
    if n == 0:
        continue
    out_path = os.path.join(OUT, fname + ".md")
    open(out_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    index.append({"chapter": chap_title, "file": fname + ".md", "quests": n})

json.dump(index, open(os.path.join(OUT, "_index.json"), "w"), indent=2)
print(json.dumps({"pack": PACK, "chapters_written": len(index),
                  "total_quests": sum(x["quests"] for x in index),
                  "chapters": index}, indent=2))
