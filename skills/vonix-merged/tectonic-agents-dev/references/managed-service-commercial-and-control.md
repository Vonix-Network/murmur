# Tecton managed-service commercial and operator-control notes

## Product positioning

Present Tecton Agents as **Managed Hermes Agents**, not an unmanaged Hermes installation. The customer buys an operated service: provisioning, model routing, usage policy, runtime health, durable storage, backups, diagnostics, upgrades, and support boundaries.

## Pricing language

Keep these concepts separate:

- Customer-facing allowance ratio: a plan may advertise a defined amount of Tecton-billed managed-AI value, e.g. `$200/month includes $300 of Tecton billed managed-AI usage`.
- Provider-cost multiplier: internal economics must cover provider COGS and overhead. A 1.5x cost multiplier means `$300 billed value covers $200 provider cost`; it does not mean `$200` grants `$300` raw provider API spend.
- Represent usage with Tecton Agents Credits. Credits are usage units, not cash, refundable balance, or a direct API-dollar wallet.
- Higher plans may receive cheaper credit recharges/top-ups, with clear rules that do not present credits as cash-equivalent API value.
- `$133.33` is `$200 / 1.5`: a maximum provider-AI-cost allowance implied by the economics, not the entire company cost budget. Infrastructure, storage, support, payments, and redundancy remain separate.
- Do not publish exact prices, credit counts, unlimited claims, or isolation claims until one canonical pricing schedule and live enforcement are verified; repository conflicts are launch blockers.

## Control surfaces

### Customer dashboard

The web dashboard is the primary customer control surface for account state, subscriptions/entitlements, credit balance and usage, managed/BYOK mode, recharge settings, runtime health, server/workflow limits, storage/artifacts, diagnostics, support, and audit history.

### Operator TUI

A local TUI may avoid a separate application login because OS identity, SSH access, and sudo provide the control boundary. It must not become an unauthenticated remote admin interface. Keep destructive actions explicitly confirmed, mask credentials, and expose health, tenant/runtime inspection, provisioning/suspension, entitlements, capacity, diagnostics, logs, backups, and controlled drain/restart/rollback helpers.

### Operations MCP

Build a secure internal Tecton Operations MCP as typed, tenant-scoped tools. Read-only tools cover service/tenant/runtime health, capacity, queue, usage/credits, entitlements, storage, backups, versions, and sanitized logs. Act tools require explicit scopes/trust, resource allowlists, rate limits, durable sanitized audit records, and fail-closed ownership checks.

Never expose generic shell, arbitrary SQL, raw credential retrieval, or untyped `action + parameters` dispatch. Validate ownership, bind credentials to tenant/provider, reject unsafe URLs/redirects, cap responses, redact recursively, and separate read from act tiers. Status must distinguish offline-tested, integration-tested, and real network-effect evidence.

## Website claims and gates

Public copy may say Tecton combines a managed Hermes runtime, central control plane, usage controls, durable storage, diagnostics, and operator tooling. Say scaling progresses from a controlled launch node to batch/build capacity and later interactive runtime nodes as measurements justify it.

Do not claim unlimited servers, guaranteed microVMs, automatic global scaling, fully distributed interactive placement, production-wide MCP control, or raw provider API-dollar allowances without live evidence and effect authority.

## Workflow lessons

- For model/CLI orchestration, do not impose arbitrary low explicit max-turn caps; they can terminate before a candidate is produced and waste tokens. Use provider-native/default completion behavior and verify the artifact instead.
- For public pricing or control-plane changes, classify at least R3, pin scope, separate candidate from acceptance, and require independent verification. Advisory conclusions do not authorize billing, deployment, publication, or production mutation.

## Related canonical sources

- `control-plane/src/billing/pricing.rs`
- `panel-mcp/CONTRACT-STATUS.md`
- `ROADMAP.md`
- `references/admin-tui-gum.md`
- `references/multi-tenant-internal-mcp-contract.md`

Refresh this reference against live repository and production state before making claims or changes.
