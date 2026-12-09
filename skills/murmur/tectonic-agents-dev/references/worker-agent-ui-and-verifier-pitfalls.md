# Tectonic worker-agent and UI acceptance notes

Reusable details for Tectonic Agents worker-agent work. This is reference material, not a session log.

## Exact identity and fail-closed binding

- Bind researcher/curator models to the exact catalog identity returned by the provider/model registry. Do not manufacture convenience aliases such as `luna` for `gpt-5.6-luna`.
- Validate the provider type, protocol, base URL, model ID, and reasoning effort as one route tuple. A model name alone is not route proof.

## Queue and curator correctness

- Normalize claimed JSONB payloads at the DB boundary because asyncpg/test doubles may return either a dict or JSON text.
- Keep privacy/schema validation before global KB writes.
- `stats.failed > 0` is a failed cycle even if some entries were promoted. Top-level success must be authoritative for systemd/oneshot callers.

## Tenant UI contract

- A platform recommended model is a fallback, not a tenant traffic pin. Store user overrides separately and preserve the ability to return to the default.
- Expose model and reasoning controls only from a closed allowlist. Pass them through the authenticated control-plane → private runtime RPC path; do not build a decorative selector that only changes billing metadata.
- If the installed Hermes CLI lacks a per-turn reasoning flag, use a locked, atomic, tenant-local config overlay for the supported `agent.reasoning_effort` key, then restore the original bytes in `finally`. Never accept arbitrary config keys or secret values from the UI.
- Runtime setup UI should expose live status and authorized provision/restart actions, while provider keys and credentials remain masked/absent.

## Independent verification stop-line

Seal the final candidate before Sol: inspect migration lexical ordering, recompute the scoped digest, run Python/Rust/dashboard gates, and launch Sol only afterward. Any migration rename or scoped edit invalidates the prior verdict and requires a successor pin.
