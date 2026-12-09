# Porting a playable artifact to a native engine (Godot/Unity)

Depth for the engine-port lane. Read this when the owner asks to move a working
web playable artifact onto a game engine.

## Decide the architecture first — this is the whole risk

**Keep the existing authoritative server; make the new engine a thin client.**

Porting the rules a second time risks the port silently diverging from the
tested engine, and nothing in the port's own tests will detect the divergence
because both sides are self-consistent. The durable assets are:

- the data set (JSON, engine-agnostic — survives untouched)
- the rules module (survives, and stays the source of truth)
- the account/persistence layer (survives)
- the test suites (survive, and become the equivalence oracle)
- the rendered art and prompt pack (survive)

What does **not** survive is the presentation layer — which is exactly the thing
the owner rejected. Quote those counts before committing, so the owner sees the
port as "keep the backend, rebuild the front" rather than "start over".

Port the logic into the target language anyway when offline/practice play needs
it, but treat it as a *second* implementation that must **prove equivalence**,
never as the new authority.

## Port from the tested implementation, not the design doc

The design doc describes intent. The tested engine encodes the behaviours that
were debugged — duration semantics, tick timing, resolution priority, the
specific turn on which a timed effect expires. Re-deriving from prose
reintroduces every bug that was already fixed.

Prove a faithful port with a **parallel suite in the target language** that
matches or exceeds the original's check count, and run it yourself. A clean
compile proves nothing; a port that scores higher than the original is a good
sign it ported the fixed semantics rather than the naive reading.

Include the adversarial cases, not just the happy path: end-step-vs-deck-out
priority, a knockout on the turn a deck would empty, a status that can win the
game, index-validation edge cases, and hidden-information filtering.

## Lane split

Three lanes are naturally disjoint:

| Lane | Owns | Gate |
|---|---|---|
| Logic | engine + headless tests | run the suite, paste the count |
| Presentation | scenes/layout + UI scripts | headless smoke: node counts, positions, overlap |
| Transport | socket client + its tests | end-to-end against the LIVE server |

Rules that make the split safe:

- A **forbidden list** in every brief naming the other lanes' directories, in
  both directions.
- **Pre-stage everything shared before dispatch**: engine binary installed,
  data exported to a consumable file, assets imported, project config written,
  baseline committed. Otherwise two lanes fight over the same setup files.
- Define the **interface as plain data**, not imported types. A presentation
  lane must not import the logic lane's classes at parse time (they may not
  exist yet); have it accept a dictionary and document the exact keys in its
  report so the lanes can be joined afterwards.
- The **transport lane is the one you can fully verify yourself**, because it
  talks to the running server. Budget your own verification time there.

## Headless engines with a dummy renderer cannot screenshot

Some engines only obtain a real GPU context alongside a display server, and
installing one may require interactive sudo that is unavailable. When true:

- Say so **in the brief**, up front, so no lane burns its run trying to force a
  screenshot the environment cannot produce.
- Require **structural verification** instead: instantiate a synthetic state,
  print the node tree, computed positions and bounding boxes, and assert zero
  overlap at each target viewport. Layout bugs (overlap, clipping, off-screen
  rows) are catchable this way; shading, material and animation are not.
- **State plainly that appearance is unverified** and that the owner must open
  the project in the engine's editor. Never let a structural pass be reported —
  or accepted — as a visual one.
- Distinct exit-time noise from a dummy renderer (allocations leaked, resources
  still in use) is normal. Judge a headless run by the absence of script/parse
  errors, not by the exit log.

## Spend a second provider on review, not a fourth builder

Three build lanes on one provider share that provider's blind spots. Reserve a
**different** provider's CLI for a read-only review of the port. That is the
only reliable way to catch a systematic misunderstanding of the target
language, and it is a review lane, not another writer.

## Asset hygiene that only bites on the target platform

A loader written in the source language may tolerate assets the target engine's
importer rejects. Check the actual bytes, not the extension:

```python
# files whose CONTENT disagrees with their extension
for f in glob('*.png'):
    if open(f,'rb').read(3) == b'\xff\xd8\xff':
        print('JPEG bytes under a .png name:', f)
```

Transcode them in place. Also scan for generator watermarks in the bottom
corner of every asset before shipping a set — a foreign watermark means that
file did not come from the intended pipeline and needs re-rendering.
