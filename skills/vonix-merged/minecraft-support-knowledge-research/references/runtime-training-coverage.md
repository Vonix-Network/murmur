# Runtime training and new-server coverage gate

Use this reference when an owner asks whether Nyx is trained/current on new Minecraft servers.

## Meaning of “trained”

Do not equate training with model fine-tuning. For Nyx, the operational claim is that the live support agent can retrieve current, approved, server-scoped knowledge. Prove all three layers:

1. **Source coverage:** the server is registered in `mc_servers` and has source-bound content or inventories keyed to its exact server/pack identity.
2. **Runtime wiring:** the live `veltsupport.service` MCP backend registers the retrieval tools required for the claim. A Python tool schema or stale documentation is not live registration proof.
3. **Retrieval:** fresh signed MCP probes using natural single-concept queries return the expected server-specific records. Source presence, article counts, process exit, or a generic health 200 are insufficient.

## Coverage matrix

For every target server, record exact counts (without selecting secret-bearing columns) for:

- approved `velt_wiki_articles` joined by `related_mc_server_id`;
- public `velt_mod_inventory` joined by `mc_server_id`;
- `velt_mc_items`, `velt_mc_recipes`, and `velt_mc_worldgen` joined by exact `pack_slug`/`pack_name`;
- the live MCP tool registry and the result of bounded wiki/mod/item/recipe probes.

Do not use slug-prefix guesses for wiki coverage. Wiki rows are keyed by `related_mc_server_id`; index tables use their own pack keys.

## Fail-closed conditions

Report **BLOCKED: knowledge coverage/runtime wiring** when any new server has zero required coverage, the backend says `unknown_tool` for an advertised retrieval tool, the wiki handler reports unavailable, or probes return no server-specific hits. Do not claim “properly trained” from a healthy service or an existing local staging pack.

## Safe completion report

Separate:

- reset evidence (active sessions/routes and backup path);
- service evidence (active state, MCP health, deterministic verification);
- knowledge evidence (per-server counts, registered tool names, probe results);
- blockers and owner actions.

Keep model/provider choreography out of the report unless it changes the decision. Never expose HMAC keys, signed URLs, or credential values.
