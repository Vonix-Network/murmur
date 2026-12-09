<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Changelog discipline

A changelog is read by someone deciding whether to upgrade a live server. That is
the only lens that matters.

- **Symptom first, mechanism never.** `Anvil use was not logged at all` — not
  `Wired AnvilMenuMixin into the event gate`. The reader never sees class names.
- **One bullet = one thing the reader can observe.** If a bullet needs a semicolon
  to hold two facts, it is two bullets.
- **Only list a zero-value count if the reader cares.** `failed=0` on every line is
  noise; say it only when non-zero.
- **State who is affected.** A breaking change needs "if you use X, do Y" — an
  operator with 400 players needs to know if a restart is required before Friday.
- **Keep a `To be confirmed` section while work is in progress.** A changelog that
  reads complete mid-flight is a lie of omission. Label unreleased items and date
  the entry.

### Verification status must be visible

Mark each item with what has actually been proven:

```
FIXED              committed AND covered by a test that fails on the old code
NEEDS TEST         committed, no regression test yet
OPEN               confirmed defect, not fixed
NEW                capability that does not exist yet
```

A changelog that implies runtime proof it does not have is the single most damaging
documentation failure, because operators make irreversible decisions (upgrades,
migrations) on it. Ship the marker per item, not one blanket caveat at the top — a
single "not fully tested" header gets skimmed and every item then reads as done.
