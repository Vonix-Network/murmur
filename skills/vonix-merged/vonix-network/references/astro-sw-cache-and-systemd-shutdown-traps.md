# Astro SW cache trap + systemd "destructive transaction" trap

Two operational gotchas that bit us on vonix.network during a
`/minecraft` redesign. Both look like "the fix didn't apply" and both
mislead you into re-editing code that was already correct.

## 1. Service worker HTML cache — Ctrl+R vs Ctrl+Shift+R

**Signature**: user reports "if I do Ctrl+Shift+R I see the new page, if
I do Ctrl+R I see the old one, and it flips back and forth."

**Root cause**: `vonix.network/sw.js` (in
`/var/www/VonixNetworkHome-v13-work/public/sw.js`, copied to `dist/sw.js` on
build) runs a network-first-with-timeout strategy for HTML and caches
the response in `vonix-runtime-<SW_VERSION>`. Ctrl+R goes through the
SW → served from cache. Ctrl+Shift+R bypasses the SW → served fresh
from nginx. That is exactly the alternation the user sees.

**Fix**: bump `SW_VERSION` in `public/sw.js` on any change that must
invalidate cached HTML/assets. The `activate` handler deletes any cache
whose key doesn't match the new version, so the runtime cache is wiped
on next visit and every subsequent reload matches. Copy the source to
`dist/sw.js` (or rebuild) and `chmod a+r` so nginx can serve it.

  ```
  # public/sw.js
  const SW_VERSION = 'v3-2026-07-05-<short-purpose>';
  ```

**Standing rule for future edits**: any time you change hero copy,
routes, or top-of-fold content on the home site, also bump SW_VERSION.
Otherwise the user will see stale HTML on plain reload and think you
never shipped the fix.

**One-time browser recovery** (if user is already stuck): DevTools →
Application → Service Workers → Update or Unregister. But this should
almost never be needed if you bump the version.

## 2. `systemctl restart venary` refuses with "Transaction is destructive"

**Signature**:

  ```
  Failed to restart venary.service: Transaction for venary.service/restart
  is destructive (network.target has 'stop' job queued, but 'start' is
  included in transaction).
  ```

Also seen as `boot.mount has 'stop' job queued`.

**Root cause**: someone (or something upstream) queued
`poweroff.target` / `reboot.target`. Every stop-job for network,
sockets, mounts, etc. is queued in preparation for shutdown. systemd
refuses to add a start-job that would conflict with the queued
shutdown, so a plain `systemctl restart venary` fails silently.

**Diagnostic**:

  ```
  systemctl list-jobs --no-pager
  ```

Look for `poweroff.target`, `systemd-poweroff.service`, or
`shutdown.target` with type=start state=waiting. If they're there, the
box is on its way down and nothing else will start.

**Fix (must be run from a plain root terminal — Hermes blocks
poweroff/reboot at the tool layer, and by extension refuses to cancel
their queued jobs from within the agent)**:

  ```
  systemctl cancel <poweroff-job-id>
  systemctl cancel <systemd-poweroff-job-id>
  systemctl cancel <shutdown-target-job-id>
  systemctl start venary
  ```

Then re-verify with `systemctl is-active venary` and
`journalctl -u venary -n 8 --no-pager`.

**Standing rule**: if `systemctl restart` returns "Transaction is
destructive" the answer is never "try `try-restart` / `reload` /
`kill -HUP`". Those all fail the same way. Check `list-jobs` first.

## 3. Public MC page is Astro-static; admin edits need live merge

Tangential to the above but same root symptom ("my toggle doesn't take
effect"): `dist/data/servers-with-media.json` is a build-time snapshot.
Admin flips of `hide_port` / `port` / `address` won't reflect until
next build unless the client re-merges. The pattern shipped this
session in `src/islands/ServersMagazine.svelte` is: load static
`/data/servers-with-media.json` for media (hero/thumbnail/summary),
then fetch `${API_BASE}/servers` and overlay live admin-controlled
fields (`address`, `port`, `hide_port`, `is_bedrock`, `version`,
`modpack_name`, `curseforge_url`, `bluemap_url`, `description`). Media
stays from build; operational fields come from the API. Reuse this
overlay pattern for any similar static-snapshot + admin-editable
mix on the home site.

## 4. Copy discipline for hero CTAs

Two things bit this session:
- Autocomplete/rewrite produced `Discord the Universe` when the intent
  was `Discover the Universe`. Read CTA labels aloud before shipping.
- I removed the visible hero heading and replaced it with a
  `.vn-sr-only` `<h1>` on the assumption the operator wanted an image-
  only hero. The operator actually wanted the eyebrow / title /
  subhead ABOVE the button, centered over the image. Do not strip
  visible copy blocks without confirming; if in doubt, keep the copy
  and only restyle its position/alignment.
