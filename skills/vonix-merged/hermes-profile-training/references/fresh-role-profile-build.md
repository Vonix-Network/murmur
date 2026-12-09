# Fresh role-profile build & deploy

Use when the owner says "build the profile and deploy it" for a role (researcher, specialist, worker) pinned to a model route — a durable profile, not a one-shot lane. "Delegate on <model>" = a background `hermes chat -q` lane; "build the profile" = the durable profile, whose doctrine can seed from that lane's output.

## Procedure

1. **Resolve the route first** (see hermes-model-routing): read provider blocks from the source profile config — api_mode, default_model, base_url, key presence only, never key values — enumerate the provider catalog and 1-token-completion-probe the exact model id. Reasoning models: probe with `max_tokens >= 256`; accept the marker only on `finish_reason: stop` with non-empty content.
2. **Create**: `hermes profile create <name> --description "..."` — fresh (no `--clone`) unless inheriting the source's config/skills is intended. Read-back: profile list row, wrapper alias, bundled-skills count.
3. **Wire the provider without printing secrets.** The fresh profile ships a template config whose `model.*` points at the default profile's route. Extract the target provider block from the source profile with a regex split on `^  <name>:` (the local python has no yaml module; do not pip-install for one edit), capture the api_key into a variable, and rewrite the destination so `model.default` / `model.provider` / `model.base_url` / `model.api_mode` / `model.api_key` all name the target route. Keep the template provider block as an explicit fallback. Read back redacted (mask api_key lines) and confirm key presence only.
4. **Seed SOUL.md**: `read_file` the whole existing file FIRST — the write guard refuses overwrite when the task only saw it via head/terminal; a fresh full read is the unlock. Then write role identity, operating doctrine (from verified research for this role), route facts, and boundaries.
5. **Seed MEMORY.md** (compact: identity, route + fallback, doctrine, knowledge-base pointers) and copy knowledge artifacts into `<profile>/work/...`.
6. **Verify deployment, not config**: `hermes profile show <name>` reads the pinned route; then a one-shot `hermes chat -q "<marker>" -p <name>` WITHOUT `-m`/`--provider` override — the marker reply proves the profile's default route works end to end.
7. **Register** in the orchestrator's coordination records (specialist registry + HANDOFF.md): name, route, probe evidence, boundaries, gateway status.

## Pitfalls

- The fresh profile's config carries the template route — pin ALL `model.*` keys, not only `providers.<name>`. A profile still defaulting to the template model is not "deployed on X".
- Provider keys live per-profile config; moving a route means moving the key programmatically. Never echo the value; never put credentials in SOUL/MEMORY/reports.
- Gateway "running" is not Discord-facing: a profile with no bot token is not guild-visible; wiring a token requires separate authority and a named purpose.
- Verify with the default-route probe, not config read-back: config lines are metadata; the marker is transport truth.
- Keep the source profile's fallback provider block when the target route can exhaust — a named fallback beats an offline profile.
