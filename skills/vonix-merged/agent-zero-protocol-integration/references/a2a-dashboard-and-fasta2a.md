# A2A dashboard visibility and current FastA2A wire behavior

## Dashboard/session boundary

An A2A `message/send` call may create a protocol task in a **temporary context**. Agent Zero can process it and expose it through `tasks/get` while the task remains absent from the Agent Zero Web UI conversation/project list. The server log may identify this as a “new temporary context.”

Treat these as separate gates:

1. transport/authentication works;
2. the A2A task was accepted and has a task/context ID;
3. the task completed and its artifact paths were read back;
4. the work is visible in a dashboard chat/project session.

A pass on the first three does not prove the fourth. If dashboard visibility is an owner requirement, submit through a normal Agent Zero Web UI project/chat or an approved host-bridge path. Do not promise that a protocol task will appear in the dashboard. If no attached browser/UI session exists, report the visibility limitation and preserve the task ID, context ID, and workspace paths instead of creating a duplicate task.

## Current Agent Zero FastA2A compatibility note

Some current Agent Zero deployments expose a tokenized POST-only A2A route without a working standard Agent Card GET route. A root GET can return `405`, and a standard Agent Card path can return `404`, while the JSON-RPC task endpoint still works. Record the exact observed route behavior; do not treat a missing card path as permission to guess a different endpoint or disclose a token.

The working wire form observed for a FastA2A deployment was JSON-RPC:

- `method: "message/send"` with `params.message.kind: "message"`, `params.message.role`, `params.message.parts`, and camelCase `params.message.messageId`;
- `params.configuration.acceptedOutputModes` (camelCase) and `blocking`;
- `tasks/get` with `params.id` for status polling.

The plain convenience body `{"message":"..."}` and snake_case wire fields were rejected by that deployment. This is version-specific compatibility evidence, not a universal A2A contract; inspect the live adapter/schema before documenting a different deployment.

## Safe delegation pattern

- Use a no-effect capability probe before sending repository work.
- For containerized Agent Zero, confirm whether the peer can see the canonical host checkout. A healthy A2A response does not imply host filesystem or host-terminal access.
- If host access is absent, stage a read-only, bounded snapshot into the Agent Zero mounted workspace and include a manifest/hash plus a strict no-write brief.
- Poll the exact task ID; do not launch a duplicate merely because the task is not visible in the dashboard.
- Read back the requested artifact files independently. A worker response is advisory candidate evidence, not Hermes acceptance.
