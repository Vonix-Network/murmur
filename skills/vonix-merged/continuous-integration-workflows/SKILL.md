---
name: continuous-integration-workflows
description: Build and validate production-grade CI workflows for polyglot repositories, including locked dependency installs, caching, deterministic builds, schema/migration checks, shell validation, and redacted secret scanning.
license: MIT
author: Hermes Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/continuous-integration-workflows sha256:0f093ffc22194d22; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Production CI Workflows

Use this skill when creating or hardening CI for one or more application components, especially polyglot repositories where each job needs different toolchains and validation semantics.

## Goals

A production CI workflow should be reproducible, least-privileged, cache-aware, bounded by timeouts, and split into independently diagnosable jobs. It must run the repository's real commands, not generic substitutes.

## Procedure

1. Inspect before editing.
   - Identify manifests, lockfiles, toolchain pins, package scripts, migrations, tracked shell files, existing workflows, build-time environment reads, and dirty user changes.
   - Do not modify unrelated dirty files merely to make a new CI gate pass; report pre-existing failures clearly.

2. Design isolated jobs.
   - Separate language builds, dashboard builds, schema checks, shell checks, and secret scanning so failures are attributable and parallelizable.
   - Set `permissions: contents: read`, job timeouts, and concurrency cancellation.
   - Pin action major versions or immutable container versions. Avoid floating `latest` in committed workflows.

3. Enforce lockfiles and deterministic inputs.
   - Rust: use `--locked` for check/test/build and install explicit components such as `rustfmt`.
   - Node: use `npm ci`; do not globally set `NODE_ENV=production` before installation when TypeScript/build tooling lives in `devDependencies`.
   - Set explicit build-time public environment values. For applications with mocks, explicitly select mock-on or mock-off rather than relying on defaults.

4. Cache dependencies safely.
   - Key caches from lockfiles through ecosystem-aware actions (`setup-node` npm cache, `rust-cache`, etc.).
   - Cache build outputs only when the action handles invalidation correctly. Caches accelerate CI but must never be required for correctness.

5. Validate migrations against a clean database where feasible.
   - Check migration filename grammar, lexical ordering, and contiguous sequence numbers.
   - Reproduce the production role/ownership model before applying migrations.
   - Execute every migration on the declared database version, then assert schema invariants such as ownership, role flags, grants, and RLS.
   - Treat explicitly documented global/admin-pool tables as narrow exceptions; never weaken the assertion for an entire directory or naming family.

6. Validate shell and YAML.
   - Run `bash -n` over every tracked Bash script, using NUL-delimited file lists.
   - Run ShellCheck. If the repository already has unrelated lower-severity debt, choose and document a severity threshold rather than silently rewriting out-of-scope files.
   - Validate GitHub Actions with `actionlint`, preferably using a pinned binary/container in reproducible validation.

7. Scan secrets without disclosure.
   - Scan full Git history (`fetch-depth: 0`) when practical.
   - Always enable complete redaction and avoid verbose finding output.
   - If reviewed historical fixtures trigger scanners, use exact finding fingerprints in a dedicated ignore file. Never path-wide allowlist test directories, and never store matched secret values in baselines.
   - Verify the ignore mechanism by rerunning the scanner; a new finding in an allowlisted file must still fail.

8. Exercise the workflow commands locally.
   - Run format, compile/typecheck, tests, deterministic builds, schema checks, shell/YAML validation, and secret scans.
   - Distinguish implementation failures from pre-existing repository failures. Do not claim all gates pass if a required gate correctly detects existing drift.

## Common Pitfalls

- A global `NODE_ENV=production` can cause `npm ci` to omit build-only dev dependencies.
- Database migrations may need database ownership or extension privileges beyond schema `CREATE`; reproduce the real bootstrap contract.
- Connecting directly as a passwordless test role may fail locally. Authenticate as the service superuser and `SET ROLE` when that accurately models migration ownership.
- A generic `tenant_id` invariant can misclassify intentionally global webhook-binding tables. Require documented, exact exceptions.
- Hosted secret-scanning actions may have organization licensing requirements. A pinned official scanner container avoids hidden licensing dependencies.
- Gitleaks baseline reports can compare more than fingerprints and may retain sensitive fields. Prefer native fingerprint ignore files containing only commit/path/rule/line identifiers.
- `cargo fmt --check` can expose broad pre-existing drift. Keep the gate, avoid out-of-scope source rewrites, and report the blocker.

## Verification Checklist

- Workflow parses and passes `actionlint`.
- Every tracked shell script passes syntax checking; ShellCheck policy is explicit.
- Locked installs are used for every ecosystem with a lockfile.
- Dashboard build mode and public environment are explicit.
- Fresh-database migrations and post-migration invariants pass.
- Secret scan covers history, redacts output, and fails on unreviewed findings.
- Cache keys derive from lockfiles/toolchain context.
- Required jobs have timeouts, minimal permissions, and clear names.
- Local execution results are reported, including any pre-existing failures.

## Reference

See `references/rust-next-postgres.md` for a condensed Rust control-plane, Next dashboard, PostgreSQL migration, and Gitleaks implementation pattern.
