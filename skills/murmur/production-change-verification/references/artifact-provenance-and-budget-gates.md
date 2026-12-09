# Artifact provenance and review-budget gates

Use this reference when a production deployment has source/live version drift or a required external-model review is part of the acceptance chain.

## Provenance reproduction

Check each layer independently; do not infer one from another:

```bash
# declared and lockfile-resolved dependency
node -e 'const p=require("dashboard/package-lock.json"); console.log(p.packages["node_modules/next"].version)'

# installed build dependency
node -e 'console.log(require("./dashboard/node_modules/next/package.json").version)'

# standalone build dependency
node -e 'console.log(require("./dashboard/.next/standalone/node_modules/next/package.json").version)'
```

If these disagree, run `npm ci` in the bounded source tree, rebuild with production flags and mocks disabled, then recheck all three. Do not stage or deploy the stale artifact.

For Rust and service releases:

- production must consume `target/release`, never `target/debug`;
- release IDs must identify the reviewed source commit;
- refuse dirty checkouts when an ID based only on `HEAD` would mislabel uncommitted content as immutable;
- stage migrations and checksums with the binary;
- compatibility/restage helpers must fail closed rather than mutate an active release in place;
- after any local repair, read back the active symlink, service state, and health/readiness. Local gates do not prove a live cutover.

## Review-route budget behavior

Preflight the exact provider alias, model ID, and wire protocol with a tiny non-sensitive probe. If the required full review then returns an entitlement/credit error, classify the review as blocked (`E-PROVIDER`) and preserve the candidate. Do not:

- call the provider failure a review verdict;
- substitute another model without explicit route approval;
- mark the platform ready from parent-owned tests;
- let a worker's partial output become acceptance evidence.

A successful tiny probe proves reachability only, not sufficient budget for a substantive review. Record both separately.

## Acceptance distinction

A source rebuild that passes tests is a candidate result. Production readiness additionally requires artifact provenance, live-path read-back, required independent review, and any owner-authorized effect. A blocked verifier leaves the candidate unaccepted until the exact verifier route is restored or an explicitly approved equivalent route is used.