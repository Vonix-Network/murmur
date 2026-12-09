<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Pitfalls

- **Documenting intent rather than the code.** A field documented as defaulting to
  `true` while the constructor ships `false`; a retention doc saying "30 days" when
  the shipped constant is `0` (unbounded). This class is why source outranks prose.
- **Publishing a "safe dry run" that is not one.** If the flag does not change
  behaviour, documenting it as safe is worse than omitting it.
- **Describing a feature as present because the type exists.** A declared enum
  constant with no producer is not a feature; documenting it creates a support
  burden and a silent zero-result filter.
- **Letting a generated site and a changelog drift.** If both state the current
  version, generate both from one source or check them together in the gate.
- **Writing the changelog from the diff instead of the reader's experience.** A diff
  tells you what moved; only the reader's task tells you what matters.
- **Silent truncation of scope.** Listing 5 of 30 fixed items reads as 5 total. Say
  "plus N further fixes" or list them all. If a reader could mistake your list for
  the complete set and it is not, you have written a false document.
- **Dispatching work against a curated brief instead of the full audit.** When an
  audit produces N findings and you implement 6 of them, the release note must not
  imply those 6 were the findings. Either the audit is the backlog or the note says
  what was deferred.
- **A status page written from worker reports is fiction.** Delegated workers report
  what they *started*; several will hit a turn ceiling before finishing, and none of
  them tell you that. Publishing their reports as "Done" ships intent as fact — in
  one pass a page claimed 34 fixed when grepping the tree found 32 present, 4
  unwired, and 11 never implemented. Build every status claim from the artifact, not
  the report:

  ```bash
  grep -c '<the new method>'   <the file>        # does it exist at all?
  grep -c '<the new class>'    <the caller>      # is it actually reachable?
  grep -c 'SELECT 1'           <the file>        # did the old code really go?
  ```

  Keep a **"started but not finished"** bucket so unwired work cannot hide inside
  "Done" — a class that exists but no cell calls, a config key with no reader, a
  contract with no dispatcher. And lead the page with the verification number that
  actually constrains the reader (for a release page, usually *"verified on a
  server: 0"*), not the commit count, which only measures activity.
