# Sol's Agent Routing Recommendations — Vonix Stack
*Generated 2026-07-19 via G0I/Sol consultation on actual Vonix workflows*

## 1. Replace informal dispatch with a typed ticket contract

Every non-trivial ticket should carry:
```yaml
ticket:
  domain: tecton_backend  # minecraft_mod | paper_plugin | tecton_backend | dashboard | discord | panel_ops | infra | security_audit | skill_authoring
  work_type: implementation  # investigate | design | implement | verify | operate | publish
  risk:
    security: high
    data_integrity: high
    financial: none
  scope:
    paths:
      allow: [crates/api/src/, migrations/]
      deny: [billing/, auth/]
  characteristics:
    ambiguity: medium
    deterministic_validation: high
  acceptance_profile: tecton_rls_backend_v3
```

## 2. Route Grok by VERIFIABILITY, not just category

**Good Grok tasks (use aggressively):**
- MUI components with screenshots, type checks, lint
- Discord presentation commands with mocked interactions
- Modpack manifest normalization with API/schema validation
- Server config analysis or plan generation
- Mechanical code changes with strong compilation/tests

**Bad Grok tasks (even if they look "light"):**
- Live Pterodactyl mutations
- Player-data operations, backup deletion/restore
- Mod publishing and release metadata
- Auth or RLS changes
- Billing arithmetic
- Database migrations touching existing data
- VonixGuardian rollback/permission logic
- Anything whose correctness depends on accurately discovering undocumented repository behavior

**Replace the 3-turn stall rule with evidence-based escalation triggers:**
- Claims files, APIs, or dependencies that don't exist
- Two failed attempts against the same acceptance check
- Scope expansion beyond ticket contract
- Contradictory explanations between turns
- Missing evidence for an asserted result
- Risk classification discovered to be too low

Luna receives Grok's prior work as an **untrusted research packet** — must independently confirm repo facts.

## 3. Workers return `candidate_complete`, not `success: true`

Required result envelope:
```yaml
result:
  status: candidate_complete
  changed_files: [...]
  requirements:
    R1: satisfied
    R3: uncertain
  evidence:
    - check: cargo_test
      exit_code: 0
  assumptions:
    - "Existing workspace membership is authoritative."
  unresolved:
    - "Historical rows with null workspace_id not present locally."
  confidence:
    overall: 0.78
    lowest_area: migration_existing_data
  recommended_next_action: independent_acceptance
```

## 4. Domain-specific acceptance profiles

**NeoForge/Fabric mods:**
- Compilation for every loader+MC version combination
- Mixin/refmap validation
- Common code must not import loader-specific classes
- Dedicated-server classloading check
- "Build passed on one subproject must not count as completion"

**Tecton RLS/auth:**
- Full tenant isolation matrix: A can access A, A cannot read/update/delete/infer B
- Unauthenticated fails closed
- `WITH CHECK` tested separately from `USING`
- API-mediated AND direct table access both tested

**Migrations:**
- Upgrade from production-shaped schema (not fresh DB)
- Lock duration risk assessed
- Backfill resumability
- Rollback strategy defined
- RLS enabled/forced on new tables

**Credit wallets:**
- No negative balance (invariant test)
- Idempotency keys prevent double charge (concurrency test)
- Ledger sum reconciles with cached balance
- Concurrent reservations can't overspend
- Retry after timeout cannot duplicate financial effect

**Dashboard/UI:**
- Type check + lint + prod build + screenshots at breakpoints
- Loading/empty/error/disabled states tested
- No hydration errors
- No secrets in client bundles
- "A screenshot is more valuable than a prose claim the UI looks professional"

**VonixGuardian:**
- Define "CoreProtect parity" as a versioned coverage matrix
- Test: block states with full metadata, containers/inventories, fluids/explosions/piston/entity-caused changes
- Batch rollback ordering
- Interrupted rollback resumability
- Re-running same rollback safely
- Actor identity for automated changes

**Panel/infra ops:**
- Always separate `plan` from `apply`
- Never let an agent both infer target from ambiguous context AND execute a destructive operation

## 5. Call Sol earlier — at decision boundaries, not as rescue

Add a **short Sol preflight** for:
- New trust boundary or auth model
- New RLS policy family
- Payment/credit invariant changes
- Irreversible data migration
- SSRF-capable network functionality
- Guardian rollback semantics
- Public upload/archive extraction/modpack ingestion
- Broad multi-component refactor with unclear ownership

*"Do not call Sol early because a task is large. Call it when a wrong premise would make downstream implementation expensive or dangerous."*

Terra/Luna implements inside that envelope. Sol returns for re-verification only.

## 6. Security audit workflow — 4 additional constraints

Current Sol→Terra/Grok→Sol-verify pattern is strong. Add:
1. **Freeze audited revision:** every finding references a commit + exact code location
2. **Stable finding IDs** with severity, exploit preconditions, required property, verification procedure
3. **Implementers map diffs and tests back to finding IDs**
4. **Re-verification checks both remediation AND new attack surface**

"Sol's original remediation suggestion should not become unquestionable — the acceptance property matters more than the proposed patch."

## 7. Formal session pinning format

```yaml
session:
  ticket_id: TECTON-1842
  base_commit: 91d6c2a
  stack:
    rust_toolchain: "1.88.0"
    node: "22.17.0"
    minecraft: "1.21.1"
    neoforge: "21.1.172"
  decisions:
    - D1: "Wallet ledger is append-only. (authority: architecture)"
  invariants:
    - "Cross-tenant access fails closed."
    - "Publishing is forbidden."
  observed_facts:
    - "F1: agents.workspace_id is NOT NULL (source: migrations/014_agents.sql)"
  hypotheses:
    - "Historical production rows contain no orphaned workspace IDs."
  prior_attempts:
    - model: grok
      outcome: rejected
      failed_gate: rls_cross_tenant
```

## Sol's priority order for Vonix

1. Add ticket and result schemas
2. Add acceptance profiles for Tecton RLS, multi-loader builds, panel mutations
3. Replace Grok 3-turn rule with evidence-based escalation
4. Introduce pinned handoff format
5. Add early Sol preflight triggers (decision boundaries, not rescue)
6. Version and regression-test skills
7. Collect accepted-work telemetry before integrating Qwen broadly

> "Cheap models are safe to use aggressively where validation is cheaper than reasoning.
>  Where output cannot be validated cheaply — production ops, authorization, money,
>  migrations, rollback semantics — route for correctness before generation begins."
