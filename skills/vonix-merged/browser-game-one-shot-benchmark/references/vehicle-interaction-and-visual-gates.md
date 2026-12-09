# Vehicle interaction and visual gates

Use this recipe for a browser-game vehicle or embodied-player slice. It is a
functional smoke gate plus a separate pixel-review gate; neither substitutes
for the other.

## 1. Freeze and inspect

- Record the candidate commit/tree, mutable save or world-state path, and its
  hash before opening the browser.
- Search the shared message types, client movement sender, server move handler,
  presence/broadcast transform, scene rig, input handler, HUD telemetry, and
  collision-space builder before editing.
- Define the observable contract: enter prompt, seated pose, movement delta,
  speed bounds, exit placement, parked collision, server discriminator, and
  visual window/occlusion requirements.

## 2. Implement the complete seam

- Define a narrow vehicle discriminator in the shared protocol; reject every
  value outside the allowlist at the server boundary.
- Propagate the validated discriminator through the client sender and server
  transform/broadcast so remote clients can render the same class.
- Build one reusable rig factory with class-specific dimensions and authored
  subparts. Keep glass depth-write-safe and keep the seated avatar's local
  position below the roof and inside the cabin envelope.
- Make enter/exit idempotent. Hide only presentation that should disappear
  while seated (such as a world nameplate), preserve the avatar body for
  through-window visibility, and provide a safe nearby exit point.
- Add the active vehicle to neither the parked-obstacle set nor its own
  inflated walk-space envelope. Test the obstacle math at the spawn position;
  a solver returning its exact start point is a collision diagnostic, not a
  failed throttle input.

## 3. Run deterministic gates first

Run the repository's lint, type/build, focused tests, complete relevant suite,
and diff check. Read the diff against the allowed paths. Keep the development
preview on the requested host interface and verify its health endpoint, but do
not treat health as gameplay evidence.

## 4. Exercise the real browser path

Use the project's browser harness or a raw browser-protocol harness. The probe
must:

1. open the exact owner URL and wait for the app to settle;
2. record initial position, vehicle prompt, and page/runtime errors;
3. approach the vehicle using real keyboard or pointer events;
4. enter through the real key/button and assert the prompt changes to `Exit`;
5. hold throttle/steering long enough to assert position changes and speed stays
   within the class bound;
6. exit through the real key/button and assert the `Enter` prompt returns and
   the exit position is outside the vehicle collider;
7. assert zero new browser/runtime errors and save a compact JSON result.

If the probe times out, shorten it into bounded phases and print state after
 each phase; never convert a timeout or missing prompt into a success claim.
Probe a parked vehicle separately to prove it blocks walking without proving
that the active vehicle can move.

## 5. Run the pixel gate separately

Capture the exact post-entry frame and label its candidate URL, route, viewport,
and state. Review the actual pixels for:

- player visible behind the windshield/side glass;
- head, torso, limbs, and nameplate not overflowing through roof/body;
- window ordering and opacity that do not hide the player completely;
- wheel/body contact with the road and no floating or severe clipping;
- HUD controls not covering the vehicle prompt or camera controls.

Record functional, pixel-grounded, and unverified properties separately. If the
vision route fails, preserve the screenshot and report the pixel properties as
unverified; do not infer them from source geometry, DOM state, or a successful
enter/drive probe.

## 6. Restore and close the candidate

Restore the mutable world/save fixture and compare its hash to the pre-probe
hash. Re-run the small post-probe health/readback check. Update the project
state/decision records with the exact commands, observed positions, errors,
limitations, and artifact path. Commit only the verified owned paths, push the
branch when authorized, and read back the exact remote ref before reporting the
slice complete.

## Failure interpretation

- Prompt never appears: inspect spawn/approach geometry and proximity gating;
  do not widen the gate blindly before checking the shared collision space.
- Enter succeeds but movement delta is zero: test whether the active vehicle is
  still included in the inflated obstacle set before changing speed/input code.
- Player is absent from the screenshot: distinguish hidden avatar presentation,
  opaque/depth-writing glass, camera angle, and actual cabin placement; source
  dimensions are hypotheses until pixels confirm the result.
- Browser smoke passes but pixel review is unavailable: functional candidate
  evidence is valid only for the tested contract; visual acceptance remains
  open and must be named as such.
