# Console-world candidate threshold

Use this reference when an owner says a social product feels like a keyboard-navigable website, dashboard, or imitation console rather than a place they inhabit.

## Required response

Treat that feedback as an architecture correction, not a styling issue:

1. Stop extending the old shell for the new direction.
2. Create a separate, reversible candidate workspace from a pinned base or clean bootstrap.
3. Define a persistent world model before implementing cards or feeds: arrival/orientation, destinations or districts, landmark hierarchy, selection ownership, transitions, system overlays, and return-to-context behavior.
4. Use the product's own nouns, identity, content, and social contracts. References may inform interaction grammar and spatial metaphor but must not be copied literally.
5. Keep backend/auth/live-data integration behind an explicit adapter seam when the owner defers it. Synthetic content must be labeled `PREVIEW`, `EXAMPLE`, or equivalent and must not imply live users, presence, counts, or completed multiplayer behavior.
6. Make controller input first-class, but do not confuse Gamepad API support with a console experience. Selection needs spatial composition, foreground emphasis, deliberate transitions, persistent orientation, and an intentional Guide/system layer.
7. Preserve keyboard, pointer, touch, reduced-motion, and sound-off access as compatibility paths without allowing them to define the product's mental model.

## Acceptance questions

A candidate is not a console-world rebuild if the answer is yes to any of these:

- Is the old feed/dashboard information architecture still the primary mental model?
- Are districts only renamed routes or tab labels with no spatial identity?
- Does focus movement merely imitate browser tab order?
- Can the user not tell where they are, what is nearby, or how to return to the prior world context?
- Does the prototype imply live backend behavior that was not implemented?
- Is the primary proof only a polished homepage or screenshot?

## Evidence to require

Record the candidate pin, fresh source manifest, route/state inventory, deterministic input tests, build/test output, and independent read-only review. If visual browser or hardware checks are unavailable, record those as residuals rather than claiming them. Keep publication, backend integration, authentication, and production effects as separate owner-authorized work.
