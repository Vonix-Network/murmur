# VonixWebserver — fresh reset + external agent host (ops truth)

Prefer live probes over this file when they disagree.

- Runtime contract: `references/runtime-uuid-unit-and-sol-p1.md`
- Owner-only gates: `/root/FinalizeTectonic.OWNER-GATES.md`
- Status notes: `/root/FinalizeTectonic.STATUS.md`
- External agent design seed: `/root/FinalizeTectonic.EXTERNAL-AGENT-HOST.md`

## Owner preferences

- Fresh reset OK: new DB, new `TECTON_KEK`, new role passwords/tokens. Never reuse old-origin secrets in agent/chat context.
- Migrate only non-secret catalogs: `platform_settings` (no `value_enc`), `agent_default_models`, `ai_provider_types`, `ai_models`, `model_prices`, `shared_skills`, `kb_entries`, `kb_quests`.
- Never import: users, tenants, sessions, key ciphertext, provider accounts, Stripe bindings, old KEK blobs.
- Web host = CP + dashboard + Postgres + KEK. Agent VPS = `tecton-tenant@*` only (no CP env, KEK, Postgres, Stripe).
- Secrets: `root:root` `0600`; names only in chat/docs/journal.
- Prefer SuperGrok GrokBuild for large candidates; patch skills same session as gotchas; continue warm CLI sessions for successor repair.

## DNS / cutover

| Record | Shape | Notes |
|--------|--------|------|
| `tectonicagents.net`, `*.tectonicagents.net` | Proxied CNAME -> `connect.vonix.network` | Leave alone for cutover |
| `connect.vonix.network` | DNS-only A | Origin flip target (old `65.75.201.39`; web `65.75.200.189`) |
| Snapshot | `/root/FinalizeTectonic.CF-SNAPSHOT.json` | Capture before flip |

No CF flip without explicit owner GO. Keep old origin warm until rollback window ends.

## Host install hangers

| Issue | Fix |
|-------|-----|
| Dashboard SIGTRAP | Drop-in `MemoryDenyWriteExecute=false` (Node 22 JIT) |
| Missing pgcrypto/citext | As postgres before first CP start on empty DB: `CREATE EXTENSION pgcrypto; CREATE EXTENSION citext;` |
| Stale migrations dir | Pin `TECTON_MIGRATIONS_DIR=/opt/tecton-control-plane/current/control-plane/migrations` |
| Restore without ACL | Re-own to `tecton_admin`; grant app DML |
| prod-preflight needs Stripe | Soft-live/fresh reset can pass local edge without Stripe |
| SSH Host aliases | Use IP `HostName`; sc key `id_claude_vps`; storage key `id_ed25519` |
| CSV unique keys | conflict on `name` / `model_id` / `content_hash` / `(model,agent)`; null missing provider FKs |

## Fresh-reset outline (no secret stdout)

1. Safe CSV export (postgres-writable staging).
2. Stop CP/dashboard; quarantine old env mode 600; never print values.
3. Recreate DB + extensions as superuser; roles admin BYPASSRLS / app RLS with new passwords.
4. Write env umask 077 with required names only on disk.
5. Start CP; prove healthz/readyz; ~48 migrations/tables on P11.
6. Grants + CSV import with correct ON CONFLICT targets.
7. Start dashboard; loopback + host-header proofs; RLS smoke; journal scrub.
8. Update STATUS and owner-gates pointers.

## External agent code honesty

Already real locally: metering HTTPS client, fail-closed token gates, `hermes_rpc_server` + CP `HermesClient` chat path when unit Active, UUID drop-ins + slug home, Phase`agent-host` package offline selftest.

Still not dual-host complete: CP remote registry/job API, production pull loop, reverse chat relay, VPS hardware/enrollment, host unit install without owner GO, live first-tenant E2E.

Agent host must never receive DB DSNs, `TECTON_KEK`, Stripe secrets, web env, or sibling homes.

## Paths

- Current releases: `/opt/tecton-control-plane/current`, `/opt/tecton-dashboard/current`
- Units: `tecton-control-plane`, `tecton-dashboard`, `tecton-tenant@<uuid>`
- Env: `/etc/tecton/control-plane.env`
- Source: `/root/DEV/tectonic-agents`

## Non-goals

- No secret printing
- No public 8088/3400
- No CF cutover without GO
- Soft-live != paying customers until Stripe test E2E
- No accept of worker RESULT without composed systemd + both-mode lifetime gates
- No "remote agent-host code-complete" from Phase-1 package alone
