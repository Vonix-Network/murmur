# Skill-corpus root resolution

Applies when a deployment's skill index reports fewer skills than exist on disk, or before
designing a multi-root fix or an optional/inactive tier. Distilled from measuring a live
harness rather than reading its docs.

## The corpus the agent sees may not be the corpus on disk

A loader typically takes ONE root. Operators accumulate several trees over time (a harness
root, a per-agent data root, an imported library), and only the configured one is read.
Nothing errors; the index simply reports fewer skills, and every downstream comparison is
made against the wrong corpus.

Measure before designing:

```bash
# what the running process actually reads
sudo tr '\0' '\n' < /proc/$(systemctl show <unit> -p MainPID --value)/environ \
  | grep -E '^[A-Z_]*(SKILL|HARNESS)'

# what exists on each candidate root, by UNIQUE skill name, not by file count
python3 - <<'PY'
import glob, os
def names(root):
    return {os.path.basename(os.path.dirname(p))
            for p in glob.glob(root + "/**/SKILL.md", recursive=True)}
a, b = names("<live-root>"), names("<other-root>")
print(f"live={len(a)} other={len(b)} overlap={len(a & b)} "
      f"live-only={len(a - b)} other-only={len(b - a)}")
print("invisible to the agent:", len(b - a))
PY
```

**Count unique skill NAMES, not `SKILL.md` files.** Trees commonly share the same skills at
different paths, so raw file counts overstate both corpora. Measured once: 59 and 416 files
versus 59 and 334 unique names with only 37 overlapping — the number that mattered was
**297 skills invisible to the running agent**, which no file count produced.

Also check the index's entry budget. If it is far above the number served, truncation is
not the explanation and the root is. A library doc claiming a large bundled corpus is not
evidence that the deployment reads it.

## Multi-root: a plural sibling is the least invasive fix

Keep `…_ROOT` as the single-root form and add `…_ROOTS` (colon-separated, ordered) as the
multi-root form. Ordering is a decision, not an accident: when two roots hold the same
skill name, first-wins must be documented. A root that is unreadable must warn at startup
rather than silently contribute nothing.

## An optional/inactive tier is what keeps an index bounded

The failure shape as a corpus grows is every skill on disk competing for the index. An
optional tier — listed as available but not in the default index, loadable on demand by
name — keeps the default surface small without deleting anything. Pin these in the test:
the index reports active vs available counts, loading an optional skill by name surfaces
it, promotion/demotion is explicit, and the existing trust/banner treatment of untrusted
bodies is unchanged.

## A rescued half-implementation is not the same as a design

An interrupted worker leaves its own feature's tests failing. Do not assume the code is
wrong and do not assume the test is wrong: read both and decide which, then justify it in
the commit. A dead worker's freshly written assertion can encode an intention it never
finished, and "make the failing test pass" then locks in the half-design.
