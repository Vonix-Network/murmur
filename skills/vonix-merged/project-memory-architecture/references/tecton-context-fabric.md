# Tecton Context Fabric — architecture reference

## Status

This is a design reference, not evidence that a provider, broker, fleet scheduler, or migration path is wired or production-ready. Reconcile with current Tectonic source, Hermes version, database schema, and live runtime before implementation.

## Recommended topology

```text
Tecton control plane (authority, RLS, plans, metering, leases)
        |
        +-- Context Broker / Hermes provider adapter (shared)
        |     +-- tenant facts and documents
        |     +-- Hermes session/history search
        |     +-- platform curated KB and shared skills
        |     +-- optional relationship index
        |     +-- fresh runtime/node evidence
        |
        +-- one Researcher/curator worker pool (public + scrubbed queue)
        +-- one node supervisor per compute host
        |
        +-- isolated Hermes runtime + HERMES_HOME per tenant
```

At the Hermes boundary, expose one Tecton provider or integration. Internally it may fan out across multiple stores, but it must emit one bounded `ContextBundle`. Do not activate several automatic writers or prompt injectors for the same profile.

## Context layers

1. **Hot:** small identity, role, plan, routing, and critical tenant facts; prompt-stable.
2. **Canonical:** RLS-scoped structured facts, decisions, ADR pointers, version matrices, and accepted evidence references.
3. **Session:** Hermes conversation/tool history; searchable on demand, never copied wholesale into hot memory.
4. **Tenant documents:** rules, guides, logs, manifests, and uploaded material; tenant and version filtered.
5. **Shared curated:** global `kb_entries` and `shared_skills`, read-only to tenants; contributions enter the RLS-scoped promotion queue.
6. **Relationships:** dependencies, ownership, supersession, and version edges; add only after a measured full-text gap.
7. **Live evidence:** node, unit, socket, panel, and server probes; never treat a cached value as current truth.
8. **Cold artifacts:** large logs, jars, builds, and archives; store metadata and hashes in the database and fetch content only when needed.

Preferred precedence is live evidence > current canonical source > accepted evidence > curated KB > historical session > model memory. Conflicts become explicit, not silently merged.

## Role-aware retrieval

- Orchestrator: tenant preferences, active configuration, routing history, and current plan limits.
- Server Manager: fresh server/node evidence, incident history, installed versions, and compatibility knowledge.
- Support/RAG: tenant rules/documents plus cited shared knowledge; read-only.
- Developer: crash signatures, target matrix, repository facts, accepted fixes, and artifact provenance.
- Code Reviewer: exact candidate, source manifest, tests, artifacts, and acceptance evidence only.
- Moderation: current policy and a short bounded context window.
- Platform Researcher: public sources and scrubbed queue candidates only; never raw tenant homes.

## Memory write destinations

- owner preference/correction -> user profile;
- always-needed invariant -> compact hot memory or pointer;
- architecture/decision -> project record or ADR;
- reusable procedure -> class-level skill/reference;
- occasional stable fact -> project-scoped cold index;
- conversation archaeology -> session store;
- volatile service/node state -> runtime evidence;
- generalized lesson -> tenant promotion queue, then scrub/residue-scan/dedup/curator gate before global insert.

Every durable fact carries tenant/project/role scope, source path or URL, revision/digest where available, truth label, freshness/validity window, sensitivity class, and content hash. Secrets, raw credentials, unbounded protected payloads, and task-progress chatter are excluded.

## Plan-aware resource contract

Plan profiles govern capacity, not authority. A plan may select:

```yaml
memory_reservation
memory_high
memory_max
cpu_quota
cpu_weight
tasks_max
max_active_turns
max_concurrent_children
max_spawn_depth
scratch_cpu
scratch_memory
scratch_storage
artifact_storage
queue_priority
idle_policy
```

The scheduler must reserve guaranteed capacity before provisioning and must not sell the same reservation twice. A child/sub-agent receives a lease only after tenant-plan, tenant-concurrency, host-capacity, and global-capacity checks. Fixed recursion depth and a hard child limit prevent fan-out explosions. If no lease is available, queue or refuse; never silently spawn.

Separate:

- **admission reservation:** capacity promised to the tenant;
- **runtime ceiling:** cgroup/systemd maximum the tenant cannot exceed;
- **authority:** trust-gated ability to use effectors, never implied by plan tier.

A tenant exceeding its own ceiling may be degraded or killed inside its unit; host safety still depends on reserved headroom and correctly isolated services.

## Fleet and migration contract

The control plane owns `agent_hosts`, `storage_devices`, `storage_allocations`, `tenant_runtime_placements`, `resource_reservations`, `node_jobs`, and maintenance windows. Nodes report bounded capacity, storage, heartbeat, certificate, unit, socket, and sampler facts.

Admission filters revoked/stale/cordoned/draining nodes, unhealthy storage, missing labels, expired certificates, and insufficient reservations before scoring locality, free capacity, cache locality, cost, and spread. Keep one active compute placement per tenant by default.

Migration sequence:

```text
cordon -> lease -> drain active turns/children -> checkpoint queue and state
-> transfer or remount durable home -> checksum/ownership/quota proof
-> start target -> socket/readiness/user-path proof -> cut over -> release source
```

Never use an empty local home when the durable allocation is unavailable. Keep active game worlds and scratch on local NVMe; use remote storage for bounded durable profiles, documents, reports, and artifacts after quota/latency/restore tests. Treat live SQLite on remote filesystems as unproven until locking and recovery are tested.

## Observed Tectonic baseline from the review

- Current default Hermes profile reported built-in memory only; installed memory plugins were not active.
- Tectonic tenant template currently sets `MemoryMax=1536M`, `CPUQuota=150%`, and `LimitNPROC=512` in `infra/systemd/tecton-tenant@.service`.
- Tectonic tenant template currently sets `max_concurrent_children=2`, `max_spawn_depth=1`, and `max_turns=24` in `tenant-runtime/templates/config.yaml`.
- Tectonic already defines `kb_entries`, `shared_skills`, and an RLS-scoped promotion queue, while remote `agent_hosts`/placement/broker activation remains design-only in the current docs.

These observations are baselines, not approvals. Re-read live files before changing values.

## Benchmark gates

Compare native Hermes, a Tecton broker, and any Letta-inspired sidecar on identical sanitized corpora:

- correct tenant/project/version retrieval;
- stale, superseded, contradictory, and absent-evidence abstention;
- provenance completeness;
- cross-tenant isolation and prompt-injection resistance;
- warm-turn tokens, prompt bytes, tool calls, latency, storage, and RAM;
- crash/restart continuation and duplicate-event reconciliation;
- provider/broker outage fallback to native memory;
- memory write precision, correction propagation, deletion, snapshot, restore, and rollback.

Do not call a provider or architecture “better” from fluency or recall alone. It must improve the required use cases without unbounded prompt growth, namespace leakage, stale-fact acceptance, or disproportionate operational cost.
