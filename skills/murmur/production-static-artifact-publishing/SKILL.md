---
name: production-static-artifact-publishing
description: Publish static websites, architecture, orchestration, and operator-facing artifacts to production safely with rollback, explicit webserver allowlists, security containment, live HTTP checks, and rendered visual verification.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/production-static-artifact-publishing sha256:c7587cd0f5f18e8b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Production Static Artifact Publishing

Use this skill when a user asks to draw, publish, refresh, or update a static architecture/control-plane/operator artifact on a live public or owner-restricted web surface. This includes standalone HTML/SVG diagrams, Markdown doctrine pages, static reports, and linked artifact bundles.

**Risk law:** a static document is still a production external effect. Treat publication as R4. Candidate creation, acceptance, and publication are separate transactions. A worker or verifier never self-authorizes the publish.

## Operating contract

For Discord/community-share reports, prefer a clean Markdown or self-contained HTML document with normal headings, tables, and bullets. Do not use paragraph-wide `>` blockquote formatting; it is difficult to read in Discord and was explicitly rejected by the owner. If a report is addressed to an external maintainer, separate verified evidence, hypotheses, runtime limitations, and collaboration requests. Identify Oro as “Vonix’s main agent and developer” only when requested.

- Inspect the current live URL, server configuration, document root, current artifact, headers, and rollback path before editing.
- Preserve unrelated files and existing user/sibling work. Scope the change to the requested artifact, exact allowlist entry, and necessary navigation/backlink.
- Never print, copy, or embed credential values, private session contents, protected production data, or raw secret-bearing configuration.
- Keep public operator surfaces noindex/noarchive where appropriate, deny directory listing, deny dotfiles/backups, and preserve existing security headers.
- Do not turn an advisory model/profile recommendation into active provider or profile configuration without a separate owner decision.

## Canonical source gate

For Vonix static artifacts, resolve the named project’s one canonical source folder and GitHub rollback lineage before inspecting or publishing. Home, Venary, and Social remain separate; never publish from a sibling, historical template, generated release, or runtime tree.

## Canonical workflow

1. **Preflight and pin** — record the requested URL/path, source artifact, exact allowed files, effect authority, rollback path, verifier, and stop conditions. Unknown production or data risk remains R4. If the owner narrows or corrects content scope after a candidate was built or reviewed, supersede that candidate immediately, issue a successor pin, and refuse to publish the broader predecessor; build/review success never overrides the latest owner scope.
2. **Inspect live state** — fetch the current public page, inspect the relevant vhost and root, identify the explicit path allowlist, and check current artifact modes/ownership. For content sites, run the same machine-readable curation audit against the authoring and deployed roots (file count, published count, draft/review count, and substance-floor violations) and report the roots separately; source counts are not live evidence, and live counts do not prove source reconciliation.
3. **Back up** — make timestamped, mode-preserving copies of every existing artifact and system webserver config that will be touched. Keep backup paths in the report.
4. **Build a candidate** — prefer a self-contained page with inline CSS/SVG and no external dependencies or network fonts/images unless explicitly required. Keep diagrams semantically labeled and readable at target viewports. Preserve the original interactive web-app design unless a redesign is explicitly requested: tabs, clickable/expandable nodes, filters, animated connector bus, HUD styling, and viewport containment are acceptance requirements, not optional decoration.
   - **Canonical-flow layout rule:** do not duplicate the full Canonical flow as a second competing card/grid flow beside the interactive topology. Keep the canonical sequence as a compact index/legend or a separate navigable channel, while the interactive topology remains the single spatial flow.
   - **Connector legibility rule:** add deliberate vertical separation between tier headers, node rows, and inter-tier link labels before judging the SVG bus. Validate that expanded nodes and animated connectors do not overlap; do not solve crowding by removing the interactive flow.
