# Direct-root Astro static-site release

Use this reference when an accepted Astro/Vite static candidate is served from a fixed nginx document root such as `.../dist/`, especially when the live source tree is dirty, non-Git, or contains unrelated generated/operator artifacts.

## 1. Reconcile candidate with current live source

Acceptance belongs to an exact candidate; publication must also preserve current live work.

1. Pin the candidate ID, packet/pin hashes, target URL, source root, nginx root, allowed changed paths, owner effect authority, rollback path, and stop conditions.
2. Inspect the live vhost/root, current public page and headers, source ownership/modes, current `dist`, nginx syntax/active state, and repo status. A non-Git result is evidence that normal merge/status assumptions do not apply.
3. Compare the candidate against the current live tree only in relevant source/public/config scope. Exclude generated `dist`, dependency trees, caches, preview artifacts, agent/plugin directories, and other explicitly non-source material from the scope comparison.
4. If current live has unrelated newer files or sibling changes, preserve them. Apply only the pinned candidate paths. Never copy the entire candidate tree over a dirty live tree.

For a homepage patch, the relevant comparison normally includes `src/`, `public/`, package/build manifests, and the exact accepted paths. Do not mistake navigation text, an old route, or an untracked rollback directory for homepage composition.

## 2. Stage the composed release

Build a staging tree from the current live source, then overlay only the accepted paths.

```bash
rsync -a \
  --exclude='node_modules' --exclude='dist' --exclude='.astro' --exclude='.cache' \
  --exclude='.git' --exclude='.codex' --exclude='.claude' --exclude='.preview-*' \
  --exclude='.env' --exclude='.env.*' --exclude='*.pem' --exclude='*.key' \
  "$LIVE/" "$STAGE/"
ln -s "$LIVE/node_modules" "$STAGE/node_modules"
# copy only the pinned accepted files into $STAGE
(cd "$STAGE" && npm run build > "$BUILD_LOG" 2>&1)
```

Use a clean unique stage directory. Do not let the stage accidentally include secret-bearing environment files or generated agent inventories. The symlinked dependency tree is for read-only build inputs; do not mutate it.

Require:

- build exit `0` and expected page count;
- all generated files readable by the web worker (`0644` files, traversable directories, commonly `0755`);
- expected homepage markers and destination links in generated HTML;
- no prohibited invented data, fake feed, or example domains;
- warning review. Record baseline/content warnings, chunk-size warnings, and unrelated upstream enrichment failures rather than silently ignoring them;
- staged browser checks at desktop/tablet/mobile sizes before the live effect.

## 3. Backup before the effect

Back up the exact live source targets and the complete current deployed `dist`. Preserve modes and ownership where practical. If nginx configuration will be touched, back up the actual file rather than only a `sites-enabled` symlink; if it is not touched, record its hash and leave it unchanged.

Keep both:

- a durable archive, for example `publish-backup-<UTC>/dist.tar`, with a read-back hash;
- a same-filesystem retained old `dist` directory so an atomic swap can be reversed immediately.

Do not remove the old release after a successful publish. Do not use `rm -rf dist` as the deployment primitive.

## 4. Apply source narrowly and exchange `dist` atomically

Before writing, recheck the live precondition: expected current hashes still match, new paths are still absent/present as pinned, the vhost hash is unchanged, and the staging artifact exists.

Apply only the accepted source paths with correct service ownership/mode, then read back every changed-path hash. Copy the staged `dist` into a hidden sibling under the live root, verify readability, and exchange it with the current root only when both directories are on the same filesystem:

```bash
cp -a "$STAGE/dist" "$LIVE/.dist-publish-<candidate>"
find "$LIVE/.dist-publish-<candidate>" -type f ! -perm -a+r -print -quit
mv -T --exchange --no-copy \
  "$LIVE/dist" "$LIVE/.dist-publish-<candidate>"
```

After the exchange, `dist` is the new release and `.dist-publish-<candidate>` is the old release. Read back both index hashes immediately. This avoids a request-visible empty-root gap and gives a direct reverse exchange for rollback. If the vhost is unchanged and the site is purely static, do not restart or reload nginx merely to pick up the new directory; still run `nginx -t` and verify the worker is active.

## 5. Public verification matrix

Run all of these against the actual HTTPS edge, not only localhost:

