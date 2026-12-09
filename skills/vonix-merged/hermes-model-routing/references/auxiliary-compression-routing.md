# Auxiliary Compression Model Routing

Use this when changing which provider/model Hermes uses to summarize context.

## Configuration keys

Compression behavior and compression-model routing are separate:

```yaml
compression:
  enabled: true

auxiliary:
  compression:
    provider: <exact-configured-provider-id>
    model: <exact-model-id-for-that-provider>
```

Set them with the supported CLI rather than rewriting credential-bearing YAML:

```bash
hermes config set auxiliary.compression.provider <provider-id>
hermes config set auxiliary.compression.model <model-id>
```

## Safe discovery and mutation

1. Read `auxiliary.compression.provider` and `.model` with `hermes config get`.
2. Inspect `config.yaml` structurally with a YAML parser, emitting only provider names, model names, context lengths, and booleans such as `api_key_present`. Never print provider URLs or credential values.
3. Match the model against the selected provider's own inventory. Do not assume that two providers use the same model slug; for example, one may expose `grok-4.5` while another exposes `xai/grok-4.5`.
4. Before mutation, create a permission-preserving mode-600 backup without printing its contents:

   ```bash
   cfg="$(hermes config path)"
   backup_dir="$(dirname "$cfg")/backups"
   install -d -m 700 "$backup_dir"
   backup="$backup_dir/config.yaml.$(date -u +%Y%m%dT%H%M%SZ).bak"
   cp --preserve=mode,ownership,timestamps "$cfg" "$backup"
   chmod 600 "$backup"
   ```

5. Set provider and model through `hermes config set`, not by rewriting credential-bearing YAML. Run the two writes sequentially because both update the same file:

   ```bash
   hermes config set auxiliary.compression.provider <provider-id>
   hermes config set auxiliary.compression.model <model-id>
   ```

6. Preserve provider blocks and credentials unchanged. Compare parsed pre/post configuration and require the changed paths to be exactly `auxiliary.compression.provider` and `auxiliary.compression.model`; a successful CLI write alone does not prove scope.
7. If the static `models:` map omits the requested model, do not declare it unavailable yet. Query the selected provider's authenticated `/models` catalog through a secret-safe helper, printing only HTTP status, model count, and matching IDs; never print the API key, URL with credentials, or raw response body.

## Verification

Minimum acceptance gates:

- `hermes config get auxiliary.compression.provider` returns the intended exact provider ID.
- `hermes config get auxiliary.compression.model` returns the intended exact model ID.
- The config parses successfully and `hermes config check` passes.
- The selected provider exists and either its configured inventory or a fresh authenticated provider catalog contains the exact model ID.
- Hermes can construct the text auxiliary client for task `compression` and resolves the intended model without transmitting a prompt.
- A parsed pre/post diff confirms no unrelated configuration paths changed.

A local construction probe for the current Hermes source layout is:

```bash
PYTHONPATH=/usr/local/lib/hermes-agent python3 -c \
'from agent.auxiliary_client import _resolve_task_provider_model,get_text_auxiliary_client; p,m,_,_,_=_resolve_task_provider_model("compression"); c,cm=get_text_auxiliary_client("compression"); assert c is not None and cm==m; print({"provider":p,"model":m,"client":type(c).__name__})'
```

Treat this as a source-bound probe: if imports move, inspect the installed Hermes source for the current public auxiliary-client entry point rather than declaring the feature broken. Treat nonfatal plugin-discovery warnings separately from the client construction result; record them, but fail only when resolution or construction fails.

## Activation and cache behavior

Compression settings baked into an existing gateway agent may not all participate in the gateway's cache signature. Before restarting a live gateway, inspect the installed gateway cache-busting keys or current official docs.

If `compression.enabled` is absent and its effective default is already `true`, explicitly setting it to `true` is a reversible way to change the cache signature and force the next message to rebuild the cached agent while preserving behavior. Verify this against the installed source first; otherwise use the documented gateway/session reload path.

Do not restart a live gateway merely out of habit. Auxiliary task configuration is read when the client is resolved, but an already-instantiated gateway or session may retain a snapshot. A restart is a separate live control-plane effect and should be necessary, authorized, and followed by health verification; report clearly whether it was performed.

## Rollback

Before mutation, create a permission-preserving local backup of `config.yaml`. Report the backup path, but never include credential-bearing contents. After mutation, run config validation and read back only the changed non-secret keys.
