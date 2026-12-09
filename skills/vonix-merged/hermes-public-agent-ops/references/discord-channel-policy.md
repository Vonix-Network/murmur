# Nyx Discord mention-only, no-thread policy

## Intended behavior

A public Nyx deployment may be configured to:

- respond in every accessible server channel;
- respond only when directly @mentioned;
- reply inline in the channel;
- avoid creating automatic threads;
- require an explicit @mention even in existing threads.

This is distinct from user authorization. Keep the public access policy (`DISCORD_ALLOW_ALL_USERS=true` or a populated allowlist) and bot policy (`DISCORD_ALLOW_BOTS=none|mentions|all`) separate. `DISCORD_ALLOWED_USERS` is not automatically a per-App-ID bot allowlist; verify the adapter's bot branch before treating an App ID as an authorization boundary.

## Bot-authored messages and App IDs

Hermes has three bot-admission modes:

| Mode | Behavior | Use |
|---|---|---|
| `none` | Ignore all other Discord bots. | Secure default. |
| `mentions` | Admit bot messages only when they explicitly mention Hermes; the inline-mention gate still applies. | Narrowest supported enablement. |
| `all` | Admit bot messages platform-wide; the inline-mention gate still applies by default. | Use only with explicit owner scope and loop-safety evidence. |

The bot-admission mode is separate from `DISCORD_ALLOWED_USERS`. When the adapter has a dedicated bot branch, a bot App ID in the human allowlist does not create per-App-ID authorization. If the owner asks to approve one App ID, inspect source semantics first; do not write a no-op allowlist entry as if it narrows the bot scope. Either leave the live policy unchanged and propose a code candidate for a per-bot gate, or use the owner-approved narrowest supported mode and disclose that any visible bot meeting the mode can trigger Hermes.

`DISCORD_BOTS_REQUIRE_INLINE_MENTION` defaults to `true` when unset. Preserve that effective value unless a trusted relay explicitly needs unmentioned bot input and the owner separately authorizes the wider trust boundary.

## Effective policy

Environment variables override `config.yaml`:

```text
DISCORD_REQUIRE_MENTION=true
DISCORD_AUTO_THREAD=false
DISCORD_THREAD_REQUIRE_MENTION=true
```

For all accessible channels, unset the restricting/waiving variables:

```text
DISCORD_ALLOWED_CHANNELS=<unset>
DISCORD_FREE_RESPONSE_CHANNELS=<unset>
```

The structured fallback/documentation should match:

```yaml
discord:
  require_mention: true
  free_response_channels: ""
  allowed_channels: ""
  auto_thread: false
  thread_require_mention: true
  no_thread_channels: []
```

`no_thread_channels` is for per-channel exceptions when `auto_thread` remains enabled; it is unnecessary for the global `auto_thread: false` policy.

## Safe mutation and verification

1. Inspect current service status, structure-only config, env key names, live process policy, and the adapter source semantics. Never print secret values.
2. Back up every mutated `.env` and `config.yaml` with mode `0600`; record hashes and prove the restore path before editing.
3. Pin the exact candidate path, digest, target keys, expected delta, scope, and rollback. Keep the candidate's path and digest identical through independent review and live verification.
4. Apply the smallest exact mutation using the approved writer or a temporary file plus atomic replacement. Preserve ownership, mode, line endings, unrelated keys, and credential values.
5. Run static trust/public verification and one independent read-only review against that exact candidate. A config value or source claim is not runtime evidence.
6. Restart through the service/operator boundary, not from inside the running gateway process. If a documented graceful reload leaves the gateway `draining`, wait for the replacement PID before accepting activation.
7. Verify `systemctl is-active`, `nyxctl status`, MCP HTTP 200, fresh Discord-connected evidence, the effective live policy, and a new PID/start timestamp. Static verification alone is insufficient.

## Pitfalls

- `DISCORD_ALLOWED_CHANNELS` restricts where the bot can respond; it is not a mention setting.
- `DISCORD_FREE_RESPONSE_CHANNELS` waives mention requirements and also skips auto-threading for those channels; it is not appropriate when every channel should be mention-gated.
- Setting only YAML is ineffective when the same env key remains in `.env`.
- `thread_require_mention` controls existing thread follow-ups; it does not disable thread creation. Use `auto_thread=false` for the no-thread requirement.
- `service: active` or Discord-connected alone does not prove the effective channel policy; read back `/proc/<MainPID>/environ` after restart.
- Do not treat an App ID appended to `DISCORD_ALLOWED_USERS` as a bot-specific approval unless the live source explicitly enforces that dimension; bot modes are otherwise platform-wide.
- Prefer `DISCORD_ALLOW_BOTS=mentions` over `all` when enabling bot input because it preserves an explicit per-message summon boundary; keep the inline-mention gate enabled.
- A candidate reviewer must hash and inspect the exact path that will be mutated; a corrected or renamed successor requires a fresh review.
- A graceful reload may leave the gateway in `draining` while in-flight turns finish; do not report activation until the new PID and connected state are read back.
