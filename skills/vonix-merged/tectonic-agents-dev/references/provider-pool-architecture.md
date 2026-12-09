# AI Provider Pool Architecture (2026-07-17)
# Migrations 0033 (schema) + 0034 (pool redesign). Next migration = 0036.

## Three-Layer Model

```
ai_provider_types          ← "what kind of provider" (GLOBAL, SELECT to tecton_app)
  id, name UNIQUE, display_name, base_url, default_api_protocol, is_preset, enabled

  6 presets seeded:
    openai     → base_url=NULL,                          openai_chat
    openrouter → base_url=https://openrouter.ai/api/v1,  openai_chat
    vultr      → base_url=https://api.vultrinference.com/v1, openai_chat
    anthropic  → base_url=NULL,                          anthropic_messages
    codex      → base_url=NULL,                          openai_responses
    custom     → base_url=NULL (admin sets it),          openai_chat

ai_provider_accounts       ← "actual API keys in the pool" (NO SELECT grant to tecton_app!)
  id, provider_type_id FK CASCADE, label, key_enc bytea, weight int, enabled bool,
  last_error text (NULL = healthy), last_used_at, UNIQUE(provider_type_id, label)

ai_models                  ← "model config" (GLOBAL, SELECT to tecton_app)
  id, model_id UNIQUE, display_name, provider_type_id FK SET NULL,
  api_protocol (CHECK IN openai_chat|openai_responses|anthropic_messages),
  input/output/cache_read/cache_write _per_mtok,
  fallback_model_id → self ref ON DELETE SET NULL,
  fallback_model_id_2 → self ref ON DELETE SET NULL,
  enabled bool
  → also synced to model_prices on create/update/delete (pricing engine compat)
```

## API Protocols (structurally distinct — different request/response shapes)
- `openai_chat` — `/v1/chat/completions` — OpenAI, OpenRouter, Vultr, any compatible
- `openai_responses` — `/v1/responses` — Codex Responses API only
- `anthropic_messages` — `/v1/messages` — Anthropic only

## Routes

### Admin (AuthedUser + require_role Admin+)
```
GET    /admin/provider-types
POST   /admin/provider-types
PUT    /admin/provider-types/:id
DELETE /admin/provider-types/:id         (blocked if models reference it)

GET    /admin/provider-types/:id/accounts
POST   /admin/provider-types/:id/accounts       (label, weight, enabled — NO key yet)
PUT    /admin/provider-types/:id/accounts/:aid  (label, weight, enabled, api_key)
DELETE /admin/provider-types/:id/accounts/:aid

GET    /admin/models
POST   /admin/models                     (also upserts model_prices)
PUT    /admin/models/:id                 (also updates model_prices if costs change)
DELETE /admin/models/:id                 (also deletes model_prices row)
```

### Internal (TECTON_INTERNAL_SECRET bearer, loopback only)
```
GET  /internal/resolve-model/:model_id     → ResolvedRoute (api_key decrypted in-memory)
POST /internal/provider-accounts/:aid/set-key  → encrypts + stores key_enc
```

## Key Encryption
- AAD: `b"account_key:{uuid}"` (account UUID, not type UUID)
- Packed: u32-BE(len key_enc) || key_enc || dek_wrapped  (same as custom_providers)
- `encrypt_secret` returns owned `EnvelopeCiphertext`; pass `&ct` to `pack_envelope`
- `ProviderError::Db` takes `sqlx::Error`. For non-DB errors: `sqlx::Error::Protocol(msg)`
- `ResolvedRoute.api_key` — Debug impl ALWAYS prints `[REDACTED]`

## Weighted Routing
1. SELECT enabled accounts for provider_type_id
2. Prefer `last_error IS NULL` (healthy). If none, use any enabled (degraded mode)
3. Assign cumulative weights, pick `rand in 0..total_weight`
4. Decrypt key → return `ResolvedRoute`
5. UPDATE `last_used_at = now()` on chosen account
6. Returns `None` → 503 if no accounts at all

## Fallback Chain
- Model has `fallback_model_id` (primary fallback) + `fallback_model_id_2`
- Self-referential FK ON DELETE SET NULL (prevents orphan chains)
- Resolve routing follows fallback chain if primary model has no healthy accounts

## TUI Key-Setting Pattern
```python
# TUI reads TECTON_INTERNAL_SECRET from /etc/tecton/control-plane.env (auto-loaded at startup)
# No export needed. No web session token. No TECTON_ADMIN_TOKEN.
api_key = getpass.getpass("Account API key: ")
status, _ = _admin_api(
    "POST",
    f"/internal/provider-accounts/{aid}/set-key",
    {"api_key": api_key.strip()},
    use_internal=True,  # adds Authorization: Bearer $TECTON_INTERNAL_SECRET
)
del api_key  # immediately clear from Python memory
```

## Migration Pitfalls
- `ADD CONSTRAINT IF NOT EXISTS` is NOT valid Postgres — use a DO block:
  ```sql
  DO $$ BEGIN
    ALTER TABLE t ADD CONSTRAINT c CHECK (...);
  EXCEPTION WHEN duplicate_object THEN NULL;
  END $$;
  ```
- Always parse-verify migrations offline: `python3 -c "import pglast; pglast.parse_sql(open('0034_...sql').read()); print('OK')"`
- Migrate existing `ai_providers` data → `ai_provider_types` + `ai_provider_accounts` in 0034
  (UUIDs preserved so FKs still resolve)

## Security Invariants
- NEVER `GRANT SELECT ON ai_provider_accounts TO tecton_app`
- NEVER return `key_enc` bytes in any HTTP response
- `has_key: bool` is the maximum exposure in any DTO
- `ResolvedRoute.api_key` never cached, never logged, never serialized beyond the request