5. **Validate candidate locally** — assert required headings, links, SVG presence, no credential-like values, and expected security-sensitive content exclusions. Run HTML/source checks available in the repository; do not confuse source checks with rendered acceptance. For layout corrections, assert the canonical duplicate is not competing with the topology, node/filter/tab interactivity remains wired, and spacing changes are present in the candidate source.
6. **Publish narrowly** — add only the exact new path to the webserver allowlist. Preserve `autoindex off`, dotfile/backup denial, noindex behavior, CSP, frame protection, and content-type rules. Do not broaden a wildcard location.
7. **Fix static permissions** — new generic file writes may create `0600` files. Public static artifacts normally require `0644` and a traversable parent directory. Verify with `stat -c '%a %U:%G %n'` before testing.
8. **Webserver gate** — run syntax validation (`nginx -t` or the equivalent) before reload. Reload only after syntax passes and only within the owner-authorized publication scope.

   **A reload returns before the worker has picked up the new config.** Verifying
   the instant the reload command exits can show every path — including
   `robots.txt` — returning `404` from a vhost that was configured correctly, which
   reads exactly like a broken document root or a mistyped `server_name`. That is a
   race, not a defect: re-run the same URLs after a short pause and confirm the
   worker is `active` before diagnosing anything. Only if the second pass still
   404s is the vhost wrong.

   When a new hostname is being added, also confirm the certificate actually covers
   it (`openssl x509 ... -ext subjectAltName`) rather than assuming a wildcard — a
   name outside the SAN list fails at TLS, before any location rule is reached.
9. **Live HTTP gate** — GET every changed URL and the root/navigation URL. Check status, expected title/content, content type, noindex/security headers, and that non-allowlisted paths remain denied. A `403` for backup-like files is usually intentional containment evidence. For a corrected catalog/wiki, assert the exact narrowed scope and top-of-page credits/markers in the public body; a successful `200` with stale broader content is a publication failure, not a partial pass.

   Test the **origin** (`curl --resolve <host>:443:127.0.0.1 -k`) and the **public
   edge** separately. Origin proves the vhost and root; the edge proves DNS,
   Cloudflare, and TLS. Between the two, sweep the full route list rather than the
   landing page, plus one containment probe each for dotfiles, archives, unknown
   paths, and a directory without a trailing slash.

   Cloudflare rewrites HTML at the edge, so public byte counts legitimately differ
   from origin — compare status, title, and a content marker instead of exact
   length. Doing so avoids inventing an integrity problem out of an edge transform.
10. **Rendered visual gate** — open the live URL in a browser at desktop and, where relevant, mobile widths. Inspect SVG readability, clipping, overlap, table overflow, navigation, hierarchy, contrast, and responsive containment. For interactive flow charts, explicitly inspect both the compact Canonical index and the topology as separate layout elements, verify the original controls still work, and check connector spacing across every tier. DOM/source assertions do not replace visual acceptance. If the first browser navigation appears blank while an independent HTTP GET returns 200, perform a fresh navigation with a harmless query string and verify the live DOM title, body text, headings, and table count before judging the page.
11. **Maintainer-submission content gate** — when publishing an external bug report, structure it as a submission: player-visible symptom, affected versions, verified static evidence, explicitly labeled hypothesis, recommended reproduction/check matrix, narrow review points, cautious fix direction, collaboration request, and evidence boundary. Never present source/bytecode inspection as runtime reproduction or name an upstream cause without a reproduced path.
12. **Consistency gate** — search linked/current public doctrine for stale model IDs, prices, dates, or topology claims. If live facts were confirmed during the same task, update stale claims or label them historical. Never silently publish contradictory doctrine.
13. **Report** — lead with `PASS` or `BLOCKED`; list public URLs, changed files, rollback backups, syntax/reload result, HTTP/content/header evidence, rendered visual result, intentional warnings, and remaining owner decisions.

## Owner-waived verifier publication

If the owner explicitly waives the named independent verifier for one deployment, record the waiver as `VERIFIER_WAIVED_BY_OWNER` and keep Hermes acceptance `UNACCEPTED`; the waiver authorizes only the named bounded effect and never converts missing verification into acceptance. Bind the waiver to the exact candidate pin, target, changed paths, rollback, and residuals, and do not reuse it for another candidate or effect.

