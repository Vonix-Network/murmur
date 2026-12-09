---
name: vonix-multiloader-runtime-evidence-gate
description: Use when building or reviewing Vonix cosmetic Minecraft runtimes across multiple loader/version cells; enforce fail-closed ownership and visual contracts, deterministic selector/pack parity, independent matrix builds, and candidate-pinned acceptance before publication.
license: MIT
author: Vonix.Network
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/vonix-multiloader-runtime-evidence-gate sha256:4cb7eb33b9184e55; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Vonix multiloader runtime evidence gate

## Overview

Use this workflow for Vonix cosmetic Minecraft runtime changes spanning 1.18.2, 1.19.2, 1.20.1, or 1.21.1. A green worker or single Gradle cell is not acceptance. The candidate must preserve server authority, fail closed when entitlement or presentation is unavailable, keep selectors/catalog/resource packs deterministic, and pass independent evidence before commit or publication.

This workflow covers local runtime/matrix stages. It does not authorize deployment, production mutation, entitlement activation, visual-bridge activation, billing, or GitHub publication; obtain separate pinned authority for external effects.

## When to Use

- Adding or changing loader-neutral cosmetic-pet authority logic.
- Updating Fabric/Forge/NeoForge adapter cells or version-specific command APIs.
- Changing generated catalog selectors, carrier-item overrides, or versioned resource packs.
- Reviewing a candidate before commit, push, or staged deployment.

Do not use it as proof of live commerce, in-game rendering, pack delivery, or production health. Those require real entitlement, visual bridge, client-pack, and live-server evidence.

## 1. Inspect and classify

1. Read repository-local `AGENTS.md`/`CLAUDE.md`, relevant Minecraft skills, and the current Git state before editing.
2. Treat correctness-sensitive runtime/loader changes as R3. Route independent verification through approved Routera Sol via Codex; do not accept a worker's self-report.
3. Keep the entitlement boundary configurable and deny-all by default until the real API adapter is supplied. Never invent endpoints or credentials.
4. Keep presentation behind a `PetVisualBridge`-style contract. Summon success requires ownership, pack-version compatibility, and a successful visual bridge.

Completion criterion: scope, risk, authority, and evidence owner are recorded before mutation.

## 2. Enforce runtime safety

The loader-neutral controller must reject unknown IDs, malformed requests, non-owned pets, non-cosmetic profiles, wrong pack versions, and missing visual bridge state. It must enforce one active pet per subject and clear state on unsummon, disconnect, world transfer, replacement, and entitlement revocation.

Guard external callbacks:

- Entitlement-provider exceptions become denial/revocation, never command crashes.
- Pack-handshake exceptions reject summon.
- Visual summon exceptions roll back authoritative state.
- Visual cleanup exceptions cannot prevent authoritative session removal.
- Before replacing a different active pet, clear the previous presentation; preserve it on a rejected new request.
- Synchronize controller transitions or otherwise prove per-subject replacement cannot race.

Completion criterion: negative tests cover unknown/unowned/wrong-pack/missing-bridge, revocation/lifecycle cleanup, throwing entitlement, and selector parity.

## 3. Keep generated contracts deterministic

Derive runtime catalog entries from the published model manifest. Stable string IDs remain the commerce key; `custom_model_data` is generated as contiguous `1..N` in manifest order, never hand-maintained. Validate:

```text
python3 tools/generate_blockbench_models.py --check
python3 tools/validate_pet_assets.py
python3 tools/generate_runtime_catalog.py --check
python3 tools/validate_runtime_catalog.py
python3 tools/validate_multiloader_matrix.py --root .
```

The carrier model overrides, runtime catalog, model manifest, and resource-pack model keys must agree exactly. Reject forbidden gameplay fields and non-cosmetic profiles.

Completion criterion: all counts/parity checks pass with the expected catalog size and selectors.

## 4. Make pack checks read-only

`tools/build_resourcepacks.py --check` must validate existing `resourcepack/build/mc-*` outputs without deleting or rewriting them. Prove this with a before/after digest of the generated tree, then run:

```text
python3 tools/build_resourcepacks.py --check
```

