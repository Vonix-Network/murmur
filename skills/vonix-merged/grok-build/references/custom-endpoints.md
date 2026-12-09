# Custom OpenAI-compatible Grok endpoints

Use this recipe when Grok Build must call a third-party gateway rather than the built-in xAI service.

## Configuration shape

In `~/.grok/config.toml`, use a stable internal alias and keep the display name separate from the upstream model id:

```toml
[models]
default = "subrouter-official-grok" # omit unless plain `grok` should use it

[model.subrouter-official-grok]
model = "<exact-model-id-from-gateway-models>"
base_url = "https://gateway.example/v1"
name = "Subrouter Official Grok"
env_key = "SUBROUTER_OFFICIAL_GROK_API_KEY"
api_backend = "chat_completions"
```

- `subrouter-official-grok` is the local selector passed to `grok -m`.
- `Subrouter Official Grok` is only the picker/display label.
- `model` is the exact identifier the gateway receives; never infer it from the label.
- `base_url` ends at the API version; Grok appends the backend route.
- `api_backend = "chat_completions"` is correct only when the gateway serves OpenAI Chat Completions. Use `responses` or `messages` only after probing that wire shape.

Do not put the key in `api_key` unless the owner explicitly accepts plaintext secret storage. `env_key` is the default safe path.

## Secret-safe activation

The owner sets the value outside chat and outside the TOML file:

```bash
read -rsp 'Gateway API key: ' SUBROUTER_OFFICIAL_GROK_API_KEY
export SUBROUTER_OFFICIAL_GROK_API_KEY
printf '\n'
```

For a persistent local shell file, keep the directory and file private, write the value without placing it in command arguments or shell history, and source it only in shells that launch Grok:

```bash
install -d -m 700 ~/.config/grok
read -rsp 'Gateway API key: ' key
printf 'export SUBROUTER_OFFICIAL_GROK_API_KEY=%q\n' "$key" > ~/.config/grok/subrouter.env
unset key
chmod 600 ~/.config/grok/subrouter.env
source ~/.config/grok/subrouter.env
```

For persistence across new interactive Bash shells, add a guarded loader to `~/.bashrc` and keep the env file mode `600`:

```bash
[[ -r "$HOME/.config/grok/subrouter.env" ]] && source "$HOME/.config/grok/subrouter.env"
```

Never paste the key into Discord, a prompt, a worker brief, a log, or a shared repository.

## Route proof order

1. Read the live model catalog with the key and copy the exact model id:

   ```bash
   curl -sS -H "Authorization: Bearer $SUBROUTER_OFFICIAL_GROK_API_KEY" \
     https://gateway.example/v1/models
   ```

2. Set that exact id in `model =` and read the TOML back without exposing the key.
3. Run `grok models` and confirm the alias appears; this proves parsing/catalog visibility only.
4. Run a fixed-marker completion through the alias:

   ```bash
   grok -m subrouter-official-grok --reasoning-effort high -p 'Return exactly: GATEWAY_ROUTE_OK'
   ```

   Capture the provider response's `model` field when the client exposes it; a successful gateway may report a build-specific model id rather than the requested alias.

5. Record the exact endpoint, selector, display name, requested upstream model id, returned model id, backend, reasoning setting, and completion result. Do not claim activation from a config value, a `200` catalog response, a process that starts, or a picker label alone.

A `401` before the key is supplied is expected authentication gating. A `401` after the environment variable is set is a credential or gateway-auth failure. A `400`/`404` after authentication usually indicates a wrong model id or API-backend/base-URL shape; inspect the response before changing configuration.
