---
name: vonixguardian-architecture
description: Deep architectural map of VonixGuardian: execution flow, async boundaries, queueing, rollback engine, loader wiring, storage/migration stack, permission model, and cross-loader command/runtime topology.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
tags:
  - vonix
  - vonixguardian
  - architecture
  - async
  - rollback
  - forge
  - neoforge
  - fabric
  - minecraft
---

<!-- provenance: hermes-oro:vonix/vonixguardian-architecture sha256:aba98fe641b539fa; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# VonixGuardian Architecture Map

## Purpose

This skill is the authoritative architectural map for VonixGuardian.
Use it before:
- major refactors,
- queue/threading changes,
- rollback semantics changes,
- migration/storage work,
- loader-cell parity updates,
- performance tuning,
- permission rewrites,
- live issue triage.

It documents:
- all major runtime routes/wires,
- async boundaries,
- ownership rules,
- mutation flow,
- loader/common layering,
- migration topology,
- rollback execution,
- queue lifecycle semantics,
- command execution model,
- safety invariants.

---

# Repository Topology

## High-level layout

- `core/`
  - Pure JVM/core engine.
  - No direct Minecraft implementation dependencies.
  - Holds:
    - queue system,
    - rollback engine,
    - query compiler/parser,
    - storage layer,
    - attribution engine,
    - config system,
    - permission system,
    - public API.

- `mc-<version>/<loader>/`
  - Loader/runtime adapters.
  - Fabric / Forge / NeoForge implementations.
  - Responsible for:
    - event capture,
    - Brigadier command registration,
    - Minecraft object translation,
    - world mutation implementation,
    - mixin hooks.

Architecture rule:
- loaders push normalized actions INTO core,
- core never depends on Minecraft internals.

---

# Core Runtime Flow

## Event flow

Canonical route:

`Minecraft Event`
→ loader hook/mixin
→ normalized event translation
→ `EventSubmitter`
→ `Guardian.submit(...)`
→ `EventGate`
→ `AsyncWriteQueue`
→ DAO batch flush
→ storage backend
→ optional logfile side-channel

Key invariant:
- world reads happen on server thread,
- DB/log/string-heavy work happens async.

---

# Guardian.java

Primary runtime orchestrator.

Responsibilities:
- owns queue,
- owns DAO,
- owns rollback engine,
- owns API facade,
- owns config lifecycle,
- owns maintenance state,
- owns event gating,
- owns statistics.

Important runtime wires:

## Submission path

`Guardian.submit(Action)`

Pipeline:
1. maintenance-write-block check,
2. event gating,
3. queue admission,
4. submitted/gated metrics,
5. async persistence.

Important invariants:
- NEVER block server thread on DB work.
- NEVER mutate world state here.
- Queue admission must fail closed.

## Maintenance write-block

Introduced during v1.3.9 review.

Purpose:
- freeze new writes during migrate-db snapshotting.

Flow:
- `beginMaintenanceWriteBlock(...)`
- queue drain
- migration snapshot/copy
- `endMaintenanceWriteBlock(...)`

Invariant:
- no new rows may enter async persistence during backend migration.

## Queue drain

`awaitQueueDrained(timeoutMs)`

Rules:
- async only,
- never server-thread,
- used during migration/controlled shutdown.

---

# Async Queue System

## Files

- `AsyncWriteQueue.java`
- `BatchedAsyncWriteQueue.java`
- `BatchSink.java`

## Core design

Bounded async producer-consumer queue.

Key properties:
- bounded memory,
- batch flushing,
- retry logic,
- poison-row isolation,
- drop accounting,
- per-action-type metrics,
- sliding-window throughput tracking.

## Lifecycle semantics

States:
- active,
- paused,
- shutdown,
- closed.

Critical invariant:
- post-close submissions MUST reject.

Fixed during v1.3.9:
- queue previously accepted rows after shutdown.

## Threading

Producer:
- server thread.

Consumer:
- dedicated daemon worker.

Rules:
- producer path must remain allocation-light,
- consumer owns DB batching.

## Backpressure

Mechanism:
- bounded `ArrayBlockingQueue`.

Failure behavior:
- reject + increment dropped counters.

Never:
- unbounded queue growth.

---

# Explosion Async Join Path

## Files

- `ExplosionJoinWorker.java`
- `ExplosionAffectedList.java`

## Problem

Explosion affected-block joins can be massive.

Old design:
- server thread performed string joining.

Current design:
1. server thread snapshots scratch arrays,
2. worker performs string joins,
3. final action submitted async.

Invariant:
- no mutable shared scratch arrays cross async boundary.

Performance target:
- >82.5% server-thread wall-time reduction.

---

# Rollback Engine

## Files

- `RollbackEngine.java`
- `RollbackPlan.java`
- `RollbackResult.java`
- `RollbackOptions.java`
- `UndoStack.java`

## Architecture

Two-phase rollback system.

Phase 1:
- PLAN
- query,
- filtering,
- dedupe,
- mutation planning.

Phase 2:
- EXECUTE
- world mutation dispatch.

## Critical invariants

- preview mode NEVER mutates.
- rollback requires explicit time filter.
- world mutations remain synchronized onto server thread.
- mutation batches bounded.
- undo replays exact action IDs.

## Explosion supplemental scan

