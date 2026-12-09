<!-- part of the murmur merged skill 'data-analyst' (cluster OC10); extracted verbatim from the merged body for on-demand loading -->

## Reference: restructuring (references/restructuring.md)

# Reference-aware restructuring (xlsx_restructure.py)

`scripts/xlsx_restructure.py` performs one row/column insert or delete
and rewrites everything that references the moved cells. This document
gives the exact rewrite rules and honest limits.
