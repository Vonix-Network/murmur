# Dashboard preview deployment reference

Use this reference for an owner-authorized dashboard-only live preview when the repository is dirty and the full product candidate is not accepted.

## Scope contract

Allowed:

- Build and stage the dashboard standalone artifact.
- Atomically change `/opt/tecton-dashboard/current`.
- Restart `tecton-dashboard.service`.
- Verify public dashboard routes and visual rendering.

Excluded unless separately authorized and gated:

- Control-plane binary or migrations
- Database/RLS changes
- Tenant runtime provisioning
- Fleet/node activation
- Panel-MCP effects
- Billing/Stripe
- DNS/TLS cutover
- Publication or customer launch

## Pin and preflight

Record:

- repository, branch, exact HEAD, and dirty-tree status;
- dashboard-only changed-path hashes;
- live `current` target, service unit, PID/start time;
- build output and framework provenance;
- previous release as rollback target;
- excluded effect domains.

A dirty tree is not a valid whole-product immutable release. A dashboard preview can still be bounded if only the dashboard artifact is staged and unrelated source is not activated.

## Build gates

Run from `dashboard/`:

```bash
npm run typecheck
NEXT_PUBLIC_USE_MOCK=0 npm run build
npm run lint
```

Also run `git diff --check` from the repository. Assert the framework version in `package-lock.json` equals the version in `.next/standalone/node_modules/<framework>/package.json`.

## Stage and checksum

Use a unique release path such as:

```text
/opt/tecton-dashboard/releases/dashboard-preview-<UTC>-<HEAD>-<BUILD_ID>
```

Copy `.next/standalone`, then `.next/static` and `public/` if present. Keep the old release. Set root ownership and read-only file modes as required by the service contract.

Generate the checksum list without including the checksum file:

```bash
cd "$release"
find . -type f ! -name SHA256SUMS -print0 \
  | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
sha256sum -c SHA256SUMS
```

Pitfall: generating `SHA256SUMS` with `find . -type f` includes the checksum file itself. Verification then fails on `./SHA256SUMS`. Remove and regenerate it with `! -name SHA256SUMS` before restarting.

Atomically repoint the symlink only after staging and artifact checks pass:

```bash
ln -sfn "$release" /opt/tecton-dashboard/current
```

## Activation and read-back

Restart only the dashboard service. Verify:

```bash
systemctl is-active tecton-dashboard.service
systemctl show tecton-dashboard.service \
  -p ActiveState -p SubState -p MainPID \
  -p ExecMainStartTimestamp -p ExecStart --no-pager
readlink -f /opt/tecton-dashboard/current
```

Require a new PID/start timestamp and a checksum read-back. Retain the previous release for rollback.

## Public verification

Probe representative routes over normal certificate-verified HTTPS:

```text
/
/pricing
/status
/showcase
/beta
/app
/admin (expected redirect may be 307)
/api/healthz
```

Inspect security headers and visually inspect at least one changed public page with a browser. A 200 route or coherent screenshot proves rendering only; it does not prove authentication, live API connectivity, tenant runtime, fleet activation, billing, or customer readiness.

### Visual report reconciliation

Treat a screenshot report of a blank, missing, or clipped section as a hypothesis until it is reconciled with a fresh live DOM check at the exact public URL. For the changed page, inspect expected marker text, computed `display`/`visibility`/`opacity`, bounding rectangles, document height, and `scrollWidth`; inspect browser resource entries for the page's public API calls. Scroll through the page and capture a follow-up screenshot after animation/data loading before deciding on rollback or another mutation. This avoids mistaking below-fold content, reveal timing, or API-populated cards for absent content.

Keep public probes certificate-verified. Do not use `curl -k` or equivalent TLS bypasses; a successful response over disabled verification is not valid public evidence.

## Reporting

Report:

- exact live preview URL(s);
- source HEAD and release path;
- primary artifact hash and checksum status;
- service PID/start time and health response;
- rollback target;
- dashboard-only scope and excluded effects;
- full-product acceptance and remaining launch blockers separately.
