# Rust + Next + PostgreSQL CI Pattern

## Rust job

- Install stable Rust plus `rustfmt`.
- Cache with the crate/workspace path mapped to `target`.
- Run:

```bash
cargo fmt --all -- --check
cargo check --locked --all-targets
cargo test --locked --all-targets
```

Keep formatting as a separate step so drift is immediately attributable.

## Next dashboard job

Use `actions/setup-node` with a fixed major Node version, npm caching, and `cache-dependency-path` pointing to the dashboard lockfile.

```bash
npm ci --ignore-scripts --no-audit --no-fund
npm run typecheck
NEXT_PUBLIC_USE_MOCK=0 \
NEXT_PUBLIC_CONTROL_PLANE_URL=https://ci.invalid \
NEXT_TELEMETRY_DISABLED=1 \
npm run build
```

`https://ci.invalid` is deterministic and cannot accidentally target a live backend. Confirm the build performs no network fetches before adopting it.

## PostgreSQL migration job

Start the same PostgreSQL major version used in production. A helper script should:

1. Gather `migrations/*.sql` with stable lexical sorting.
2. Enforce `NNNN_slug.sql` names and contiguous numbering.
3. Create migration/admin and tenant/app roles with production-equivalent `BYPASSRLS` flags.
4. Grant schema/default privileges and transfer database ownership when migrations create extensions.
5. Apply each migration with `psql -X -v ON_ERROR_STOP=1` under `SET ROLE migration_admin`.
6. Assert table ownership, role flags, and forced RLS for tenant tables.

Use exact table-name exceptions only for documented global tables accessed solely through an admin pool.

## Shell and workflow validation

```bash
git ls-files -z '*.sh' |
  while IFS= read -r -d '' file; do bash -n "$file"; done

actionlint .github/workflows/*.yml
shellcheck --severity=error tracked-script.sh
```

A stricter ShellCheck threshold is preferable in clean repositories. Lower it only when the task includes fixing existing shell debt.

## Redacted history scanning

Use a pinned Gitleaks container and full checkout history:

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0
- uses: docker://ghcr.io/gitleaks/gitleaks:v8.28.0
  with:
    args: >-
      git --redact --verbose=false --exit-code=1
      --gitleaks-ignore-path=scripts/ci/gitleaks-ignore.txt .
```

An ignore file should contain exact reviewed fingerprints only:

```text
<commit>:<path>:<rule-id>:<line>
```

This format contains no matched secret value and still detects new findings in the same file.

## Local verification nuance

When a required gate finds pre-existing drift outside the requested ownership scope, do not remove the gate or rewrite unrelated files. Verify all remaining commands independently and report the exact failing gate and affected paths.
