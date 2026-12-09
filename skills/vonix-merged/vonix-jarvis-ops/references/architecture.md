# Jarvis plugin architecture

Use this map to inspect the current source; it is not evidence that a module is installed or loaded. Retired standalone Node files and launcher flags are lineage only.

## Source boundaries

- `plugin.yaml` and `__init__.py`: agent-plugin declaration and registration. Inspect the variant: a full agent toolset and a dashboard-only installation have different exposure.
- `dashboard/manifest.json`: dashboard discovery, tab, assets and backend entry.
- `dashboard/plugin_api.py`: authenticated HTTP/SSE adapter to the engine.
- `dashboard/dist/boot.js`: Jarvis-scoped fetch/event transport and asset loading; never a global fetch patch.
- `dashboard/dist/ui/`: composer, session chooser, rendering and speech controls shared by dashboard-tab and standalone-page hosts.
- `engine/config.py`: profile/data binding and configuration/credential resolution. Inspect defaults and fallbacks before a profile move.
- `engine/voice_sessions.py`: native selected-session attach, submit, event correlation and generation-fenced controls.
- `engine/hermes_sessions.py`: read-only metadata/transcript browsing with caller-appropriate profile scope.
- `engine/hermes_threads.py` and `engine/brain.py`: app-owned/legacy talk lane; do not mistake it for the selected session's native owner.
- Other `engine/` modules implement fleet, graph, research, screen, speech, skills and app-local state. Inspect actual functions and side effects rather than assuming every variant uses every lane.
- Runtime `.cache` and profile secrets/session stores are data, not source or deployment payloads.

## Selected-session request path

1. The authenticated operator selects a registered local profile/session.
2. The tab stores identifiers in `sessionStorage`; another tab retains its own selection.
3. The server discovers that profile's existing gateway endpoint and forwards the verified caller subject.
4. `session.resume` attaches and returns the native canonical identity/history. It does not submit work.
5. An explicit composer/voice turn invokes `prompt.submit` on that owner. Native policy, model, tools, queue and transcript persistence remain there.
6. The adapter correlates its own admission's events and answers controls only against the live prompt and generation. Lost receipts/gaps produce an unknown outcome, not an automatic retry.

Messaging-origin delivery remains a native adapter behavior. A viewer-submitted Discord turn may be delivered to the original conversation; configure/report the intended delivery rather than equating attachment with private output. Native read-only or unowned-history refusals remain authoritative.

## New app-owned conversation path

The conversational brain may have its own fast model and plugin tools for a genuinely new app conversation. Keep stable persona and authoritative host notice separate from volatile state/history for prefix-cache consistency. Persist atomically per turn and materialize new threads lazily. Do not use that lane as a silent fallback after a selected native session refuses or becomes unreachable.

## Profile installation map

Resolve these independently: source lineage → plugin install directory → enablement → serving profile/home → data/config/provider home → auth realm → selected native session owner. A folder copy changes only the install directory.

Inspect `HERMES_HOME`, `JARVIS_PROFILE`, `PROFILE_NAME`, `PROFILE_DIR` and cache override behavior in isolated tests. Include wrong/unset bindings and sibling/default credential decoys. A new profile must not silently consume old caches or provider keys. A profile dropdown does not create authentication for the new host.

Secondary-profile hosting needs its own check of streaming and verified-principal forwarding. Manifest discovery, API routing, buffered request forwarding and long-running native/SSE controls are separate capabilities.

## Optional fleet lane

Inspect `engine/agents.py` and current Hermes help for the spawn/resume contract; do not reuse retired CLI flags without a successful bounded probe. Fleet-worker profile is separate from the profile owning a selected conversation. Keep child sessions and environment distinct from the parent, enforce configured concurrency, and stop only owned child trees.

Steering requires a run generation before termination, process-tree control, same-session continuation and an accurate delivery receipt. Reconcile registry status with child liveness and activity; cached `running` is not proof of execution.

## Speech lane

Native provider support and profile configuration come before custom adapters. The browser sends only the intended spoken text to the selected authenticated route; keys stay on the server. Settings must reach the actual request, with visible fallback and real playback lifecycle handling. Do not send another dashboard page's speech through a lingering Jarvis hook.

Use `voice-first-assistant-ui` and its `references/server-speech-relay.md` for provider setup, catalog/auth diagnostics, ElevenLabs wire differences and the distinction between catalog access, synthesis and user-path playback.
