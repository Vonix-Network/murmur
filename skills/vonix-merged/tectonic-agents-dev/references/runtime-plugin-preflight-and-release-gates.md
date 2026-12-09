# Runtime Plugin Preflight And Release Gates

Use this checklist whenever a Hermes tenant runtime depends on a security, billing, or policy plugin.

## Producer to consumer trace

1. Confirm the source module and manifest exist.
2. Confirm provisioning copies both into the installed tenant plugin directory.
3. Confirm the rendered tenant config enables the exact plugin name.
4. Confirm the deployed command is the native Hermes gateway or other process that actually loads directory plugins.
5. Confirm required environment names are delivered by the unit/container.

## Behavioral preflight

Filename/config checks are insufficient. The installed copy must be imported and registered against a minimal fake context. Record registered hook/middleware names and require the exact production contract, such as `llm_execution` for native metering. Add a regression that replaces the installed module with a no-op `register()` and expects health/audit failure.

For output scrubbing probes, use a clearly synthetic live-shaped credential such as `sk-abcdef123456`. Do not use an already-redacted token or Unicode placeholder: a correct scrubber may intentionally leave that text alone, producing a false failure or false confidence.

## Runtime proof classification

- Source/unit tests: prove implementation behavior only.
- Offline preflight: proves installed artifact import and registration shape.
- Native gateway integration: proves the production process invokes the callback.
- Live provider/control-plane proof: proves reserve/checkpoint/cancel, block behavior, and durable accounting.

Do not promote an offline pass to live launch evidence. Keep external blockers explicit when PostgreSQL, credentials, Stripe, panel access, monitoring, or deployment state are unavailable.
