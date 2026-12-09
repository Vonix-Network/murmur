# Zeon API surface (live as of 2026-11-02; re-verify on use)

All routes on `https://192.168.0.103:18443` with `Authorization: Bearer $ZEON_SERVER_TOKEN` (token in `~/.zeon/token.env`). Root requires the token. Read-only posture: `ZEON_WRITE_ALLOWED` unset.

## Settings

- `GET /api/settings` → `schema[]` of `{key, group, label, hint, kind, options}`, `providers.ids`, `providers.presets[]` (`{id, base_url, model, api_key_env}` — 5: inception, inceptionlabs, groq, openai, ollama), `values`, `effective`. The console renders generically from schema — a new whitelisted key appears with no frontend edit.
- `POST /api/settings` `{key, value}` / `DELETE /api/settings?key=` — persists into `~/.zeon/settings.conf`. `voice_engine` applies to the PROCESS ENV (legacy path) and needs a restart to take effect.
- `GET /api/settings/credentials` → `credentials[]` with `name`, `present` (never values).
- 26 editable keys: provider, api_key_env, model, vision_model, base_url, route_name, budget_usd, budget_day_usd, voice_engine, voice_name, stt_url, stt_model, tts_url, tts_model, tts_voice, write_allowed, shell_allowed, computer_use, allowed_roots, tools_denied, rate_limit, rate_window_secs, log_level, max_iterations, system_prompt_suffix.
- 12 credential slots (static `known_credential_names`, allow-list gated): GROQ_API_KEY, OPENAI_API_KEY, INCEPTION_API_KEY, ANTHROPIC_API_KEY, G0I_API_KEY, ELEVENLABS_API_KEY, ZEON_VOICE_KEY_ENV, ZEON_API_KEY, ZEON_MCP_PTERODACTYL_TOKEN, ZEON_MCP_PTERODACTYL2_TOKEN, ZEON_MCP_CURSEFORGE_TOKEN, ZEON_CURSEFORGE_API_KEY.

## Providers

- `GET/POST/DELETE /api/providers/endpoints` (DELETE `?id=`) → CRUD on `~/.zeon/endpoints.json`; GET returns `{endpoints, store, load_error, kinds}`. `kind` ∈ `anthropic | chat_completions | responses` — recorded for future wire protocols; runtime is OpenAI-compatible on every route today. Records are metadata only, never secrets.

## Voice

- `GET /api/voice/providers` → top keys `defaults / native_provider / readiness / stt / tts`. **No `revision` field.** readiness per direction: `{state, detail, credential:{present, source, masked_hint, reason}}`; states include `off`, `key_present`, `not_configured`. Per-direction `settings` now includes `stream` (bool, serde default `true`) — ElevenLabs uses `/stream` vs plain endpoint.
- `POST /api/voice/providers/settings` `{expected_revision: 0, settings: {direction, provider, enabled, model_id, voice_id, voice_name, language_code, output_format, stream, settings, credential: {env}}}` — writes the voice-runtime store. Does NOT configure the legacy speak path.
- `POST /api/voice/speak` `{text}` → `200 audio/mpeg` (~40–52KB, MPEG layer III) or `503` `{"code":"voice_not_configured"}`. Gated by the legacy `VoiceConfig::from_env` + `voice_engine` setting — configure BOTH stores for working TTS (see SKILL.md voice pitfall).

## Other

- `GET /api/graph` → `{nodes: [{id,label,kind,ext,depth,size,parent,degree}], edges, truncated}` (1,064 nodes / 1,063 edges live).
- `GET /api/memory`, `GET /api/skills` (empty/off), `GET /api/overview`, `GET /api/runtime`, `POST /api/memory/write` (write-gated), `POST /api/approvals/resolve`.

## Served root verification markers

`pane-providers`, `prov-presets`, `prov-keys`, `ep-add`, `r: 'providers'`, `data-prov-tab`, `prov-key-search`, `state.readiness`, `setbtn switch`, `id="d-providers"`, `data-open="providers"`, `GRAPH_LIVE_MS`, `.galaxy-detail .tag.live::before`, `app-sidebar`, `tb-sidebar`, `app-new-chat`, `bubble-in`, `min(720px`. Must be ABSENT: `#pure-hint`, `body.pure`, `#tb-pure`, `#stt-toggle`. Dynamic IDs (`graph-sel`, `cmdk`) appear only as JS assignments: `selBox.id = 'graph-sel'`, `box.id = 'cmdk'`, `pane-' + id + '-stamp'`.
