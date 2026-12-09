<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## A stalled lane's own report is where to find what it actually produced

Before declaring a delegation round empty, read the live transcripts rather than the liveness
list. A lane reported as failed may have completed real work that died on the *report* step:

```bash
grep -E 'final \| end status=' <live_transcript>       # how the lane actually ended
```

Two shapes both look identical in a status poll and mean opposite things: `status=failed` after the
edits landed (work is in `git status`, rescue it) versus `status=failed` mid-research (genuinely
partial). The `end status` line plus a write count settles it in one read — see the dead-worker
rescue order above.

Also distinguish *research completed* from *nothing done*. A lane that extracted the exact upstream
source for 48 handlers and then hit a provider limit produced an asset worth keeping: the scratch
tree it built is often the cheapest input the successor gets. Say which it is explicitly — "one
research lane gathered usable context; no implementation" — instead of folding it into a flat
"nothing landed".
