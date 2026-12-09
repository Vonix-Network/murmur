# The review lane: propose, never apply

Nyx does **not** learn. A public user must never write what Nyx later treats as
curated reference data, so `vonix_note_learn` stays out of the allowlist and out of
`_DEFAULTS.allowed_tools` — an unimplemented grant is standing permission for a
capability that could be wired in later without review.

Improvement instead comes from `nyx-review.py`: a systemd oneshot on an hourly timer
(`nyx-review.timer`) that reads the turn log and emits **proposals only** to
`/var/log/nyx/review-latest.md` + `review-proposals.jsonl`. It cannot write policy,
tools, the allowlist, or knowledge; only `/var/log/nyx` is in `ReadWritePaths`.

## Two traps, both found by running it

- **Provenance, or the lane plans fiction.** Synthetic rows outnumbered real ones
  (178:224) in the "live" turn log, so the first review proposed work drawn from
  `q1`, `Alice` and eval cases. Isolate at the WRITER (`NYX_TURN_LOG` per lane:
  probe, eval, admin) **and** stamp `NYX_TURN_SOURCE` so any reader can tell them
  apart. Rows with no source are unattributed: count them and set them aside, never
  treat them as player questions. Also: never let a zero-data window report
  "healthy" — "no attributable traffic yet" is the honest reading.
- **A keyword screen on proposals is too blunt.** Refusing any proposal containing
  "allowlist" dropped a legitimate one whose text said "without changing the
  allowlist". Check for a negation window before the term, so a MENTION survives and
  an actual request to weaken a control is still refused.