A build mode may replace outputs; check mode may not. Add cache/build/run/transformer exclusions to `.gitignore` and verify staged paths, not merely filesystem presence.

Completion criterion: check mode returns zero and generated-output digest is unchanged.

## 5. Build every matrix cell independently

Use Java 17 for 1.18.2/1.19.2/1.20.1, Java 21 for 1.21.1, and Java 25 for a 26.x NeoForge lane. Run each cell with its own wrapper and capture a result for every loader:

```text
mc-1.18.2: Fabric + Forge
mc-1.19.2: Fabric + Forge
mc-1.20.1: Fabric + Forge
mc-1.21.1: Fabric + NeoForge
mc-26.1.2: NeoForge (independent ModDevGradle build, outside the root graph)
```

Nine cells when a 26.1.2 lane exists, eight otherwise. The gate is "every cell the repo's release workflow declares", not a hardcoded count — read `.github/workflows/release.yml` for the matrix and note that its `test "$(...|wc -l)" -eq N` assertion makes adding a cell a release-contract change.

Version-specific deltas are expected: command callback signatures and `sendSuccess` supplier forms differ; 1.21.1 uses NeoForge and Java 21. Do not promote a common compile to loader compatibility.

Completion criterion: every declared loader output builds successfully, with only known non-fatal warnings documented.

## 6. Pin, review, accept

Stage only intended source/docs/tools and compute an immutable candidate tree:

```text
git add <scoped paths>
git diff --cached --check
git write-tree
```

Send the exact tree to independent Sol review. Sol must inspect the candidate/index, rerun read-only gates, inspect canonical jars if present, scan for credentials/endpoints/cache pollution, and return `ACCEPT`, `REJECT`, `ESCALATE`, or `OPERATOR_ACTION_REQUIRED`. Candidate acceptance never authorizes an external effect.

Parent must independently verify Sol evidence against the same tree. If a finding changes source or candidate hygiene, reject the pin, fix, restage, recompute the tree, and rerun Sol. Do not carry a verdict across pins.

Completion criterion: Sol explicitly accepts the exact tree and parent checks reproduce the result.

## 7. Commit and publication boundary

After acceptance, commit locally and verify:

- commit tree equals the accepted candidate tree;
- worktree is clean;
- canonical jar metadata/catalog evidence remains valid;
- remote ref is unchanged until publication authority exists.

Push or deploy only after separate explicit pinned authority. Verify the resulting remote/deployed handle after the effect.

## Common Pitfalls

1. **Staging build debris:** `.gradle`, `build`, `run`, transformer caches, logs, and generated classes are not candidate source. Fix `.gitignore`, reset the index without deleting work, and restage.
2. **Trusting a stale verdict:** any source, validator, or staged-path change invalidates the old tree pin. Recompute and rerun independent review.
3. **Treating `--check` as harmless by name:** inspect implementation and prove output hashes stay unchanged.
4. **Replacing state before visual cleanup:** clear the prior visual only after the new authority decision is accepted; roll back authority if cleanup or new summon throws.
5. **Using object identity for IDs:** compare `PetId` by value, not `!=`.
6. **Treating generated packs or jars as live proof:** artifact presence proves packaging only, not client delivery, rendering, commerce, or production health.
7. **Inventing entitlement integration:** keep the provider interface fail-closed until the owner supplies the real route and approved data path.
8. **Publishing with broad “continue” language:** commit is local; GitHub push, deployment, messaging, and production effects require explicit authority.

## Verification Checklist

- [ ] Risk and authority classified; sensitive data avoided.
- [ ] Runtime rejects unsafe requests and cleans lifecycle/replacement state.
- [ ] Callback exceptions fail closed.
- [ ] Catalog, selectors, carrier overrides, models, and packs are parity-checked.
- [ ] Pack check is read-only by digest.
- [ ] All eight loader cells build independently with correct JDKs.
- [ ] Staged tree is clean of caches/secrets and pinned immutably.
- [ ] Independent Sol review accepts the exact candidate tree.
- [ ] Parent reproduces evidence before commit.
- [ ] Commit tree and remote/deploy handle are verified after any authorized effect.
