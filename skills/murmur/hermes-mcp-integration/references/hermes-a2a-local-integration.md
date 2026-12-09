# Hermes → Agent Zero local A2A integration

Use this reference when Hermes delegates agent-to-agent work to a local Agent Zero instance.

## Route choice

- Use A2A for agent-to-agent task delegation and replies.
- Use MCP when Hermes needs Agent Zero tools/resources rather than an agent conversation.
- Prefer the host-direct route when Hermes and Agent Zero share the machine, for example `http://127.0.0.1:5080/a2a/t-${AGENT_ZERO_TOKEN}`. Do not route local traffic through Cloudflare or another public reverse proxy unless public exposure is explicitly required.

## Legacy-card compatibility

Agent Zero installations using FastA2A may advertise protocol `0.2.x` and an internal card URL such as `http://localhost:8000`. Treat the card URL as untrusted endpoint metadata. Preserve the explicitly configured peer URL for the JSON-RPC call when the card is legacy; otherwise a container-local URL can replace the host-routable route.

For v0.2.x, send the legacy discriminated shape:

- JSON-RPC method: `message/send`
- message: `role: "user"`, `kind: "message"`
- text part: `{"kind":"text","text":"..."}`

Keep the normal v1 path unchanged (`SendMessage`, v1 message/part shape).

## Async completion

Legacy `message/send` can return a submitted task rather than the final answer. Submit once, capture the returned task ID, and poll `tasks/get` with bounded exponential backoff. Normalize `TASK_STATE_*` and legacy lower-case states before checking terminal states. Never resubmit the same user task in a polling loop.

## Verification gates

1. Discover the card and record protocol version without printing credentials.
2. Confirm the selected RPC URL is the configured direct route, not a card-advertised container-local route.
3. Run the focused A2A client tests, including v1 compatibility, v0.2 wire shape, and submitted-task polling.
4. Run one bounded live request that forbids tools/files/effects and require a terminal task result.
5. Separate transport/protocol evidence from Agent Zero model-provider evidence: an A2A `failed` task with a provider 401 proves the route reached Agent Zero but does not prove model readiness.
6. For R3 client changes, require an independent read-only candidate review; provider/model route failure or unavailable verifier evidence remains a blocker.

## Secret handling

Resolve token placeholders only inside the transport process. Diagnostics must report presence, placeholder state, and bounded metadata—not resolved URLs or token values. If a resolved token is emitted into logs or tool output, treat it as exposed, stop acceptance, and rotate it without copying the value into prompts, candidates, or reports.
