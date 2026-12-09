# Dashboard plugin lifecycle diagnostics

Use this when a Dashboard plugin appears briefly, a flowchart/map disappears, or the final surface differs from the first paint.

## Evidence sequence

1. Inspect the server HTML. Native Dashboard pages commonly return an empty `#root`; the visible UI is React-rendered, not server HTML.
2. Trace the host shell before inspecting the plugin. Record URL/path, `document.readyState`, root child count, plugin script/link count, `data-chat-active`, and the visible text at short intervals after `commit`.
3. Trace `/api/dashboard/plugins` and the plugin asset requests. The host may fetch manifests, inject plugin CSS and async scripts under `/dashboard-plugins/<name>/`, then wait for registration through `window.__HERMES_PLUGINS__`.
4. Trace plugin-owned API requests separately. A snapshot/API completion can precede or follow the rendering-library load.
5. Inspect mutually exclusive render branches and initial state. A common pattern is `viewMode = "2d"` followed by an async Three/WebGL probe that calls `setViewMode("3d")`; the 2D map is then replaced rather than retained.
6. Distinguish route identity from visual resemblance. A flowchart-like atlas is not the Chat page. Confirm the actual path and a route marker such as `data-chat-active`, then inspect whether the plugin surface marker exists.
7. Capture exact switch timing without introducing observer delay. DOM/evaluate samples should be collected without a screenshot at every point; screenshots can be taken only at selected checkpoints because capture itself changes timing.

## Interpretation

- Empty root → host shell → plugin loading → final plugin surface usually indicates normal async bootstrap, not data fabrication.
- A genuine chat surface should be proven by the `/chat` route or a positive chat-active marker, not by a chat-shaped layout.
- If a real 2D map is replaced by a 3D canvas after a WebGL/library probe, report it as a UX transition. The 2D and 3D views may still share the same validated snapshot.
- Treat a jarring replacement as a design defect even when technically correct. Prefer a persistent 2D overview/minimap or an explicit user-controlled transition so spatial orientation is not lost.

## Verification contract

Record: candidate/live asset identity, route, host/plugin request ordering, exact state markers, API status, console/page errors, and the final render branch. Do not claim a lifecycle root cause from a screenshot alone, and do not call the Chat page involved unless the route or marker proves it.