<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## JSON null will not deserialize into a bare `Vec`, and the whole array dies

Serde rejects `null` for `Vec<T>`, and the rejection is **all-or-nothing**: one
null field poisons the entire enclosing array, which then falls back to the
default empty vec. Measured on this bot's ticket panel — `staff_role_ids: null`
and `form: null` are the normal stored shape for buttons without those values, so
`buttons` deserialized to `[]`, the panel looked correctly configured in the
database, and every click returned **`button_out_of_range`**.

- Any `Vec<T>` read from a live JSON column needs
  `#[serde(default, deserialize_with = "null_as_empty_vec")]`, where the helper
  does `Option::deserialize(d)? .unwrap_or_default()`.
- **Prove it against the real row, not a fixture you wrote.** Pull the actual
  column (`SELECT buttons FROM …`) and parse that exact string in a test or a
  one-shot `examples/` binary. A hand-written fixture omits the nulls that cause
  the failure.
- The error names the *last* consumer, not the cause: a downstream range/bounds
  error on a parsed collection almost always means the collection failed to parse
  and silently became empty. Check the count before debugging indices.
