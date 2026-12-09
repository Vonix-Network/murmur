<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Brief by enumeration, not description

A brief that *describes* the desired outcome lets a worker satisfy the words while destroying
the thing you wanted preserved. "Reuse the voice orb and voice mode" was read as "render the
canvas", and a rebuilt screen dropped nine controls the voice engine binds to — the engine
loaded, the UI looked plausible, and voice silently stopped working.

When any part of the target must survive unchanged, **enumerate it**:

- List the exact files that are in scope as *verbatim ports* and say `byte-identical`
  (`cmp` them afterwards and report the result).
- List the exact element IDs, routes, or exported symbols that must exist afterwards. A
  worker cannot infer that `#btn-mic`, `#followup-toggle` and a `#menu-*` group are load-
  bearing; if the id is not in the brief, it is not protected.
- State the mechanism: "`zeon-voice.js` binds these ids at load; a screen that renders the
  canvas without them loads the engine and does nothing." A consequence the worker can
  verify is harder to hand-wave than a prohibition.
- Separate "restyle" from "restructure" explicitly. If only visual treatment may change,
  say the DOM is frozen.