Purpose:
- rollback explosions whose epicenter lies outside radius but affected blocks intersect radius.

Mechanism:
- widened spatial scan,
- affected-list secondary filter.

---

# Query System

## Files

- `QueryParser.java`
- `QueryFilter.java`
- `QueryCompiler.java`
- `ActionTokens.java`

## Flow

`user filter string`
→ parser
→ immutable `QueryFilter`
→ compiler
→ backend SQL

## Important guarantees

- parser is immutable/pure,
- SQL uses prepared binds,
- no raw string interpolation,
- category-family expansion deterministic.

## MySQL delete fix

v1.3.9:
- purge DELETE now uses derived-table wrapper.

Reason:
- MySQL same-table delete restrictions.

---

# Storage Layer

## Files

- `GuardianDao.java`
- `AbstractJdbcDao.java`
- `SqliteDao.java`
- `MysqlDao.java`
- `PostgresDao.java`
- `Schema.java`
- `MigrationRunner.java`

## Responsibilities

- persistence,
- schema management,
- query execution,
- rollback bookkeeping,
- migration orchestration.

## Dialect strategy

Single abstract DAO.
Dialect-specific:
- optimize statements,
- migration SQL,
- index semantics,
- blob types,
- DDL behavior.

## Schema bootstrap invariant

Fresh install:
- stamp CURRENT_VERSION.

Existing unversioned install:
- stamp v2,
- run additive migrations.

Fixed during v1.3.9:
- old code over-stamped legacy installs directly to current.

---

# Database Migration System

## Files

- `MigrateDbCommand.java`
- `BackendMigrationJob.java`
- `TableCopier.java`

## Flow

1. maintenance write-block,
2. queue drain,
3. source snapshot stabilization,
4. destination bootstrap,
5. chunked copy,
6. verification,
7. release write-block.

## Important invariants

- no live-copy race,
- bounded copy chunks,
- progress callbacks async-safe,
- source and destination remain isolated.

---

# Permission System

## Files

- `PermissionNode.java`
- `PermissionResolver.java`
- `LookupPermissionFilter.java`
- `LuckPermsBridge.java`

## Architecture

Canonical enum-driven permission system.

Rules:
- all canonical permissions originate from `PermissionNode`.
- raw string aliases are compatibility-only.

## Fallback semantics

When LuckPerms absent:
- per-node op levels apply.

Critical v1.3.9 fix:
- raw command aliases degraded to default fallback instead of canonical node fallback.

## Lookup filtering

Rows filtered by:
- family node,
- category child node.

Invariant:
- filtering uses enum nodes directly.

---

# Config System

## Files

- `GuardianConfig.java`
- `ConfigLoader.java`
- `PerWorldConfigStore.java`

## Design

Immutable-record config snapshots.

Reload path:
1. parse,
2. validate,
3. atomic swap.

## Threading guarantees

- readers always observe fully-valid snapshots,
- no partially-mutated config state,
- reload synchronization guarded.

## Hot-reload boundaries

Hot:
- themes,
- purge timings,
- logging toggles,
- many action toggles.

Restart-required:
- queue sizing,
- backend type,
- some lookup concurrency settings.

---

# Loader Cells

## Files

- `GuardianCommands.java`
- event bridge classes,
- bootstrap classes,
- mixins.

## Command execution model

Heavy operations:
- lookup,
- rollback,
- restore,
- purge,
- reload,
- migrate-db

ALL execute async.

Current architecture:
- bounded `ThreadPoolExecutor`
- bounded `ArrayBlockingQueue`
- explicit rejection handling.

Forbidden:
- unbounded executor queues.

## Thread return path

Async workers MUST:
- hop back through `server.execute(...)`
for player chat/world interaction.

---

# Mixin/Event Safety Rules

## World/thread invariants

Allowed async:
- string joins,
- DB writes,
- logfile writes,
- serialization.

Forbidden async:
- chunk/world/entity mutation,
- block state reads from live world,
- inventory mutation,
- player mutation.

## Hot-event mitigation

High-frequency events:
- leaves,
- fire,
- fluid flow,
- explosions,
- sculk spread.

Mitigations:
- coalescers,
- dedupe windows,
- no-op suppression,
- attribution caches.

---

# Public API

## Files

- `VonixGuardianAPI.java`
- `GuardianAPI.java`

Purpose:
- third-party integrations.

Guarantees:
- stable API major versioning,
- no direct DAO exposure,
- typed immutable lookup DTOs.

---

# Runtime Safety Invariants

These are non-negotiable:

- No DB IO on server thread.
- No unbounded queues.
- No async world mutation.
- Queue rejects after close.
- Migration blocks live writes.
- Rollback preview never mutates.
- Parser never concatenates raw SQL.
- Permission fallback honors canonical nodes.
- Config swaps atomically.
- Loader cells preserve behavioral parity.

---

# Manual Review Checklist

During future reviews verify:

- async boundaries,
- bounded queues,
- no-op suppression,
- rollback mutation correctness,
- migration idempotency,
- SQL portability,
- command saturation behavior,
- loader parity,
- benchmark drift,
- config reload atomicity,
- queue shutdown semantics,
- permission alias correctness.

---

# Architectural File Inventory

See attached generated inventory for all currently mapped core architecture files.
