# Hostname replacement versus runtime isolation

Use this reference when an owner clarifies that a preview/beta hostname should replace the project currently served there.

## Required distinction

Owner clarification resolves **target identity** only. It does not prove that the candidate can safely run on that hostname.

1. Record the clarification and preserve the prior release as an immutable rollback.
2. Inspect the candidate runtime contract before changing the vhost:
   - relative `/api/*` calls require same-origin API proxying;
   - `/socket.io/` or other WebSocket paths require upgrade-capable proxying;
   - SPA deep links require an explicit fallback or server-rendered route strategy;
   - static-only `try_files` is insufficient for a runtime-backed SPA.
3. If the candidate backend is not live, do not publish the UI as a functioning beta merely because static routes load.
4. If the only backend is a shared production service/database, treating its activation as “beta deployment” is incorrect. It is a separate production-wide effect involving shared users, data, migrations, and sibling hosts.
5. Require either:
   - an isolated beta service/port, isolated database/data scope, pinned proxy/deep-link configuration, and rollback packet; or
   - separately named owner authority for the shared backend/database activation, with its broader blast radius recorded explicitly.

## Evidence pattern

Record the exact vhost/root/current release, service/unit/port/source commit, public API and socket probes, deep-link status, migration presence, isolation state, and effects performed. A hostname replacement decision must not erase runtime/data blockers.
