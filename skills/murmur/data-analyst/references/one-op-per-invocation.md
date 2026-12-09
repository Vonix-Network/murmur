<!-- part of the murmur merged skill 'data-analyst' (cluster OC10); extracted verbatim from the merged body for on-demand loading -->

## One op per invocation

The CLI takes exactly one of `--insert-rows/--delete-rows/
--insert-cols/--delete-cols` (as `IDX[:N]`; columns accept letters).
For multiple operations run it repeatedly — ordering compound shifts in
one pass is where spreadsheet tools historically corrupt references.
