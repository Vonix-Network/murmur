# Local disposable test server and client-render triage

## Scope

Use when the owner requests a local “test server” and later wants client/server logs correlated. This is not a Pterodactyl operation.

## Local-server boundary

- Default “test server” to a locally launched disposable server on the current host unless the owner explicitly names an external panel or host.
- Pin candidate JAR hashes, working directory, port, world directory, Java/runtime identity, and log paths before launch.
- Use an isolated world copy and candidate-only process. Keep shutdown, cleanup, and rollback reversible.
- For owner-driven stress sessions, grant only the explicitly requested operator permission inside the disposable instance.
- Provide the connection address only after independently verifying the listener and route.
- Wait for the owner’s explicit “done” signal before final log collection and analysis.
- Correlate the owner’s activity window with server logs, tick/resource telemetry, crashes, and clean-shutdown state. Connection success or a running process is not health proof.

## Client-rendering symptom triage

Split visual symptoms into separate hypotheses:

1. client renderer/resource state;
2. server-authoritative gameplay/weather state;
3. input/UI state;
4. candidate-mod mixin ownership.

Inspect exact packaged JAR entries and mixin declarations for weather, precipitation, input, screen, renderer, model, and entity-state surfaces. A candidate that only targets unrelated client options, entity renderers, model/animation resource locations, or server scheduling is not directly implicated by source scope alone.

If the same weather works on a dedicated server or after relog while an integrated client fails, classify it as a client-path candidate until runtime evidence proves otherwise. At the symptom timestamp, capture client/server weather predicates, precipitation levels, dimension/position, renderer activity, and relevant entity behavior. A future defensive client mixin should be a separate compatibility candidate only after ownership is established, preserve upstream behavior, and remain removable when the owning mod fixes the defect.
