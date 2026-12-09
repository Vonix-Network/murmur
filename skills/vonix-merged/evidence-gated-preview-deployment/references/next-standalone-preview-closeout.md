# Next standalone preview closeout

Use this reference after an accepted Next standalone candidate is ready for preview staging.

## Materialize the deployable tree explicitly

Do not assume `.next/standalone` contains every runtime asset. Inspect its top-level entries first. A standalone copy may contain `server.js`, `.next`, `node_modules`, and `package.json` while omitting source `public/` and build `.next/static`.

Build a materialized tree from the exact accepted candidate:

```text
materialized/
  <- copy .next/standalone contents
  <- copy public/ to materialized/public/
  <- copy .next/static/ to materialized/.next/static/
```

Use explicit destination paths (`cp -a public materialized/public`, `cp -a .next/static materialized/.next/static`) rather than relying on ambiguous trailing-slash behavior. Preserve the candidate source; this is artifact materialization, not a source edit.

Before activation, assert:

- `.next/BUILD_ID`, `server.js`, `node_modules`, `public/`, and `.next/static/` exist;
- no internal symlinks remain in the materialized tree;
- all files are readable by the non-root preview user (`0644` files, `0755` directories, ownership verified);
- the materialized artifact manifest records every regular file, byte count, SHA-256, build ID, source-tree digest, and symlink count;
- the staged release manifest exactly equals the materialized manifest.

A failed or incomplete stage must be removed or retained only as clearly inactive evidence before a new unique release is staged. Never point `current` at it.

## Local runtime gates

Run the materialized `server.js` on a disposable loopback port before cutover. Check `/`, `/login`, `/pricing`, `/docs`, one representative public asset, `/.env`, and `/server.js`. A standalone origin may return `404` for `/healthz` when health is intentionally owned by nginx; do not add an application health route merely to satisfy the proxy check.

## Systemd identity read-back

When binding the preview service to a new candidate, update both the unit `Description=` and any identifying comments in the unit/vhost. Comments do not update systemd's loaded description. Run `systemctl daemon-reload`, then read back `systemctl show ... -p Description`, service PID, start timestamp, working directory, and current target. Keep the old release and config backups intact.

## Cloudflare-fronted edge probes

For Cloudflare-fronted previews, use a normal explicit user agent with curl/HTTP2 for the public matrix. A client-specific 403 is not automatically an origin failure; rerun with the standard edge probe and compare origin host-header evidence. Do not weaken WAF/nginx policy based on one client. Record the actual route statuses, body marker, `X-Robots-Tag`, security headers, cache behavior, and containment results for `/.env`, `/server.js`, and backup-like paths.

## Browser gate remains independent

HTTP, origin, and rendered HTML assertions do not prove browser interaction. If no supported browser is available, report deployment/runtime as successful but overall preview verification as `PARTIAL`, with browser status explicitly `UNAVAILABLE`. Do not infer saved theme persistence, mobile behavior, hydration, focus, or keyboard behavior from curl or source text.
