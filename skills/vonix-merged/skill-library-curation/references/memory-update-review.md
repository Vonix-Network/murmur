# Memory-update review

Use this reference when the owner asks to use, review, or account for memory changes from other chats.

## Procedure

1. Read the current `MEMORY.md` and `USER.md` through the memory read path before acting.
2. Treat those stores as current durable context, not proof of when or where an entry was created.
3. Apply relevant entries to the active task without rewriting them.
4. Call memory mutation only when the owner explicitly requests add, replace, or remove.
5. If the request is ambiguous, preserve the memory store and report the ambiguity.

## Reporting

State whether memory was read, whether it was changed, and which durable entries affected the decision. Never claim cross-chat provenance unless a source record supplies it.
