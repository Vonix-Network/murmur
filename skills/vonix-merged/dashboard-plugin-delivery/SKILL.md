---
name: dashboard-plugin-delivery
description: Build and verify Hermes dashboard plugins with live data, safe project metadata boundaries, and responsive browser evidence.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/dashboard-plugin-delivery sha256:da5a861b4af3357a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: created_by -->
# Dashboard Plugin Delivery

## Use when

Use for a Hermes Dashboard tab/pane/plugin that visualizes projects, sessions, files, agents, operations, or other system state. This covers plugin-backed dashboards, not standalone mock apps or Hermes Desktop-only plugins.

## Design boundary

1. Decide whether the UI needs **live protected state** before reading sources. Project paths, repository names, service topology, session data, and file metadata may be protected operational data. Route sensitive discovery through the approved elevated path; do not send it to a non-sensitive UI worker.
2. Expose a purpose-built metadata API, never arbitrary filesystem browsing. Pin approved roots, exclude hidden/credential paths, normalize paths, bound response sizes, and return only fields the UI needs.
3. Treat Cloudflare Access/Tunnel, DNS, authentication, or public exposure as a separate R3/R4 rollout. Plugin acceptance never authorizes exposure.

## Plugin shape

- Runtime plugin root: `~/.hermes/plugins/<name>/`
- Dashboard assets: `dashboard/manifest.json`, browser entry, optional CSS, optional `plugin_api.py`
- Agent-plugin marker: `plugin.yaml` (or equivalent) at the plugin root — **required** for `hermes plugins enable <name>`. Dashboard discovery scans `dashboard/manifest.json` even without it, but CLI enable fails with “Plugin '…' is not installed or bundled” until the marker exists. Migration leftovers often have assets + manifest only.
- Keep the manifest name, API namespace, and browser registration name identical.
- Enable through `plugins.enabled` (via `hermes plugins enable` or config write); backend API routers require a dashboard-server restart, while manifest discovery can be rescanned.
- Bundled examples: `plugins/kanban`, `plugins/hermes-achievements`, tests fixture `example-dashboard` — use them for manifest field shape, not as enablement authority.
- Never print or retain dashboard session tokens used for local endpoint verification.

## Build sequence

1. Write observable requirements: project/system model, user interaction model, allowed data roots, excluded paths, loading/error/empty states, desktop/mobile/a11y gates.
2. Implement a domain-specific visual metaphor. Do not substitute a generic node graph merely because the requirement says “universe” or “topology”; obtain a reference or interaction description when the visual target is ambiguous.
3. Build a browser plugin plus a narrow API. Include explicit provenance/read-only labels whenever rendering operational metadata.
4. Run static checks: manifest JSON, Python compile if applicable, browser JS syntax, registration-name match.
5. Verify dashboard discovery, asset route, plugin API route, and live browser route. Use the injected dashboard session header only in-memory for authenticated local probes.

## Live responsive QA — required before calling UI ready

Worker screenshots prove nothing if they capture an offline/error state.

1. Start temporary loopback backend and preview processes; verify both health endpoints; stop them after QA.
2. Test the built candidate at a real desktop viewport and a real mobile browser context (e.g. 390×844), not a desktop screenshot or CSS source review alone.
3. Record `scrollWidth == clientWidth`, console errors, and critical control rectangles (44px mobile targets where applicable).
4. Visually inspect success-state screenshots for clipping, wrap behavior, contrast, information density, and whether settings/filter panels obscure the primary content.
5. Any material mismatch is a rejected candidate followed by a successor pin—not a cosmetic footnote.

See `references/live-responsive-qa.md` for the compact loopback browser procedure.

## Pitfalls

- A functional SVG graph is not automatically the requested product experience.
- Do not claim a backend/API success state from screenshots made while the API was down.
- Do not leave temporary preview or backend processes running after verification.
- Do not let an implementation worker accept its own UI; parent reruns builds and browser QA on the exact candidate.
- Do not treat an external worker/provider outage as a code defect. Preserve its artifacts, record `E-PROVIDER`, and use an approved replacement at a task boundary with owner-visible reason.
- Do not confuse “on disk under `~/.hermes/plugins/`” with “enableable.” Missing `plugin.yaml` blocks CLI enable even when the tab assets are complete.
- Do not treat Hermes `display.skin` as a full web Dashboard SPA redesign. Skins cover CLI/TUI/desktop; holographic SPA work is frontend/build territory (and Opus 5 UI brief territory when a design_brief is warranted).

## Evidence packet

Record candidate pin/digest, changed paths, static checks, exact build/test output, endpoint and plugin-route results, desktop/mobile screenshots, browser console status, scope verification, unresolved items, and a no-effect attestation. Record acceptance separately from tunnel/DNS/Access deployment authority.
