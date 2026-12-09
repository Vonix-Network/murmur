<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## scripts/recall_diag.py

```python
#!/usr/bin/env python3
"""Measure a support agent's keyword-recall ranking quality, read-only.

Reproduces the evidence for a rarity-blind-ranker finding: loads the agent's own
recall class against the live corpus and shows that rare, discriminative terms are
not weighted above ubiquitous ones.

Usage:
    python3 recall_diag.py <module_dir> <corpus_root> [RecallClass] [DocClass]

Example (Nyx):
    python3 recall_diag.py /opt/nyx /opt/veltsupport/wiki WikiRecall WikiHit

Run it with the interpreter the agent uses, and as a user that can read the corpus.
It only reads; it never writes to the corpus, DB, or service.

Edit TERMS/QUERIES below for the corpus under test — pick one ubiquitous word, one
mid-frequency word, and the most discriminative proper noun in the corpus.
"""
import math
import sys

TERMS = ["minecraft", "mod", "ring", "source", "gem"]
QUERIES = [
    "how do I tame a dragon",
    "where is <rare-noun> found",
    "why cant I craft steel",
]
PARAPHRASE = [("two words", "exact phrase of the same thing")]


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    module_dir, corpus_root = sys.argv[1], sys.argv[2]
    cls_name = sys.argv[3] if len(sys.argv) > 3 else "WikiRecall"
    sys.path.insert(0, module_dir)

    # Import the agent's own class so we measure the real ranker, not a reimplementation.
    WikiRecall = getattr(__import__("nyx.wiki", fromlist=[cls_name]), cls_name)
    wiki = WikiRecall(corpus_root)
    docs = getattr(wiki, "_docs", None)
    if docs is None:
        print("recall class exposes no _docs; adapt this script to its internals")
        return 1
    n = len(docs)
    print(f"docs loaded: {n}")

    df: dict = {}
    for _rel, _title, _text, words in docs:
        for w in words:
            df[w] = df.get(w, 0) + 1

    print("\n--- document frequency (rarity) ---")
    for t in TERMS:
        print(f"  df[{t}] = {df.get(t, 0)}")

    print("\n--- the defect: additive scoring is rarity-blind ---")
    for t in TERMS:
        d = df.get(t, 0)
        if not d:
            continue
        idf = math.log((n + 1) / (d + 1))
        print(f"  {t:20s} df={d:6d} ({100.0*d/n:5.1f}% of corpus)"
              f"  -> flat score today  |  true idf {idf:.2f}")

    print("\n--- real queries (do the right docs rank?) ---")
    for q in QUERIES:
        out = wiki.search(q, limit=5, excerpt_chars=300)
        if not out:
            print(f"\nq={q!r} -> NO HITS")
            continue
        print(f"\nq={q!r}")
        for line in out.split("\n"):
            if line.startswith("["):
                print("   ", line[:120])

    print("\n--- specificity inversion (longer exact phrase matching MORE docs) ---")
    tokenize = getattr(__import__("nyx.wiki", fromlist=["_WORDS"]), "_WORDS").findall
    for short, exact in PARAPHRASE:
        for q in (short, exact):
            qs = {w.lower() for w in tokenize(q)}
            hits = sum(1 for _r, _t, _x, words in docs if qs & words)
            print(f"  {q!r}: {hits} docs")

    print("\nInterpretation: if the documents containing the rare term are absent from the")
    print("top hits, ranking (not corpus coverage) is the defect. Fix IDF first.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

---

# Source index

| Section | Source |
|---|---|
| Knowledge Base (RAG) | `zeroclaw-registry:skills/knowledge-base/SKILL.md` |
| Karpathy's LLM Wiki | `hermes-default:research/llm-wiki/SKILL.md` |
| Training a support agent on a source corpus | `hermes-oro:hermes/support-agent-knowledge-base-training/SKILL.md` |
| references/modpack-corpus-extraction.md | `hermes-oro:hermes/support-agent-knowledge-base-training/references/modpack-corpus-extraction.md` |
| references/pending-intake-lane.md | `hermes-oro:hermes/support-agent-knowledge-base-training/references/pending-intake-lane.md` |
| references/retrieval-index-engineering.md | `hermes-oro:hermes/support-agent-knowledge-base-training/references/retrieval-index-engineering.md` |
| scripts/kb_export_zip.sh | `hermes-oro:hermes/support-agent-knowledge-base-training/scripts/kb_export_zip.sh` |
| scripts/recall_diag.py | `hermes-oro:hermes/support-agent-knowledge-base-training/scripts/recall_diag.py` |
