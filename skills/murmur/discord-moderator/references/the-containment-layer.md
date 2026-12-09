<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## The containment layer

A type mismatch is unavoidable to find; a process death is not acceptable. Wrap
dispatch so a panic is one dropped event:

```rust
let fut = std::panic::AssertUnwindSafe(dispatch(&app, ev));
if futures_util::FutureExt::catch_unwind(fut).await.is_err() {
    tracing::error!(event = label, "handler panicked; event dropped");
}
```

The label must name the event class (`interaction`, `message_create`,
`reaction_add`, …), because the panic message itself only names a column index.

This is a containment layer, not a substitute for the type gate: a dropped event
is better than an outage, and still wrong.

# Ticket channel rename recipe

This reference captures the validated legacy-channel reconciliation pattern for the in-house Venary bot.
