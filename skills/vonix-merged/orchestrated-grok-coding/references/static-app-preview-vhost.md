# Serving a built static admin app on its own preview host

Use when a candidate SPA/static app must be served on a non-production hostname so the owner can evaluate it against real data, without touching the production deploy tree.

## Build config as a hard worker constraint

The preview vhost's `location` blocks decide which asset paths are reachable. A Vite build emits hashed assets at the dist root by default (`/index-<hash>.js`), and those **collide with reserved single-segment locations** on the host. Any of these silently breaks the app while the build and the gates all pass:

- a top-level asset path shadowed by a `location /api/` or `location /admin/` block;
- a prefix or regex location that matches the asset filename (an `admin`-prefixed matcher catches `/admin-<hash>.js` and `/admin-<hash>.css`);
- `try_files $uri $uri/ =404` combined with a directory prefix that fails to resolve.

**Put the constraint in the worker brief as a build requirement**, not as a post-build fix: the candidate must emit all hashed assets under a real subdirectory (`/assets/`, `/fonts/`, …). Setting Vite's `build.assetsDir` is the usual mechanism. A brief that omits this sends the worker to a correct build that cannot be served.

This is a brief-time rule because the failure is invisible to the worker's own gates: `npm run build`, typecheck, lint, and an index-reference check all pass on a dist whose asset paths the preview host cannot serve.

## Verify a preview hostname before configuring it

A hostname existing in DNS proves nothing about what serves it. On a host with a `default_server` catchall, **every** unknown path and hostname returns a successful HTTP status — the catchall answers 200 for any host and `try_files … /index.html` swallows unknown routes. An HTTP check therefore cannot distinguish "the new vhost is live" from "the catchall is answering".

- **Body-verify, not status-verify**: compare the response body/title against the catchall's page. A catchall serving a `DOMAIN NOT FOUND` page still returns HTTP 200.
- Check matrix: DNS resolution, active vhost file presence (`sites-enabled`, not just `sites-available`), the vhost's `root`/`proxy_pass`, certificate coverage, and whether the name already exists under a `_retired/` directory.
- A vhost sitting in `sites-available/_retired/` is **not active** — a name can be retired while its DNS record still resolves. Reviving it is a deliberate act, not an accident to be assumed away.

## Owner-named preview hostnames

The owner may name a preview host that does not match the project's own configured name, and the two can both resolve in DNS. Do not silently pick one: state both, name which is live, which is retired, and which is a catchall, and get an explicit choice. Serving a preview on the wrong hostname produces a "not working" report that costs a full debugging cycle to trace back to a naming mismatch.

## Reuse an existing certificate when it already covers the name

A wildcard-or-SAN certificate already in use for the base domain also covers sibling subdomains — the production admin vhost can serve a preview hostname using the base-domain certificate. Check the existing `ssl_certificate`/`ssl_certificate_key` paths already working on the sibling vhost before requesting a new issuance. Do not infer certificate coverage from the certificate's filename alone; read the paths the working vhost actually uses.

## Preview host must not become a second writer

When the preview is served against the REAL production API so the owner can evaluate it with live data:

- keep the preview vhost's `root` on a **separate** deploy path from the production tree — never repoint the production root at an unverified candidate;
- pin the data contract as read-only for the candidate and disqualify any candidate that needs a write path to demonstrate its feature;
- keep mock and fixture data out of the shipped build entirely; a failed live fetch renders an honest error/empty state rather than rendered sample data;
- treat serving the preview, publishing it, and any cutover as **separate effects** from candidate acceptance — each needs its own authority.

## Rollback-tree hygiene around a preview root

Preview and rollback trees accumulate beside the live `dist` and are usually the bulk of the untracked files that pollute a repository `status`. Before proposing deletion:

- classify each tree by **observed** identity — `index.html` content hash, mtime, and whether any active config references it — not by directory name;
- confirm the currently-served tree is the one the active vhost `root` points at, and leave it untouched;
- expect several mutually distinct superseded trees; distinct hashes mean they are genuinely different builds, so none is a duplicate of another;
- these directories are typically owned by the service user while the agent runs as root — note the owner mismatch when reporting, and require explicit confirmation before removal because rollback data is protected by standing owner preference.
