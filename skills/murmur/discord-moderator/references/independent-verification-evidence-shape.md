<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Independent verification evidence shape

The verifier should inspect only a pinned candidate, the immutable rollback dump, and a live read-back artifact. It should check:

- candidate digest matches the exact expected digest;
- first eight ticket objects equal the rollback baseline in order;
- live ticket array equals the intended baseline transformation;
- semantic server coverage is exactly one per authoritative roster entry;
- original 12 role tuples are preserved in order;
- all authoritative role IDs occur exactly once;
- no unrelated rows/columns are changed.

A rejected verifier result is preserved as evidence; issue a successor pin with `supersedes_pin_digest` and explain the correction.
