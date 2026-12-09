# Multi-tenant control-plane API security review (Rust/axum + Postgres RLS)

Recipes from a read-only OWASP-API-Top-10 review of a SaaS control-plane console
(`tectonic-agents/control-plane`, 2026-07-12). Applies to any authenticated
multi-tenant HTTP backend that isolates tenants with Postgres Row-Level Security
and layers RBAC on top. Review is against a **written release gate** doc
(here `ENTERPRISE-API-SECURITY.md`) — read it FIRST and turn every clause into a
checklist item; findings that cite the gate clause they violate land harder.

## Highest-leverage technique: detect ORPHANED / dead-code routes

The single most important finding of the session, and the one that flipped the
verdict. New handler modules can exist on disk, look complete, and still be
**wired into nothing** — so they neither exist at runtime nor get tested.

Check, in order:
1. **Module registration.** Are the new modules declared in the crate root
   (`src/lib.rs` `pub mod foo;`) and mounted in the router (`src/main.rs`
   `.merge(foo::routes())` / `.route(...)`)? Grep:
   `pub mod (mod_a|mod_b)|::routes\(\)|\.merge\(` across `src/`. If the only
   place the wiring appears is a `*-NOTES.md` or a doc/comment, the code is orphaned.
2. **Test compilation proves it.** Rust `#[cfg(test)]` blocks in an unregistered
   module are **never compiled**. Run the suite and read the module prefixes:
   `cargo test 2>&1 | tail`. If you see `64 passed` but zero tests named
   `mod_a::tests::*` / `mod_b::tests::*` even though those modules clearly have
   `#[cfg(test)] mod tests`, the modules are not in the tree. That mismatch is
   your proof, not a guess.
3. **Watch for "tested then reverted" notes.** A worker note saying
   "temporarily registered in lib.rs, ran cargo test, then reverted lib.rs"
   is the smoking gun — the feature was validated in a state that no longer exists.

Report this as CRITICAL with two-faced impact: (a) feature silently absent, and
(b) wiring it as-is ships every latent defect at once with no integration test
ever having run. Gate the wiring behind fixing the other findings first.

## RBAC: "role resolved then discarded" (broken function-level authz, OWASP API5)

Very common in RLS-first codebases: authors lean on RLS for *tenant* isolation
and forget *role* enforcement within the tenant. The tell is a resolver that
returns `(tenant_id, role)` and every mutating handler binding the role to `_`:

```
grep -n "let (tenant_id, _role)" src/    # and "_role)" generally
```

Every hit on a *mutating* handler (POST/PUT/DELETE) is a finding: a `member` can
perform owner/admin actions — invite teammates (often able to grant `owner`),
remove members, overwrite/delete provider secrets, mint/revoke bearer tokens,
escalate agent trust tiers. RLS does NOT save you here — the row is in the
caller's own tenant, so the policy passes. Fix = a `require_role(role, &[..])`
gate after tenant resolution. Demand an RBAC matrix test (member→403,
admin/owner→2xx) per route/verb before sign-off.

Related structural finding: **last-owner / self-removal lockout.** A membership
DELETE with no "is this the last owner?" guard is an account-takeover / DoS
primitive even after RBAC is added. Check for a `count(*) ... role='owner'` guard.

## RLS + envelope-crypto + schema verification recipe

Grep/read checklist for the isolation + secrets layer:

- **FORCE RLS, not just ENABLE**, on every tenant table, WITH a policy carrying
  BOTH `USING` and `WITH CHECK` (WITH CHECK blocks forged cross-tenant INSERTs).
  Grep the migration: `ENABLE ROW LEVEL SECURITY|FORCE ROW LEVEL|WITH CHECK`.
- **App role is NOBYPASSRLS / non-superuser**, and startup asserts it
  (`SELECT rolsuper, rolbypassrls ... current_user` → refuse to boot). Admin/
  BYPASSRLS pool is a SEPARATE role used only pre-auth (token lookup) and provisioning.
- **`tenant_conn` binds the tenant as a parameter** to `set_config('app.current_tenant', $1, true)` — never string-interpolated. `is_local=true` = SET LOCAL.
- **Grants for the app role on NEW tables** — a classic gap ("lesson from 0004
  grant gap"). Missing grants fail loud at write time, so LOW/MEDIUM, but flag it.
- **Envelope encryption AAD binds `{tenant}:{kind}:{id}` at BOTH the payload and
  the DEK-wrap layer** so a ciphertext copied into another tenant's row fails the
  GCM tag. Look for a cross-tenant ciphertext-swap unit test; its presence is a
  strong positive signal.
- **`ON CONFLICT (cols)` must have a matching UNIQUE constraint/index.** A real
  CRITICAL here: `provider_keys` had only `id PRIMARY KEY` but `upsert_key` used
  `ON CONFLICT (tenant_id, provider)` → Postgres error 42P10 at runtime, or
  duplicate secret rows if "fixed" by dropping the clause. Cross-check every
  `ON CONFLICT (a, b)` in code against a `UNIQUE (a, b)` / `PRIMARY KEY (a, b)`
  in the migrations. Grep: `ON CONFLICT` in src, then `UNIQUE|PRIMARY KEY \(` in migrations.

## Latent SSRF in schema-without-code + inventory findings (OWASP API7/API9)

- A migration can define SSRF-relevant columns (`panel_url`, `modpack_url`,
  `webhook_url`, stored upstream credentials) before any fetching code exists.
  Flag as HIGH/AT-RISK: the routes that consume them MUST NOT ship without
  `https`-only scheme allowlist + post-DNS-resolution IP blocklist
  (loopback/link-local/RFC1918/ULA + cloud metadata 169.254.169.254) applied
  again after each redirect + fail-closed per-tenant allowlist.
- **"Named modules absent" is itself an inventory finding.** If the task names
  routes/modules (`connections`, `servers`, `chat`) that don't exist in the tree,
  say so explicitly and refuse to sign them off — do not infer they're fine.

## Verdict discipline for security sign-off

The user wanted an explicit "safe for public production exposure NOW?" verdict.
State it first, unambiguously (NOT SAFE / SAFE), list the blocking CRITICAL/HIGH
by id, then the passing foundations, then the required-before-ship checklist.
Every finding: severity, exact `file:line`, exploit scenario, concrete fix. Map
findings to the OWASP API Top 10 in a table so coverage is auditable. Write the
full report to the requested path AND print the CRITICAL/HIGH summary + verdict
inline (don't make the user open the file to learn if they can ship).
