# Reference-video comparison worksheet

Use this when interface videos or screenshots are supplied as design references for a consolefied social/community rebuild.

## 1. Identify the reference

Record:

- exact URL or asset path;
- title, creator/source, and publication date when available;
- concept/prototype, shipped product, or uncertain status;
- visible version/build information;
- what is directly observed versus inferred.

A concept reel can establish visual direction but cannot prove shipped behavior. A shipped product can establish interaction behavior but should not be treated as a license to copy its branding or content model.

## 2. Inspect visual evidence

When video visuals matter, metadata/transcript alone is insufficient. Use a bounded workflow:

```text
resolve metadata
→ download a small video rendition
→ sample frames at regular intervals
→ create contact sheets
→ inspect focused frames for small labels and control states
```

Keep the sampled artifact disposable and record the timestamps/frame range used. If transcript credentials or captions are unavailable, do not invent spoken content; continue with verified metadata and visual frames or mark narration unavailable.

## 3. Comparison matrix

| Dimension | Reference observation | Target-product analogue | Deliberate difference | Evidence |
|---|---|---|---|---|
| Top-level navigation |  |  |  |  |
| Selection/focus |  |  |  |  |
| Content hierarchy |  |  |  |  |
| Identity/presence |  |  |  |  |
| Guide/overlay |  |  |  |  |
| Motion/transition |  |  |  |  |
| Theme/typography |  |  |  |  |
| Controller/keyboard |  |  |  |  |
| Live data/state |  |  |  |  |

Use separate rows for concept and shipped references when they disagree. Prefer a concise conclusion such as: “visual metaphor from A; interaction grammar from B; product behavior remains target-specific.”

## 4. Reconcile with the beta

After studying the reference, inspect the target's real boundary:

- public beta page and named routes;
- vhost/proxy and service target;
- current release pointer and rollback boundary;
- route aliases and deep-link behavior;
- source shell, router, focus/input code, API wrapper, and page controller;
- authenticated, guest, unavailable, and empty states;
- screenshots/browser interaction evidence when available.

Do not treat a hostname, HTTP 200, active process, source file, or worker description as proof of complete visual or product behavior.

## 5. Findings format

Report in this order:

1. **What the references actually show** — concrete observations.
2. **What was borrowed** — interaction grammar or visual principle.
3. **What changed for the target product** — target nouns, data, permissions, and routes.
4. **What remains intentionally different** — branding, identity, content, or safety decisions.
5. **Evidence** — exact files, commands, URLs/assets, timestamps, and unresolved limits.

Keep facts, inferences, recommendations, and unavailable evidence labeled separately.