Before publishing under a waiver, still require a fresh candidate pin, deterministic source/build/security gates, current-live reconciliation, a verified backup, atomic activation, and post-effect public read-back. Report the missing verifier and unavailable browser/rendered checks prominently. If any post-effect check fails, stop and reconcile the actual active root, retained rollback, candidate marker/content, and public routes before retrying or rolling back; a wrapper failure can occur after the effect succeeded, and rollback is a separate effect.

## Direct-root Astro static-site release

For an accepted Astro/Vite static candidate served directly from a fixed nginx `dist/` root, use the dedicated procedure in `references/astro-static-root-release.md`. The critical rule is to reconcile the accepted candidate against the **current live source** and apply only the pinned changed paths; never replace a dirty/non-Git live tree with the candidate wholesale. Preserve unrelated live source, generated/agent artifacts, and newer sibling changes.

The release gate is conjunctive: compare the relevant live/candidate scope, stage the current live tree plus the accepted paths, build the staged tree, retain an exact `dist` rollback, and verify the public route/header/browser matrix after an atomic same-filesystem `dist` exchange. A successful local build or a public `200` alone is not publication proof. If the vhost is unchanged, a static-root exchange normally needs no nginx reload; still run `nginx -t`, verify the worker is active, and prove the public user path.

**Service-worker cache closure is part of the release, not an optional browser note.** Before pinning a structural HTML change, inspect `public/sw.js` and the generated `dist/sw.js`. If the site registers a service worker and the candidate changes hero copy, page structure, routes, or above-the-fold CTAs, include a version bump in `SW_VERSION` in the same candidate and rebuild it into `dist/sw.js`; otherwise a returning browser can keep serving old HTML even when origin HTML is new and Cloudflare reports `DYNAMIC`. A public `200`, fresh `curl`, or fresh-context screenshot does not close this gate. The candidate must preserve bypass rules, serve a marker different from the exact immediately preceding live worker marker, and pass a fresh browser upgrade probe that sees the worker `activated`/controlling the page and removes the prior runtime/static cache namespace. Seed the exact current-live runtime/static cache names in the probe; testing only a much older historical marker or a clean browser is insufficient. After navigation and worker activation, allow the page to perform its first cache writes, reload once, then assert the new runtime/static namespaces on the post-reload cache list; asserting immediately after `ready` can race the worker’s fetch handlers and produce a false failure. Use `references/astro-service-worker-cache-closure.md` for the deterministic probe and race-free old-cache seed.

For lazy images, treat a screenshot that appears blank as a hypothesis: verify the actual image element after load/scroll (`complete`, non-zero `naturalWidth`, visible rectangle), then verify the public asset GET. For Cloudflare-fronted HTML, edge body hashes may differ from local origin hashes; use exact local artifact hashes plus public markers, headers, route status, and containment checks.

**Post-cutover visual failure rule:** if the public rendered gate finds a suspected visual defect, verify it independently with the live DOM, intrinsic image dimensions, computed CSS (`object-fit`, `object-position`, aspect ratio), and the source asset before classifying it. When those checks prove a real defect, do not leave the release live while repairing forward: atomically roll back to the retained prior release, restore the exact changed source paths from the deployment backup, verify public V10D/previous-release identity, and create a successor candidate. The successor gets a new pin and fresh source/build/route/browser/cache gates; never mutate the failed pinned candidate in place or reuse its acceptance record.

**Build reproducibility exception:** a fresh staged build must be compared to the frozen dist. If the only difference is an explicitly isolated build-time field such as a generation timestamp, parse and normalize only that field and prove the semantic payload is identical; do not normalize arbitrary files, hashes, or content. Publish the already-frozen dist, record the bounded exception, and treat any additional difference as a hard block. See `references/astro-release-failure-recovery.md` for the recovery and normalization pattern.

## Large binary/download share gate

For an owner-authorized multi-GB archive or other binary download, use the same publication separation as document shares but verify the object as a download rather than a rendered page:

