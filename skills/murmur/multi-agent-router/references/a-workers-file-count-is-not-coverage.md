<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## A worker's file count is not coverage

"8 files changed" was true and still concealed that thirteen of seventeen panels were
byte-identical to before — the substance went into the nav shell and two stubs. Treat
per-file counts, line deltas, and "verification passed" as claims about *activity*, and
measure the artifact yourself against a baseline you recorded before dispatch.

Record the baseline first (per-panel text length, element counts, whatever the brief
targets), store it as a file, and diff against it on return. A worker that reports success
while most of its surface is unchanged is not lying about the diff — it is answering a
different question than the one you asked.

### Reproduce a reachability claim through the product's OWN loader

"327 previously-invisible items are now reachable" is a measurement, so measure it. A worker
reported exactly that; the product's loader on the same inputs returned **80**, and a single
root read **23 of 351**. Both numbers were produced by the shipped code, so the dispute was not
about arithmetic — it was about a layout convention nobody had checked.

The root carried a nested directory with the same name as the base the loader resolves
(`<root>/skills`). The loader treats that as the index base, so it indexed the 23 items inside
the nested directory and silently shadowed the 351 beside it. Nothing errored; the count was
simply an order of magnitude low.

So, before accepting or repeating any "N items now visible" claim:

1. **Run the product's own entry point.** Counting files with a directory walk counts *files*;
   it does not count what the loader admits. Drive the real `open`/`index`/`load` API in a
   throwaway example and print its own entry/dropped counts.
2. **Diff the implicit layout rule against the real tree.** If resolution is `<root>/<base>`
   *when it exists*, then a same-named subdirectory hijacks the whole root. Prove it by copying
   the corpus, deleting only the shadowing directory, and re-indexing: 23 became 355.
3. **Read the dropped count, not just the loaded count.** Loaders that refuse duplicates or
   malformed documents report them separately; a healthy corpus has a stated reason for every
   refusal, and a silent drop is the same class of defect as a silent shadow.

A feature can be correctly implemented and still deliver none of its promised effect because
the data does not sit where the code looks. Verify the effect, not the mechanism.
