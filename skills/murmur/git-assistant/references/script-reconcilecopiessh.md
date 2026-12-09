<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Script: reconcile-copies.sh

```bash
#!/bin/bash
# Prove that one git repo's content is preserved in another BEFORE deleting a
# duplicate. Read-only: writes nothing, deletes nothing.
#
# Usage:  reconcile-copies.sh <keep-repo> <candidate-repo> [--extra-ref-refname]
#
# Exit 0 = candidate is CONTAINED in keep (safe to delete candidate).
# Exit 1 = NOT contained, or unrelated histories (do NOT delete).
#
# Read the output, not just the exit code: the two repos may be unrelated
# projects that merely share a name, in which case neither can replace the other.
set -u

keep="${1:?usage: $0 <keep-repo> <candidate-repo>}"
cand="${2:?usage: $0 <keep-repo> <candidate-repo>}"

[ -d "$keep/.git" ] || { echo "ERROR: not a git repo: $keep" >&2; exit 2; }
[ -d "$cand/.git" ] || { echo "ERROR: not a git repo: $cand" >&2; exit 2; }

keep_head=$(git -C "$keep" rev-parse HEAD)
cand_head=$(git -C "$cand" rev-parse HEAD)

printf 'keep      %s  HEAD=%s\n' "$keep" "$keep_head"
printf 'candidate %s  HEAD=%s\n' "$cand" "$cand_head"

# Relationship between the two tips.
if git -C "$keep" merge-base --is-ancestor "$cand_head" HEAD 2>/dev/null; then
  echo "RELATION: candidate is an ancestor of keep -> CONTAINED"
  exit 0
fi

if git -C "$cand" merge-base --is-ancestor "$keep_head" HEAD 2>/dev/null; then
  ahead=$(git -C "$cand" rev-list --count "$keep_head..$cand_head")
  echo "RELATION: candidate is AHEAD of keep by $ahead commit(s)"
  echo "ACTION: fast-forward keep from candidate FIRST, then re-run this check."
  git -C "$cand" diff --stat "$keep_head" "$cand_head" 2>/dev/null | tail -5
  exit 1
fi

if git -C "$keep" merge-base HEAD "$cand_head" >/dev/null 2>&1; then
  echo "RELATION: DIVERGED (common ancestor exists, different work on each side)"
  echo "ACTION: this is a real duplicate with independent work -- owner decision required."
  exit 1
fi

echo "RELATION: UNRELATED HISTORIES (no common ancestor)"
echo "ACTION: do NOT delete or hand-merge. Attach the orphan as a named ref instead:"
echo "  git -C \"$keep\" fetch \"$(cd "$cand" && pwd)\" \\"
echo "    \$(git -C \"$cand\" rev-parse --abbrev-ref HEAD):refs/heads/recovery/<label>\""
exit 1
```

# Source conflict (unresolved)

Three behaviour conflicts between sources are preserved verbatim on both sides above. They are **not** silently resolved; a reader must choose per environment.
