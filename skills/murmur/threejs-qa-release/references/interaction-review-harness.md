# Interaction Review Harness

Use this when the request is to review gameplay functionality, workstation interactions, or graphics in a browser game. It complements the visual harness: the visual harness proves what a state looks like; this harness proves whether a player can reach and operate it.

## Procedure

1. Build and serve the production candidate locally, then open it in a headless browser with a remote-debugging endpoint.
2. Capture console, page, and network errors for the entire session.
3. Discover the game's existing test hooks before adding any. Prefer a stable hook that exposes station entry, player position, authoritative state, and projected workstation targets.
4. Drive the flow with real browser pointer events. Calling a game method directly proves state-machine support but does not prove pointer reachability.
5. After every pointer action, snapshot both authoritative state and rendered evidence. A state flag and the rendered result must agree before the interaction is called working.
6. Validate every required target against the canvas bounds. A projected target outside the viewport is an interaction blocker even when the underlying message handler is correct.
7. Capture orientation-sensitive controls from both sides of the object. Judge a counter terminal from the operator's side and the customer's side separately; a readable screen from one side proves only that side.
8. Confirm visual defects in source as well as pixels. Use source to identify the construction pattern behind the defect, but keep the finding grounded in the rendered screenshot.

## Interaction evidence to record

- Exact pointer sequence and target coordinates
- Canvas dimensions and whether each target lies inside them
- Authoritative state before and after each action
- Screenshot for every state where visual representation matters
- Console/page/network errors
- Orientation evidence from both relevant viewpoints

## Pitfalls

- **Do not equate a successful handler call with a playable interaction.** The server may accept a command while the required target is off-screen or occluded.
- **Do not trust state flags as visual proof.** If the state says an item is held but the render shows an empty hand or empty tool, record a state-to-render mismatch.
- **Do not judge orientation from one camera.** Check the operator and customer sides independently.
- **Do not use source geometry as a substitute for rendering.** Source can explain a defect; the screenshot proves the player sees it.
- **Do not treat passing unit tests as gameplay acceptance.** State-machine tests and browser interaction tests cover different failure layers.

## Harness shape

A minimal CDP harness needs: target discovery, `Page`/`Runtime`/`Log`/`Network` enablement, navigation, evaluation with `userGesture`, mouse press/release dispatch, screenshot capture, and a JSON report. Keep the harness in the project test directory and make it rerunnable against a configurable URL and CDP endpoint.
