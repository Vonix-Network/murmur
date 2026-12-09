# Single-file static export (the "one HTML for a web agent" deliverable)

A request for the UI as one self-contained HTML file is a request for a **snapshot**,
not a second deployment. It is a design surface that a non-local agent can edit, and
it must say so on its face.

- **Derive the inline list from the page, never from a hand-kept array.** The builder
tends to be written once and then not updated as the page grows. A six-entry inline
list against a twelve-`<script>` page produces an export where the session manager,
the HUD, the panes and the pickers silently do not exist — the shell still paints,
so it reads as broken features rather than a missing file. Enumerate the page's own
`<script src>` and `<link rel="stylesheet">` tags in document order, and assert the
inlined count equals the discovered count at build time.
- **Snapshot every endpoint the UI actually calls, including the odd ones.** The chat
path is commonly not under the API prefix (`/v1/chat` beside `/api/*`), so a builder
that snapshots `/api/*` alone ships a file whose main action fails with "no data"
while every panel works. Grep the UI for its fetch targets, not for a prefix.
- **Self-identify as a snapshot at the point of failure, not only in a banner.** A
banner saying "captured data" while the composer raises `offline snapshot has no data
for /v1/chat` reads as a broken server. Name the unavailable action in the message.
- **Gate any fetch shim on the protocol.** A snapshot shim that overrides
`window.fetch` unconditionally makes the *same file* behave as a static snapshot even
when served over http with a live backend behind it, so the owner sees snapshot
errors against a working server. Wrap it in
`location.protocol === 'file:'` and, when served live, remove the snapshot banner —
but do that removal on `DOMContentLoaded`, because the banner element usually sits
far below the shim script and does not exist yet when it runs. A conditional that
executes against a not-yet-parsed element is a no-op you will only catch by
asserting the banner is gone, not by reading the code.
- **Verify the export by opening it from `file://`**, not by serving it. Confirm zero
external references, no console errors, every module present, and that the primary
visual (graph/canvas) actually painted rather than only mounted.

## Adopting a redesigned single-file UI the owner hands back

It is a **new candidate surface**, so diff its module set and behaviours against the
live one before installing. A redesign frequently carries a regression the live shell
had already fixed — re-apply those fixes rather than regressing the product to match
the prettier file, and say which fixes you re-applied.