- `/` and representative sibling routes (`/minecraft/`, `/social/`, `/about/`);
- every new/changed asset used above the fold and below the fold;
- hidden rollback/backup-like path must remain denied (`403` where intentional);
- unknown path must remain `404`;
- expected content type, `Cache-Control`, HSTS, frame, nosniff, and referrer headers;
- candidate-specific title/headings/links and a scoped check that removed homepage content is absent from `<main>` rather than merely absent from the entire document (navigation may legitimately retain the route label);
- no accidental secret-like values or protected payloads.

Cloudflare may transform edge HTML or inject markup, so an edge body hash need not equal the local `dist/index.html` hash. Keep both hashes, and use content markers, headers, route statuses, and local artifact read-back for the identity proof.

## 6. Browser and image verification

Run a fresh browser matrix against the public URL at the target desktop and mobile viewports. Require one meaningful H1, visible primary CTAs, no page exceptions, no document/body horizontal overflow, and no critical overlay obstruction.

Treat screenshots as observations, not decisive image-load proof. A lazy image can look blank in a full-page screenshot captured before its intersection observer fires, or a dark image can be visually low-contrast while fully loaded. Confirm the actual element after load and scroll:

```js
[...document.querySelectorAll('.home-media img')].map((img) => ({
  src: img.currentSrc || img.src,
  complete: img.complete,
  naturalWidth: img.naturalWidth,
  rect: img.getBoundingClientRect().toJSON(),
  display: getComputedStyle(img).display,
  opacity: getComputedStyle(img).opacity,
}))
```

Then GET each public asset and verify `200`, expected content type, and non-zero bytes. If the DOM says loaded and the asset GET passes but the visual is low contrast, record it as a design residual rather than a broken-asset failure; do not roll back solely from an unconfirmed screenshot interpretation.

An expected unauthenticated `401` from a shared auth/session probe is not a page exception. Record it separately from JavaScript exceptions and failed homepage assets.

## 7. Rollback

If the public gate fails, reverse the directory exchange while retaining evidence:

```bash
mv -T --exchange --no-copy \
  "$LIVE/dist" "$LIVE/.dist-publish-<candidate>"
```

Restore the backed-up source target files only if the source state itself must be reverted, then rehash the active root and re-run nginx syntax, public status/header, route, and browser checks. Preserve both the failed release and backup until the owner requests cleanup.

## 4a. Worktree stale-route leak (removed pages reappearing in the build)

When the live tree is a git repo and you build the release from a **fresh `git worktree add <base>`** (to keep the dirty live tree untouched), an **uncommitted file deletion in the live working tree is NOT carried** by the worktree: `git worktree add <base>` checks out the committed tree, which still contains files you deleted from the working tree but never committed. The `rsync -a --delete "$LIVE/" "$WT/"` sync does not reliably remove those tracked deletions, so a removed route page (for example `network.astro`) comes back into the worktree's `src/` and ships a page you thought was gone.

- After `rsync`-syncing live→worktree, run `git -C "$WT" status --short -- <dir>` and diff the worktree's page/source dirs against live; confirm every live file-deletion is reflected (`D`, not `??`/restored).
- After the build, **verify the built `dist` itself** for the removed routes (e.g. `[ -d dist/network ]` → bad; check the exact index/sitemap) — not only the source. A source grep that finds no link is not proof the route is absent from the export.
- Verify the live public route after deploy (`/removed-route` must return `404`, not `200`); a trailing-slash `301 → 200` on a route you deleted is the leak signal.
- The durable fix is to commit the deletion in the canonical tree so every future worktree stops resurrecting it. Do not rely on repeatedly deleting it by hand.

This applies to any static-site build produced from a git worktree where the live tree has uncommitted deletions.

## Evidence to report

Report `PASS` or `BLOCKED` first, then:

- candidate/pin/packet and verifier hashes;
- exact changed source paths and read-back hashes;
- stage build log, page count, warnings, and generated artifact hash;
- backup/archive paths and hashes;
- old and new `dist` hashes plus retained rollback path;
- nginx config hash, syntax result, active state, and whether reload/restart occurred;
- public route/status/header/containment evidence;
- browser viewport results and any expected auth/CORS residual;
- preserved unrelated live changes and any visual residuals.

Never report “published” from a local build, a worker success message, a source copy, or one public `200` alone.
