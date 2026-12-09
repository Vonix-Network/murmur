<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Master-detail beats a stack of cards

An editor built as one column of full-width cards turns six fields plus five
categories into a scroll nobody can scan, and switching between records costs a
page navigation. Use a two-pane split:

```
.split { display: grid; grid-template-columns: 260px minmax(0,1fr); gap: 20px; }
.split-rail { position: sticky; top: 16px; max-height: calc(100vh - 120px); overflow-y: auto; }
@media (max-width: 980px) { .split { grid-template-columns: 1fr; } .split-rail { position: static; } }
```

- The rail lists records (`rail-item` with a name + a meta line: counts, disabled
  state). The main pane is ONE focused editor for the selected record.
- Keep the selected id in a module-level variable and re-apply `is-active` after a
  reload, falling back to the first record only when the current one vanished.
- Empty states are separate elements (`detail-empty`) shown when nothing is
  selected — never an empty editor with blank inputs, which reads as a record with
  no values.
- Grid collapse order: `grid-template-columns: repeat(2, minmax(0,1fr))` for the
  field grid, `1fr` below the breakpoint, with `form-row-wide` spanning
  `1 / -1` for textareas and long ids.
