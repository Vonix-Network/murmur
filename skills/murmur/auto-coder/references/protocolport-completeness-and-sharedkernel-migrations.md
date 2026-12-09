<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Protocol-port completeness and shared-kernel migrations

For a protocol/tool port, treat advertised catalog parity as discovery evidence only. Before calling a surface complete, derive an inventory from the pinned upstream catalog, resolve every operation to a real production dispatch path, and classify each as `EXECUTED`, `INTENTIONAL_NEGATIVE`, or `UNIMPLEMENTED`. Run that inventory on the merged tree and exercise representative operations through the real transport; a matching `tools/list`, compiling handler, or passing schema test cannot promote a tool to executable parity.

When a service has both public/client and admin/application surfaces, model them as independently selectable authorization domains from the start. Test each domain's key isolation, permissions, route mapping, response normalization, and transport separately; shared HTTP pools and helpers are acceptable, shared credentials or implicit fallback are not. When replacing a legacy admin implementation with a shared optimized kernel, preserve the old public names and schemas at a server-side compatibility adapter, bind the admin identity to a dedicated tenant/key, and verify adapter request/response fixtures against the old contract before removing direct paths.

Report progress in three separate numbers: catalog entries, executable dispatch entries, and user-path-integrated entries. Do not estimate completion from the first number, and do not deploy a candidate while any required operation still reaches a stub, generic fallback, or unverified route.
