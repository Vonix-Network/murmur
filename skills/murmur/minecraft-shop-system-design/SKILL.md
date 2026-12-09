---
name: minecraft-shop-system-design
description: Design secure cross-loader Minecraft shops.
license: MIT
author: Vibegon (Pargon), Hermes Agent
version: 0.1.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-shop-system-design sha256:50bdbc429eb8f0fb; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Minecraft shop-system design

Use when designing or reviewing a Minecraft shop system with command, sign, chest, server, spawn, economy, or claim-mod integration across multiple loader/version cells.

## When to Use

- Designing or reviewing command, sign, chest, server, or spawn shops.
- Adding economy, stock, refund, persistence, or claim integration.
- Auditing a cross-loader shop candidate before runtime testing.

## Do not use it when

- The task is only a normal mod port; use `minecraft-target-porting`.
- The task mutates a live server/world; use `pterodactyl-game-server-ops` and require separate owner effect authority.
- The task is only crash diagnosis; use `minecraft-runtime-bug-investigation`.

## Contract

- Pin every Minecraft version, loader, mappings, Java, Gradle/toolchain, dependency, and claim-mod API cell.
- Server authority owns money, inventory, stock, permissions, claims, refunds, and persistence.
- Client UI, signs, containers, and packets are untrusted input.
- Never promise a blanket claim bypass. Use a version-pinned adapter or protected pre-placed shop boundary.
- Design for atomic or recoverable transactions; partial effects must be visible and retryable.
- Build evidence is candidate evidence. It does not authorize deployment, publication, billing, or world mutation.

## Workflow

1. **Define surfaces.** Record supported shop types, actors, item/currency rules, ownership, claim behavior, and version matrix. Done when every requested cell is `supported`, `adapter-required`, `not-target`, or `unknown`.
2. **Define invariants.** Write authorization, item validation, stock binding, price/quantity limits, overflow behavior, refund behavior, persistence, and audit requirements. Done when invalid and partial cases have expected outcomes.
3. **Separate domains.** Keep shared transaction logic independent from loader adapters, UI, claim APIs, and Minecraft version packages. Done when no shared code imports a platform-only API without an explicit adapter.
4. **Implement one safe path first.** Prefer command/server shops, then add sign/chest views. Bind physical containers to dimension, position, block type, owner, and world identity; reject stale or moved containers.
5. **For catalogs sourced from an installed mod, enumerate from authoritative runtime data.** Derive membership from the mod's creative-tab generator, registry/config data, and dynamic variant collections; do not infer the catalog from display-name searches or filename suffixes. Expand collection-backed variants by inspecting the owning class/bytecode, and require item-form evidence before producing a listing. Treat explicit owner additions (such as decorative variant families) as additive scope and record them separately from the base tab set; an example outside the base tab is a scope discrepancy to reconcile, not a reason to omit it silently.
6. **Generate only an isolated candidate.** Keep emitted product/catalog files in a scratch candidate root until review. Do not write the server datapack, live panel, world, or installed mod tree during build/verification-only work.
7. **Test adversarially.** Cover unauthorized commands, wrong item/NBT, duplicate clicks, stale menus, partial stock removal, full inventories, overflow, refunds, disconnects, reloads, malformed saved state, and claim denial. Done when focused tests pass and failures are classified.
8. **Prove artifacts.** Build every requested cell independently; inspect metadata, representative classes, resources, and primary JARs. For generated catalogs, run a parent-owned validator for exact schema keys, registry IDs, display-name coverage, duplicates, payment/reward invariants, and filename/layout rules. Run disposable dedicated-server and user-path tests when feasible.
9. **Report honestly.** Return `CANDIDATE`, `PASS`, `BLOCKED`, or `FAIL` with exact cells, paths, commands, artifact hashes, runtime evidence, exclusions/reasons, and unresolved owner actions.

## Stop conditions

STOP if the target claim-mod version/API is missing, a transaction can duplicate or destroy value, the artifact is only a scaffold, a runtime cell is untested, or a requested bypass would exceed the approved authority boundary.

## On-demand references

| Need | Load |
|---|---|
| Full architecture, supported cells, and safe feature order | `skill_view(name='minecraft-shop-system-design', file_path='references/cross-loader-shop-contract.md')` |
| Transaction, claim, persistence, and evidence tests | `skill_view(name='minecraft-shop-system-design', file_path='references/shop-negative-cases-and-gates.md')` |

## Verification checklist

- [ ] Exact loader/version/JDK/dependency matrix is pinned.
- [ ] Shared transaction rules are server-authoritative.
- [ ] Claim integration is narrow, version-pinned, and fail-closed.
- [ ] Partial effects reconcile instead of being reported as full success.
- [ ] Every requested cell has build/artifact evidence.
- [ ] Dedicated-server and user-path gaps are explicitly reported.
- [ ] No live effect was inferred from source or build output.
