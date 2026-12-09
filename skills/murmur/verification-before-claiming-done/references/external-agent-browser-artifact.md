# External-agent browser artifact verification

Use this reference when a coding CLI or delegated worker creates a visual, HTML, canvas, WebGL, or browser artifact.

## Procedure

1. Launch the worker with an explicit absolute working directory and an allowlisted output path. A prompt saying "current workspace" does not enforce process cwd.
2. After the worker exits, independently verify the actual path, file scope, byte size, and SHA-256. Check for unintended files in the process cwd and sibling/root directories.
3. Inspect the real artifact, not the worker's report: parse HTML, extract inline JavaScript for a syntax check, and verify required selectors, runtime hooks, and dependency mode.
4. Open the exact `file://` or deployed user path in a headless browser. Wait for initialization, capture a screenshot, and inspect the rendered pixels. Require an explicit positive runtime marker or visible non-fallback state.
5. Record separate evidence for static wiring, runtime rendering, and interaction replay. Source handlers do not prove clicks, drag, zoom, pause, or keyboard controls work; a screenshot does not prove those events unless replayed.
6. For graphics, record WebGL/canvas initialization, animation-loop evidence, visible fallback state, dependency mode (vendored versus CDN), and browser stderr separately. Treat software-WebGL/performance warnings as environment evidence unless the page visibly fails.
7. If the worker writes outside scope, preserve the raw path and hash, relocate only the generated artifact when ownership is clear, verify the original path is gone or unchanged as intended, and report the scope violation. Never silently leave the out-of-scope copy behind.

## Acceptance boundary

A visually successful screenshot proves rendered appearance at one moment. It does not prove production readiness, offline operation, interaction correctness, accessibility, performance under load, or clean worker scope. Report each unrun property as unverified.
