<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Contract and concurrency checks

- Treat published schemas as executable contracts: every value emitted by an existing dashboard/list tool that the write tool accepts must be representable, while values rejected by shared validation must not be advertised as valid. Test both nullable compatibility and rejection boundaries.
- For delete guards, lock every mutable row that can change the guarded predicate before counting and deleting. Locking only the parent row does not prevent a separate transaction from changing a child ticket's status between the count and delete.
- Keep refusal responses semantically honest for text-only clients. A blocked delete is an error/refusal, not a partial success; preserve structured fields such as the open-item count and include them in human-readable text.
- Sanitize database/provider failures at the MCP boundary. Preserve diagnostic detail in server logs, not in tool output.
- Preserve routing boundaries while adding local CRUD: assert that exactly one local dispatch arm exists for each new tool and that existing externally routed tools still take their original route.
