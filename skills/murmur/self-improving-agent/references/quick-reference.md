<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## Quick Reference

```text
Tecton CP: 127.0.0.1:8088; /healthz; /readyz; /metrics
Public API: /api/* → control-plane routes
Tenant units: tecton-tenant@<uuid>
Tenant homes: /opt/tecton/tenants/<slug>
Tenant RPC: /run/tecton/tenants/<uuid>/hermes.sock
DB roles: tecton_admin (BYPASSRLS), tecton_app (NOBYPASSRLS)
RLS: ENABLE + FORCE ROW LEVEL SECURITY + tenant_isolation WITH CHECK
Shared assets: kb_entries, shared_skills, kb_promotion_queue
Researcher: platform curator; global writes only through scrub gate
Panel tiers: panel:read; panel:act + trust=act
Health: healthz, readyz, metrics, service readiness, user-path probes
Lifecycle: cronjob, queue lease, retry/backoff, retention, reaper, restore drill
Evidence: candidate digest, pin digest, gate output, artifact/read-back handle
```
