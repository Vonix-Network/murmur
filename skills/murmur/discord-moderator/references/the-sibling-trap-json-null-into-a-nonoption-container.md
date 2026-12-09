<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## The sibling trap: JSON `null` into a non-`Option` container

Type fidelity is not only about SQL. The same all-or-nothing decode failure happens
in serde when a live JSON column stores `null` for an empty list:

```json
{"label": "General Tickets", "staff_role_ids": null, "form": null}
```

A bare `Vec<String>` / `Vec<FormField>` **cannot** deserialize `null`, and serde
rejects the enclosing struct — so a `Vec<PanelButton>` built from that array
becomes `[]`. The row is correctly configured in the database, the panel renders,
and every click returns `button_out_of_range` because the button list is empty.

This is the JSON twin of the int4/i64 panic: a silent type assumption that
manifests as a domain error far from its cause.

```rust
fn null_as_empty_vec<'de, D, T>(d: D) -> Result<Vec<T>, D::Error>
where D: serde::Deserializer<'de>, T: serde::Deserialize<'de>
{
    Ok(Option::<Vec<T>>::deserialize(d)?.unwrap_or_default())
}
```

- Apply `#[serde(default, deserialize_with = "null_as_empty_vec")]` to **every**
  `Vec<T>` read from a live JSON column until you have seen the real value.
- **Bound the damage from an empty collection.** A downstream bounds/range error
  (`out_of_range`, `index out of bounds`, `no such item`) on a parsed collection
  almost always means the collection failed to parse. Log the parsed length at the
  point of use so an empty list is visible rather than inferred.