1. Stage the exact candidate under a hidden `.part`, independently hash/test it, set `0644`, and verify the nginx worker can read it.
2. Add one exact-match `location = /filename`; never expose a wildcard or enable autoindex. A location-level `add_header` replaces inherited server-level headers in nginx, so repeat HSTS, frame, nosniff, referrer, robots, CSP, and download-disposition headers in the new location as required.
3. Back up the vhost, run `nginx -t`, reload only with the explicit publication authority, and test both the origin (`curl --resolve ... 127.0.0.1`) and the actual public edge URL. Origin `200` is not public reachability.
4. Require exact edge `Content-Length`, correct `Content-Type`/`Content-Disposition`, `Accept-Ranges`, a bounded `206` byte-range probe, security headers, and containment checks for backup/dotfile paths (`403`) and unknown paths (`404`). A full multi-GB edge download is not required when candidate hashes, origin integrity, edge length, and bounded range evidence agree.
5. If an edge cache retains an earlier `404`, use only an explicit cache-busting query for verification and record it; do not broaden the location or weaken containment.
6. Run the edge verifier as a separate read-only step after the effect command completes; do not let the publication command's exit status stand in for public read-back. For TLS, require hostname/certificate verification plus a concrete negotiated protocol and `Verify return code: 0 (ok)` (or equivalent), not a version-specific OpenSSL output marker.

Keep a separate atomic verification report with path, bytes, hash, origin/edge gate results, backups, and effect scope. Never put binary contents or secrets in reports.

## Temporary third-party binary and Minecraft resource-pack shares

Full procedure: the `Temporary third-party binary/resource-pack mirror` branch in
`references/static-share-architecture-publishing.md` — permission scope, byte
identity, direct-download gates, server configuration, and retirement.

For a **multi-page documentation site** (a catalogue plus per-product docs trees),
use `references/documentation-site-truth-gates.md`. It covers the four gates that
each catch a class the others cannot — source-fact extraction, rendered layout,
theme contrast, and build reproducibility — plus the extraction bugs that silently
produce a wrong fact file and let invented commands, config keys, or versions
through a passing build.

The always-on rules that apply to every instance:

- An owner-reported "the author said it's fine" is planning evidence, not durable
  permission. Pin the artifact, URL/path, credit text, removal condition, and
  rights-holder authorization before publication.
- Never infer a direct-download URL from a project page, filename, or prior mirror.
  A client fetching a resource pack needs a public direct HTTPS object; a project
  page or a URL requiring a key/header is not one.
- Never repackage, edit, or inject metadata into an author-owned binary, and never
  claim the direct endpoint itself displays credit.
- Hosting the artifact and configuring a server to use it are **separate effects**.
  A public URL is not proof any server requests it, and never authorizes editing
  `server.properties` or restarting a server.
- For resource packs the protocol digest is the ZIP's SHA-1
  (`resource-pack-sha1`), not the mod JAR's SHA-256. Getting this wrong fails
  silently on the client.
- Do not retire a mirror merely because a future official artifact exists. Prove it
  supplies the same assets on a clean client, then obtain removal authority.

## Candidate-worker completion boundary

When a user selects a specific worker/model lane for a multi-artifact public update, candidate completion is conjunctive: every named artifact, including the visual HTML/SVG flow chart and its Markdown/source companion, must be changed and pass its own gate. A partial text update with an unchanged visual artifact is blocked, not complete. Preserve the partial candidate and worker logs.

If the selected worker stops at a subscription quota, authentication, or provider boundary after a partial candidate, report the exact blocker and remaining artifact. Do not silently substitute another model, transport, or hand-written patch without a new owner decision. Publication remains separately owner-authorized; never write the partial candidate into the live document root.

## Markdown share pages (.md)

Publish owner-facing MD guides with an exact-match location that serves `text/plain` so browsers render the file instead of downloading it:

```text
location = /guide-name.md {
    default_type "text/plain; charset=utf-8";
    charset utf-8;
    try_files $uri =404;
}
```

