# Service deployment

Use for nginx/systemd builds, reloads, restarts, or static/runtime service cutovers. Pin the source path, deployed target, service/vhost, intended scope, and rollback location. Source-present is not deployed proof.

Before mutation: inspect live config/state, back up the exact target, build in approved staging, validate config, and preserve sibling/user changes. After mutation: read back the deployed artifact, run deterministic checks, verify service state and user path/HTTP behavior, then report any stale-cache or external-DNS blocker. Do not call `active` alone health.

Detailed branches: `references/deploying-vonix-services-systemd-nginx.md`, `references/gated-subdomain-deployment.md`, `references/service-restart-discipline-operator-stated-rule.md`, `references/vonix-catchall-404.md`, and `references/home-site-service-worker-cache.md`.
