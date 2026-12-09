# Discord trust gate (Hermes plugin — allowlist + secret-path guard)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

The Discord bot (`HermesAgent#5858`) runs in the same Hermes process as the trusted local TUI agent. A **framework-level plugin** at `~/.hermes/plugins/trust-gate/` (v3, simplified 2026-06-19) implements a **two-tier** trust model using `pre_gateway_dispatch` (drops outsiders before the agent loop) and `pre_tool_call` (re-checks allowlist + applies the universal secret-path guard). The Discord adapter's own `DISCORD_ALLOWED_USERS` gate is layer 1; trust-gate is the defense-in-depth layer behind it.

**Why the simplification:** the previous three-tier model channel-gated mutating tools (admin channel → full access; other channels → read-only). With multiple admins who can see all admin-side channels, channel gating added no security (outsiders are already dropped at Layer 1+2) but blocked allowlisted users from doing real work in non-"admin" channels. The simplified model trusts the allowlist absolutely.

**Tier 1 — Unknown user (anywhere):** message dropped at `pre_gateway_dispatch`. Plugin sends a polite canned reply. Agent loop never runs → zero information leak.

**Tier 2 — Allowlisted user (anywhere):** **full access in any channel**. Edit code, run migrations, restart services, edit `~/.hermes/persona.md` / `config.yaml` / skills, write memories, schedule cron, run allowlisted sudo prefixes (default `sudo -u postgres psql`, `sudo -u postgres pg_dump -s`). Arbitrary sudo still refused via `block_sudo: true`. No channel gating — `admin_channels` is empty.

TUI / api_server / local CLI sessions are unrestricted (source ∉ `restricted_sources`).
