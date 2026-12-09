# Static share architecture publishing reference

This is the compact recipe for a static production share such as `share.vonix.network`.

## Known shape

- Static root: `/var/www/vonix-share/admin_share`
- Nginx vhost: `/etc/nginx/sites-available/share.vonix.network`
- Explicit exact-match allowlist; no autoindex; security headers; dotfile/backup denial.
- Existing doctrine artifacts may link to one another, so update the source plan and navigation when adding a page.

## Publish recipe

```text
inspect live URL + vhost + root + modes
→ timestamped backups of artifacts and vhost
→ write self-contained HTML/SVG candidate
→ stat mode/owner; set public static file 0644
→ add exact location = /new-file.html allowlist entry
→ nginx -t
→ reload nginx
→ curl public URL + headers/content checks
→ browser visual verification
→ report URL, backups, hashes, and blockers
```

Do not use a broad location or enable directory listing merely to make a new file visible.

## Evidence expectations

Check:

- `HTTP 200` for each intended new/updated page;
- expected title, headings, links, and diagram markers;
- `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, `X-Robots-Tag`, and HSTS remain present;
- backup-like URL returns intentional `403` under the deny regex;
- browser shows no clipped SVG, overflow, overlap, unreadable labels, or broken navigation;
- current public doctrine does not retain stale confirmed pricing/model/topology claims.

## Durable gotchas

- New files written by a generic file tool can be `0600`; nginx then reports `open() ... failed (13: Permission denied)` and returns `403`. Fix the file mode, not the security policy.
- `try_files` and exact locations should match the existing vhost style; add a dedicated exact location rather than a wildcard.
- A source/DOM check proves structure, not rendered legibility. Always perform a browser visual pass for architecture diagrams.
- A successful nginx syntax test is not proof of public reachability; verify through the real public URL/edge.
- Advisory model recommendations belong on a clearly labeled proposal page unless separately approved for active configuration.

## Temporary third-party binary/resource-pack mirror

Use this branch for an owner-authorized temporary mirror of a rights-holder's ZIP, Minecraft resource pack, installer, or similar downloadable artifact. It is a deployment recipe, not a license determination.

### Permission and pin

Before preparing publication, pin the rights-holder, durable permission source, exact artifact/version, source/project URL, exact credit, exact public URL/path, audience/server scope, temporary duration/removal condition, rollback, verifier, and separately authorized effects. An owner-reported “the author said it is fine” or a screenshot with ambiguous scope may support candidate preparation, but it does not by itself establish blanket redistribution permission. Ask for a narrow written confirmation naming the artifact, hosting/serving action, credit, and retirement condition before publication.

### Candidate and byte integrity

1. Preserve the original archive unchanged and outside the active web root.
2. Record exact byte count, archive integrity, protocol-required digest, and SHA-256. For Minecraft packs, `server.properties` uses the ZIP's SHA-1 in `resource-pack-sha1`, never the mod JAR's SHA-256.
3. Copy to a unique candidate path outside the live root; require byte-for-byte equality, exact size, and matching hashes before promotion.
4. Keep credit in the surrounding page/instructions; never inject metadata, recompress, edit, or otherwise alter an author-owned ZIP.

### Direct-download endpoint and gates

A Minecraft resource-pack URL must be a direct public HTTPS object, not a project page, and must not require a login, API key, custom request header, query credential, or short-lived signed URL. Do not expose provider API keys in client URLs. If the source provider requires client authentication, use an explicitly approved provider integration or a rights-holder-authorized mirror; do not improvise a public proxy/cache.

Use one exact-match nginx location; preserve/repeat inherited security headers when location-level `add_header` changes inheritance. Require exact binary content type, disposition, `try_files ... =404`, no autoindex, existing dotfile/backup denies, and no wildcard or source-path exposure.

Before publication, deterministic parent gates must prove source/candidate ZIP integrity, exact size and hashes, byte identity, permission/credit scope, exact location configuration, rollback path, and that no live mutation occurred. After separately authorized publication, an independent read-only vantage must verify TLS hostname/certificate, final HTTPS URL, status, exact `Content-Length`, content type, full-body digest, `Accept-Ranges`, bounded `206`/`Content-Range`, security headers, and containment for root, neighboring, unknown, dotfile, and backup paths. A reload or `200` alone is not acceptance evidence.

### Minecraft configuration and retirement

Identify the exact server, panel/server ID if applicable, Minecraft/loader version, properties path, backup, player impact, maintenance window, and restart authority before editing. Preserve unrelated settings and use the exact direct URL and ZIP SHA-1. Prefer `require-resource-pack=false` for an untested initial compatibility pass; test clean-client accept, decline/cancel, successful application, and visible assets. Enable `require-resource-pack=true` only after that path passes and enforcement is separately authorized. A vague “local test server” description is not enough to select a config path or restart target.

Do not retire the mirror merely because a future official mod/JAR exists. Pin its version/source/hash, independently prove it supplies the same visual assets, test a clean client with the pack disabled and no cached pack state, then obtain removal authority. After removal, read back that the server no longer requests the ZIP and the URL no longer serves it or falls through to a listing. Retain the source archive, hashes, backups, and acceptance/effect evidence.
