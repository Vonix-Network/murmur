<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Implementation order when a partial port must be finished

A port stalled mid-way is finished in **vertical slices that each end in a commit**, not
by resuming the broad research pass that stalled. Slice order that survives:

1. **The contract table first, as data.** Re-extract the full `(name, method, path,
   query, body, schema)` set mechanically from the upstream package, write it as a data
   module with tests proving counts, that every path marker is a declared argument, and
   that no read is a non-`GET`. This makes the remaining surface self-describing.
2. **The dispatcher that owns no fallback.** Every special-case body is a named `Body::`
   variant so a missing implementation is a compile error, never a defaulted `POST`.
3. **A strict local mock, then assert on the wire.** Record every request in the mock and
   assert exact method/path/query/body — including that routing keys such as a panel slug
   never appear in a body. This is the gate that catches the wrong-verb class.
4. **Only then the bespoke handlers**, in families, each family's shared machinery written
   once before its individual tools.
