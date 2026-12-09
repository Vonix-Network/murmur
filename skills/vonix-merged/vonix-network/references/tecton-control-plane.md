# Tecton control-plane branch

Use only for agents.vonix.network/Tectonic Agents dashboard/control-plane work. Verify live mode, source/deployed identity, nginx route, systemd unit, backend health, database/RLS state, and browser/API user path from fresh evidence. Mock data must be explicit and absent from production builds.

For deployment, keep candidate build separate from live target, preserve rollback, validate `/api` routing and auth boundaries, and treat acceptance and production cutover as separate owner-authorized effects.

Detailed branches: `references/tecton-control-plane-standup.md`, `references/multi-storage-multi-host-placement.md`, and the `tectonic-agents-dev` skill.
