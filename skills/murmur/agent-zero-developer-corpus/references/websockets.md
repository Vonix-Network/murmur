# WebSocket maintenance handoff

Source: `docs/developer/websockets.md` in `agent0ai/agent-zero`.

## Authority

The local page is only a handoff. Use DeepWiki for source-linked WebSocket architecture, then inspect the current source revision.

## Starting points

- `helpers/ws.py`
- `helpers/ws_manager.py`
- `api/ws_*.py`
- `webui/js/websocket.js`
- WebSocket pages in DeepWiki for Agent Zero

## Invariants to preserve

- Keep authentication and CSRF checks intact.
- Keep payloads JSON-serializable.
- Prefer small, named events over large catch-all events.
- Test reconnects, timeouts, and duplicate deliveries.
- Document user-facing behavior in the relevant guide, not in this protocol handoff.

## Change procedure

1. Identify the exact event, endpoint, client, and manager paths involved.
2. Inspect the current source and DeepWiki explanation.
3. Define the event schema and duplicate/reconnect behavior before editing.
4. Add focused server and client tests where the repository supports them.
5. Exercise authentication, CSRF, reconnect, timeout, and duplicate-delivery paths.
6. Verify the changed candidate against a fresh runtime path and read back observed events.

## Stop conditions

Stop if the event contract is inferred only from the handoff page, if authentication/CSRF behavior is unclear, or if duplicate delivery and reconnect behavior cannot be tested.