Match this to the vhost's existing `.md`-page pattern. For several new pages in one wave, generate all the location blocks with one scripted insertion anchored before an existing location block, after backing the vhost up to `/var/backups/<site>/` with a dated name. Then run `nginx -t` once and reload once; deprecation warnings on unrelated vhosts are expected noise, not failures. After reload, curl every new URL asserting status 200, `content_type text/plain; charset=utf-8`, and a non-trivial byte count, plus one unknown path still returning 404 and one pre-existing page still returning 200 — that is the containment and no-collateral evidence. Recipients get the raw URL; no HTML wrapper is needed unless styling is requested.

- New URL returns `403` while an old artifact returns `200`: inspect mode/ownership first; correct the new static file to `0644`, then retry. Do not weaken the webserver security policy.
- New URL returns `404`: confirm the file exists and add only its exact location to the explicit allowlist; do not enable autoindex or a broad wildcard.
- Backup-like URL returns `403`: treat as a passing denial check when the vhost intentionally blocks `.bak`, `.old`, `.orig`, `.swp`, `.tmp`, or dotfiles. Verify the policy-specific expected set (`403` and/or `404`) for each path; do not turn a safe deny-status difference into a false publication failure.
- Source looks correct but the rendered page is clipped or unreadable: reject the candidate, repair layout/typography/SVG sizing, and rerun the visual gate.
- A Canonical flow is rendered as a second full card/grid sequence beside an interactive topology: treat it as a usability defect. Collapse it to a compact index/legend or move it into a separate channel; preserve the topology as the single spatial flow.
- Connector lines cross or visually merge between rows: increase tier bottom padding, tier-header separation, and inter-tier link spacing; then rerender with nodes both collapsed and expanded. Do not remove the bus or reduce interactivity to hide the defect.
- Live doctrine contradicts freshly confirmed provider data: update the public artifact in the same wave or stop with `E-EVIDENCE`; do not leave a stale economic claim presented as current.
- For same-filesystem directory swaps, use GNU `mv -T --exchange --no-copy OLD NEW`; without `-T`, `mv` may interpret the destination as a containing directory instead of exchanging the two roots. Read back both roots immediately after the exchange.
- Cloudflare may rewrite HTML at the edge (for example, email-protection links and `__CF$cv$params`), so raw public HTML hashes can vary even when the candidate is served. Compare the exact origin hash and use a narrowly documented normalization of only known edge-injected tokens for repeated edge stability; still require status, title/marker, headers, and representative routes.
- Syntax validation fails: do not reload. Preserve the candidate and issue a successor repair attempt.
- A post-effect wrapper reports failure: do not infer that publication failed or blindly replay the exchange; independently read back the active root, retained rollback, candidate-specific content, public routes, and security headers before taking another effect.
- Public documentation may contain sanitized examples such as `[REDACTED]`, reserved example domains, or illustrative connection strings; classify them by exact placeholder/example context, while still rejecting real-looking secrets and unsanitized private values.

## Verification checklist

- [ ] R4 publication scope and effect authority are pinned
- [ ] Current page, vhost, root, allowlist, and permissions were inspected
- [ ] Rollback backups exist and paths are recorded
- [ ] Candidate contains no secret values or protected payload
- [ ] Candidate source checks pass
- [ ] Exact allowlist entry added; no wildcard exposure
- [ ] Static permissions are readable by the webserver
- [ ] Webserver syntax check passes before reload
- [ ] Public GET/status/content/header checks pass
- [ ] Independent post-effect edge read-back is complete, including full-body identity, bounded range, TLS verification, and containment
- [ ] Backup/dotfile denial remains intact; accept the policy's intentional deny set (`403` or `404`) rather than hardcoding one status
- [ ] If the artifact is a Minecraft pack, server configuration and player-path testing are either separately complete or explicitly recorded as not performed
- [ ] Browser visual verification passes at target viewport(s)
- [ ] Current linked doctrine is consistent with confirmed facts
- [ ] Publication is reported separately from acceptance and effect authority

See `references/static-share-architecture-publishing.md` for a concise production-share recipe and the permission/allowlist failure patterns.
