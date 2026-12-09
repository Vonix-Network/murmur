<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Never run an already-formatted string through a number formatter

`NaN` on a stat card is almost always a formatting-layer type error, not a data
error. A shared `kpi(label, value)` helper that ran every value through
`Number(v).toLocaleString()` turned the already-formatted strings `"$25.00"` and
`"4/4"` into `NaN`, while the underlying totals were correct.

```js
const text = typeof value === "number" ? fmtNum(value) : String(value ?? "—");
```

- **A shared formatter must accept both raw and pre-formatted values**, or every
  caller with a currency/ratio string loses them.
- When one card shows `NaN` and its siblings are fine, suspect the value's TYPE
  before the query. Check the API response first: if the number is right in JSON,
  the bug is in the renderer.
