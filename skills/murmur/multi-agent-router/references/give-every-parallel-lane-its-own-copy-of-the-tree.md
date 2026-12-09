<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Give every parallel lane its own copy of the tree

Disjoint file allowlists are the first choice, but repair lanes often converge on one hot
file — a protocol enum change touches the validator, the tool, the journal and the desktop
client. When allowlists cannot be made disjoint, copy the whole tree per lane and let each
lane work in isolation:

```bash
cp -a base "$base-$lane"          # one full copy per lane, no shared mutable state
```

Then each brief names its lane's tree as the only writable root. This costs disk and buys
the one property that matters: lanes cannot observe each other's partial edits, so a red
run is always about that lane's own change. The parent merges afterwards and runs the
**full-workspace** gate — per-crate suites inside isolated lanes are necessary but never
sufficient, because the change that breaks a downstream crate is exactly the one no lane
compiled.
