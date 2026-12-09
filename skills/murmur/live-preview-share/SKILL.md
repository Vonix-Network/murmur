---
name: live-preview-share
description: Expose a local dev/preview server so the owner can watch frontend work live (refresh-to-see-progress). Covers the working method (open the firewall port + public IP) and the two classic failures (cloudflared localhost 404/530, pkill self-match).
license: MIT
author: Hermes Agent
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/live-preview-share sha256:cc7a7cbecd95004f; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Live Preview Share — let the owner watch progress

When the owner asks to see a preview, classify the exact candidate, network scope, and authorized effect first. A request for a Cloudflare demo is a public-internet effect, not authority to substitute a LAN link, enable a quick tunnel, change DNS, or publish an unfinished product. Verify the specific Cloudflare account/tunnel/hostname route, the exact frozen static candidate and rollback/expiry before exposure; if no approved route and exact target can be proven, give the owner a candidate screenshot while reporting the link as blocked. Prefer a dedicated, allowlisted static server bound to the named LAN interface for a LAN request. Do not open a public firewall port, alter a proxy, or expose a repository root unless that specific broader effect is separately authorized.

## Artifact identity gate — before any public preview

A preview link is an external effect. Confirm the **exact artifact identity** before opening a port:

1. For a continuation, recover the requested deliverable from the active thread/session context; never substitute a nearby dashboard, prototype, or prior candidate based on a similar topic.
2. Inspect the candidate’s path, document title, visible heading, and primary interaction locally.
3. When any ambiguity remains, state the artifact path and purpose back to the owner. Preview authority is scoped to that named artifact and does not carry to another local page.
4. If an incorrect preview is exposed, immediately stop its process and remove its firewall rule before locating the correct candidate.

For interactive HTML documentation, verify every selectable node has a matching inspector-data entry and that a selected node visibly changes the persistent inspector before offering the public URL.

## Ship the preview before the status prose

When the deliverable is something the owner can *look at* — a site, a UI, a
console, a rendered document — the preview link and the screenshots ARE the
report. Serve the candidate and send images as soon as it is coherent, ahead of
any account of gates and hashes. Do not wait to be asked: an owner who has to say
"at least want a preview" has spent several messages reading status about a thing
they cannot see.

### Owner visual handoff packet

For a candidate the owner explicitly wants to inspect before acceptance:

1. Keep an existing baseline preview address unchanged while it is being compared; use a candidate-specific host/port or name both routes explicitly.
2. Verify the advertised public URL, not only a local process. Fetch a candidate-only marker or header, the title, one listing route, one detail route, every required asset, and a deliberate negative route where the product has forbidden paths.
3. Capture screenshots from the advertised URL at a consistent desktop viewport — at minimum home, listing, and detail — and attach them in the same message as the link. A screenshot is portable evidence when the owner is on another device.
4. State the effect boundary beside the link: `preview-only`, `production untouched`, and `acceptance/deployment not performed`. A 200 response or screenshot must never imply release authority.
5. If the external route cannot be proven, send the screenshots as the fallback and label the link blocked; never invent or silently substitute a nearby preview.

- **Never repoint a preview the owner is still comparing against.** Bring the
  candidate up on a fresh port and leave their current URL exactly as it was, so the
  earlier artifact stays available as the reference they compare against. Name
  both ports and say which is which; do not silently swap what a saved link serves.
- **But once the candidate supersedes the old artifact, the owner's URL must
  carry it.** Those two rules do not conflict: keep the old one addressable while
  it is still the baseline, and when the owner says the new work is the thing they
  want, move the URL they actually use. Leaving a stale page on the bookmarked port
  produces "the preview on :PORT is not updated" — they are looking at the wrong
  build and cannot tell a newer one exists elsewhere. When sending a preview link,
  state the port, the title the page serves, and that the port is serving it now.
- **A long-running preview can diverge from the work silently.** A directory-backed
  static server serves current files, while a frozen or in-memory server continues to
  serve its pinned snapshot until deliberately replaced. Resolve the listener and
  compare the bytes returned at the advertised URL with the intended candidate before
  calling a preview current; issue a new snapshot and obtain the required effect
  authority before changing a frozen preview.
- **Serve the candidate before the first visual-correction round, not after.** Fixture screenshots the agent captured itself are not what the owner sees; their browser still shows whatever build is live, so every correction looks like "nothing changed". Name which URL carries the candidate and which is the old baseline, and say plainly whether the preview has a backend.
- **Static-only preview recipe.** Stage only the exact candidate files and dependencies in an isolated directory; bind an owned server to the explicitly authorized LAN address and port, not the repository root. When the HTML lives under `/site/`, redirect `/` to `/site/` instead of serving the nested document at `/`: relative CSS, JavaScript and manifest URLs otherwise resolve against the wrong base. Expose only the named static files, reject backend and unlisted paths, and send `Cache-Control: no-store`. Start with `terminal(background=true)`, then verify the root redirect, each required asset's HTTP response and hash, and actual browser rendering at the advertised URL. If a backend is needed, treat the proxy and its data exposure as a separate effect requiring its own authority.
- **Refresh-to-see-progress preview (owner asks for a live preview that updates as you build).** Serve a directory-backed *working copy* of the candidate (not a frozen snapshot) so each edit shows on the next refresh. Resolve the named interface address from `ip -4 -o addr show` (the owner may name only its last octet), bind that address only on a high port, send `no-store`/`noindex`, reject non-GET methods and directory listings, and start it with `terminal(background=true)`. Stop an earlier loopback server by explicit PID, not a pattern. After the first post-launch edit, fetch the advertised URL and grep for the new string to prove the served bytes changed; report that other-device reachability is untested if only the host was probed. Keep the working copy outside the baseline tree so the original stays the comparison reference.
- **A dev proxy pointed at the wrong upstream serves a different server's data behind a 200.** When the preview is a proxy to a live backend, a 200 proves the proxy is up, not that it reaches the intended backend. Fetch a value that is *distinct between hosts* and assert it: the served workspace/graph root path, a record count, or an uptime. A stale upstream looks completely healthy — right HTML, right assets, plausible JSON — while silently showing another instance's state. Repoint the upstream in the proxy source, then kill the listener **by explicit PID from `ss -ltnp | grep :PORT`** (`pkill -f` on the proxy filename matches your own command line and kills your shell), and re-assert the distinctive value before reporting the preview.
- **Embedded assets need a binary rebuild to preview.** When the console/site assets are compiled into the server binary rather than read from disk, editing the asset files changes nothing the browser can see. `strings <binary> | grep -c <a class or id from the edited asset>` confirms embedding before you spend time debugging a preview that is correctly serving an old build. Relink, then point the preview at the new binary.
- **A preview can be running an older binary than the tree you just tested.** A link is
  only a preview of the candidate if the *process* serves the candidate. A backend
  started hours ago from a different build directory answers 200 with plausible JSON
  while every gate result you quote belongs to a tree it is not running. Read the
  listener's actual executable path and start time (`ps -o lstart,args -p <PID>`) and
  compare it with the candidate before calling the preview tested. The same trap applies
  to an embedded-asset preview: a 200 proves the server is up, not that the bytes behind
  it are the ones you verified.
- **Send the image, not only the link.** A LAN URL only resolves from the owner's
  own network, and it is useless on the phone they are usually reading chat on. A
  screenshot works everywhere; send the link as well, never instead.
- **A dead candidate 404s, and a 404 on a preview port is not a hosting problem.**
  When one of several parallel preview ports returns 404 while its siblings return
  200, the workspace for that port simply has no entry document yet — the worker has
  not written one. Check the port's root for the expected file before diagnosing the
  server, and say plainly which lanes have a page and which do not rather than
  presenting a partial set as if it were the whole set.
- **Never present a lane that failed its own brief as a valid candidate.** If a lane
  was told to use a distinct palette and shipped the previously rejected values
  instead, label it rejected and re-run it; including it in the gallery implies the
  comparison succeeded when it did not. Verify divergence by measuring the dominant
  colours in each candidate's stylesheet, not by the fact that each has a file.
- **Confirm the served bytes are the candidate.** Recompute the candidate manifest and staged file set before launch; compare the served page and each referenced asset against their pinned hashes. For a frozen static preview, verify staged bytes before loading them into memory or recheck them at request time, because writable staging directories can otherwise change what a pinned preview serves. After launch, test the advertised URL in a fresh headless browser as well as over HTTP; a 200 alone does not prove styles, scripts or the manifest load.
- **Check every referenced asset resolves** before sending anything: `curl` each
  `assets/...` path the page names. A preview with a 404 stylesheet looks like a
  broken product and reads as your defect, not the server's.

## Voice, camera and device APIs need a secure context

A preview of a voice-first or device-using UI is **not testable over plain HTTP**, and
this is a construction failure rather than a bug to debug. `navigator.mediaDevices` does
not exist on an insecure origin, so `getUserMedia` and every mic-dependent panel is
undefined — the page loads, the orb animates, and voice silently cannot be reached. The
same applies to `SpeechRecognition` and `getUserMedia`-backed camera capture. Serve the
preview over TLS from the start when the deliverable touches a device API; discovering
it after the owner reports "voice does nothing" reads as a broken feature.

**A one-shot self-signed certificate cannot be made trusted, and importing it is a dead end.** `openssl req -x509` sets `basicConstraints: CA:TRUE` by default, and a browser refuses a CA certificate presented as a server certificate — no NSS trust flag (`C,,` or `P,P,P`) rescues it, and a correct SAN does not help because it answers a different question. Generate a two-tier chain (CA with `CA:TRUE`, leaf with `CA:FALSE` + `serverAuth`) and import **the CA only**. Prove it where it is cheap — `openssl verify -CAfile ca.pem server.pem` then `curl --cacert ca.pem` returning 200 — before touching a browser.

Terminating TLS in the preview's own server process is fine when no reverse proxy exists;
make it opt-in by presence of the cert/key env vars and log the chosen scheme on listen,
so a plain-HTTP start is never mistaken for a TLS one.

Full commands, the NSS import, and the profile-path trap: `references/owner-desktop-lan-tls.md`.

**Verify the secure context in the browser, not from the URL scheme.** After launch,
evaluate and assert all three:

```js
window.isSecureContext            // must be true
!!navigator.mediaDevices          // present or the mic is unreachable
!!(window.SpeechRecognition || window.webkitSpeechRecognition)
```

A self-signed cert still needs the browser to accept the exception before any of this
works; `Security.setIgnoreCertificateErrors` plus `Browser.grantPermissions` with
`audioCapture` lets an automated check answer honestly instead of reporting a false
negative. Tell the owner the certificate is self-signed and that they must click through
the warning — otherwise they conclude the preview is broken.

Do not stop at "the browser exposes the mic": capturing is not transcribing. Say plainly
that the device API is reachable and the capture→transcribe→respond round trip is still
unverified, rather than letting a green API check imply working voice.

## Asset URLs are whatever the page names, not what you assumed

Before declaring assets healthy, read the `src`/`href` values out of the served HTML and
fetch those exact paths. An SPA that keeps its engine files under a prefixed route
(`/ui/x.js`) 404s every guess at `/x.js`, and a wall of 404s from probing the wrong paths
looks identical to a genuinely broken preview. When a preview server maps local files to
routes by hand, add each new local asset to that mapping — a file that exists on disk but
is not in the allowlist still 404s.

### One self-contained HTML export per view (handoff to a web agent)

When the owner wants to hand a UI to a web agent, an external editor, or a person who
cannot run the dev server, produce **one HTML file that opens from `file://`** — no
server, no network, no build step. A web agent cannot run the project's node proxy or
Rust backend, so a multi-file preview is not a handoff artifact.

Build it with a reproducible script in the source tree, not by hand:

1. Inline every stylesheet and script **in load order** — engine globals must be defined
   before the shell script that consumes them.
2. Escape a literal `</script>` inside inlined JS as `<\/script>`, and `</` inside an
   embedded JSON payload, or the tag closes early and the file fails at parse time.
3. Snapshot each API response the UI reads into `<script type="application/json">` and
   rewrite the fetch layer to resolve from that snapshot, failing loudly for any path not
   captured — a panel with no data must say so, not render an empty state.
4. **State in the file that it is a snapshot.** Put capture time and "data will not
   update" in visible markup. A static export that looks live is the same class of
   dishonesty as fabricated content, and it is the version someone will demo.
5. Verify from `file://` in a real browser: assert zero `script[src]`/`link[href]`
   elements, the canvas actually paints, and each panel shows captured data.

Tell the owner it is one-way: edits to the export do not flow back into the project
source, so accepted changes must be ported deliberately.

**A snapshot shim makes the artifact permanently static — even when you host it.** If
the export overrides `window.fetch` to serve embedded JSON, that override is
unconditional by construction, so serving the same file from a real server still
returns the captured snapshot and every live call fails with "no data for /api/…".
The operator sees a broken backend while the backend is answering perfectly. Before
serving an export live, gate the shim on the protocol:

```js
var isFileProtocol = String(location.protocol || '').indexOf('file:') === 0;
if (isFileProtocol) { /* install the snapshot override */ }
else { /* strip the snapshot banner at DOMContentLoaded */ }
```

Keep the `file://` path as the snapshot and the `http(s)` path fully live; drop the
banner in live mode, because "captured data" on a live page is a false label in the
other direction.

**A script that strips or restyles markup below it must defer to `DOMContentLoaded`.**
The shim script sits near the top of the document, but the banner it removes is
defined hundreds of lines later, so `getElementById` returns `null` and the cleanup
silently does nothing — no error, no effect, and the page still shows what you
thought you had removed. Check `document.readyState` and register the handler when it
is `loading`. Verify by asserting the element is *gone* after load, never by
confirming the code was written.

## Moving the owner's URL to the current candidate

When the URL in use must carry the new build, swapping the served directory is the
whole effect. Do not copy new files over a checkout you were told to preserve.

1. Resolve the current listener and its working directory: `ss -ltnp | grep :<PORT>`,
   then `readlink -f /proc/<PID>/cwd`.
2. Hash the preserved checkout's files first, so you can prove afterwards that it
   was not modified.
3. Kill only that PID, wait until the port reports free, and start a new server with
   its working directory set to the candidate tree.
4. Read the new PID's working directory back, then `curl` the port and grep for a
   string that exists only in the new revision — a 200 with an unchanged title looks
   identical across revisions.
5. Re-curl every asset the page references. A server pointed at the wrong root serves
   HTML fine and 404s the stylesheet.
6. Re-hash the preserved checkout and report it unchanged.

A marketing site and a running product are different surfaces and usually need
different ports. Name each URL in the report so the owner is never guessing which
one they are looking at.

## Server-side dev instance (site being built on the VPS, owner watches live)

The LAN recipe above is for a candidate on the owner's own machine. When the thing
being built *lives on the server* (a static site, a wiki, a docs build) and the
owner wants to refresh-and-watch it, stand up a **dev instance**, not a frozen
candidate snapshot:

1. **Ship a working copy, not a release.** rsync the source tree to a dev
directory (`/opt/<app>-dev`), excluding `dist/`, `.git`, and any build output.
2. **Run a watcher build, not a fixed build.** The dev entrypoint serves the
   output directory *and* rebuilds on save (a debounced directory sweep is enough
   for a site of a few hundred pages; no bundler dependency needed). Log one line
   per build so progress is visible in `journalctl -u <unit> -f`.

   **If the owner requires that a content edit needs no rebuild at all, drop the
   build step rather than speeding it up.** Render from the source files per
   request and memoise the rendered output against a content signature (mtime +
   size), invalidated by a file watcher — a warm request is then a hash lookup and
   only a changed file re-renders. Keep the static builder as an optional exporter
   so both paths share one render implementation and cannot drift. The proof of
   this mode is identical: write a file on the server, refresh the public URL, see
   the change.
3. **Give it a systemd unit with `Restart=always`**, bound to `127.0.0.1` only. A
   dev server does not get to hold a public port directly.
4. **A dedicated preview subdomain behind nginx**, proxying to that loopback port
   with `X-Robots-Tag: noindex, nofollow, noarchive` and `Cache-Control:
   no-store`. Production hostname stays untouched until the owner approves a
   cutover; say so explicitly in the report.
5. **Prove the loop works before advertising it.** Edit a file on the *server*,
   wait for the watcher, then grep the served bytes at the public URL for a canary
   string you introduced. Remove the canary. A build log line proves the builder
   ran; the served string proves the browser will see it.
6. Run the full rendered gate suite against the **public URL**, not localhost.

A wildcard `*.domain` certificate and DNS wildcard mean an arbitrary subdomain
resolves to Cloudflare and reaches nginx — but nginx has no vhost for it and the
catch-all returns 404. That 404 is the correct answer for an unpublished host,
not a preview bug.

### Promoting the dev instance to the real hostname, and retiring the preview

The cutover is an external production effect: it needs the owner's authority and a
named rollback before the first byte changes.

1. **Back up the vhost first, and name the rollback file in the report.**
   `cp -a sites-available/<host>.conf sites-available/<host>.conf.pre-cutover-<stamp>`.
   Rollback is then a restore plus a reload, and you have said so before the change.
2. **Validate before reloading.** Write the new vhost, `nginx -t`, and only reload on
   success. A failed test with the old config still in place costs nothing; a reload
   that drops the vhost takes the site down.
3. **Prove the new host serves the new thing, not merely a 200.** Check the page
   *title* and a string only the new build emits. A hostname returning 200 can be a
   proxy to the old app, a placeholder, or a catch-all — three different failures
   that all answer `200`.
4. **Run the full gate suite against the new hostname**, and re-run whatever
   monitored the old one so a regression in the swap is caught now.
5. **Retire the preview by redirecting, not by deleting.** Replace its vhost with a
   `301` to the equivalent path on the production host so every saved preview link
   keeps working; leave the preview unit in place for testing. Deleting the preview
   instead breaks every link the owner was given during the build.

An unreachable or dead predecessor makes this easier to justify and harder to
verify: confirm what the *old* host actually served before the swap (a placeholder
returning 503 is common), so the report can state what the cutover replaced rather
than implying an upgrade from something working.

**Edit the template, never the deployed file.** When the vhost or unit is written
by a heredoc inside a deploy script, a hand-edit to `/etc/nginx/...` is lost on
the next run, and running the script again silently reverts your fix. Patch the
heredoc in the script and re-run it.

**A no-op string replacement exits 0.** A heredoc body containing escaped quotes
(`auth_basic \"…\"`) will not match a search string written with plain quotes, so
the replace does nothing and the script still reports success. After any
scripted edit to a generator, grep the **generated output** for the new value and
for the old one — assert the new string is present, and never infer the edit
landed from the exit status.

**`rsync --delete` in a deploy script destroys the remote's work directories.**
The sync exists to make the remote mirror the source, so anything that exists
only on the remote — staged-but-unpublished content, an upload queue, a trash
holding deleted records — is deleted on every deploy. It looks like nothing until
the work is gone, and re-running the deploy cannot restore it. Protect state
paths explicitly, because an `--exclude` only stops that path being *transferred*;
it takes a filter to stop it being *deleted*:

```bash
rsync -az --delete \\
  --exclude '.git' --exclude 'dist' --exclude 'node_modules' \\
  --filter 'protect .submissions/***' \\
  --filter 'protect content/_staging/***' \\
  --filter 'protect .trash/***' \\
  ./ "${HOST}:${REMOTE}/"
```

Classify every remote directory before adding it to a synced tree: build output
is disposable and should be excluded, but anything a human or a queue produced is
**state** and needs a protect filter. Verify by creating a sentinel file in each
protected directory, deploying, and confirming the sentinel survives.

## LAN-only static preview recipe

1. Recompute the candidate pin and stage only its required public files into an isolated directory; enumerate and hash the exact staged set. Never serve the repository root or credentials.
2. Use a dedicated static handler that binds only the owner-authorized LAN address and port, maps or redirects the entry route correctly, rejects unlisted paths and backend routes, and sends `no-store` and `noindex` headers. Verify staged bytes against the pin at startup and serve a frozen snapshot, or revalidate on each request.
3. Run the risk-required independent read-only check on the exact effect packet and server, then start the owned process in the background only with named preview authority. Keep the previous preview unchanged unless its replacement is separately authorized.
4. Check `ss -lntp` for the exact bind and PID; use `curl --noproxy '*'` on the advertised LAN URL, compare every served asset hash with the pin, probe forbidden paths, and exercise the page in a fresh headless browser. Report separately that reachability from another device is unverified if only the host was tested.
5. Give the owner the LAN URL and screenshot, identify it as an unaccepted/static candidate where applicable, and keep the owned listener available for review. A new candidate or a public-internet preview is a separate effect; plain HTTP on a public address is not a private preview.

## Putting the preview on the owner's own desktop screen

When the owner says "open it on my desktop" or "fullscreen", the deliverable is a window
on THEIR display. Three rules, each of which otherwise produces a confident report about
a browser they cannot see:

- **Use the owner's own X cookie; do not reach for `xhost` first.** On a Linux desktop
  session `DISPLAY=:0 XAUTHORITY=/home/<user>/.Xauthority` is usually already sufficient
  because the cookie belongs to the logged-in user. `xhost` is frequently not installed,
  which sends the owner off to install something unnecessary.
- **Probe with a binary you have confirmed exists.** `xset q` failing looks identical to a
  denied display, because the tool is absent rather than the permission. Name the binary
  that produced the reading.
- **`--start-fullscreen` is not fullscreen.** Under openbox it yields a decorated window
  (`1366x747` at `0,21` on a `1366x768` screen). Use `--kiosk` or send `F11`, and confirm by
  geometry: the window must equal the screen at `0,0`.

**Verify the window title, not the process count.** `pgrep -c firefox` is satisfied by a
start page, a certificate interstitial, or a stale tab. Require the page title at full
screen size — "Firefox is running" and "the app is on screen" are different claims.

Never `pkill -f <browser>`: the pattern matches your own command line and the shell takes
the SIGTERM (exit `-15`) mid-sequence. Resolve the PID with `pgrep -x` and kill that.

Commands, the geometry table, NSS profile paths and the interstitial check:
`references/owner-desktop-lan-tls.md`.

## Pitfalls (learned the hard way — do NOT repeat)
1. **`cloudflared tunnel --url http://localhost:PORT` returns 404 for everything.**
   Root cause: `localhost` resolves to `::1` (IPv6) but `python -m http.server` binds
   IPv4 only → cloudflared's upstream connection dies → 404. FIX: use
   `cloudflared tunnel --url http://127.0.0.1:PORT` (force IPv4). Even then, on this host
   it returned **530 (origin unreachable)** — cloudflared's outbound to localhost was
   being intercepted. The firewall-port method above is simply more reliable here; prefer it.
2. **`pkill -f 'cloudflared tunnel --url'` kills your own shell.** The pattern string also
   matches the bash command you are currently running (which contains that string) → the
   shell receives SIGTERM (exit -15) and the whole command aborts. FIX: kill by explicit
   PID (`kill <PID>` from `pgrep -f trycloudflare | grep -v config`, or use the exact PID),
   never by a pattern that appears in your own command line. Same trap applies to any
   `pkill -f` whose pattern is present in the current invocation.
3. **Don't touch the system cloudflared tunnel.** A persistent `cloudflared --config
   /etc/cloudflared/config.yml tunnel run` (PID separate from your ad-hoc ones) already
   exists. Filter it out (`grep -v config.yml`) and never kill it.
4. **`python -m http.server` in foreground is rejected** as a long-lived server by
   smart-approval. Launch with terminal background=true instead.

## Accepted Next/React candidate preview

When the owner asks to expose an accepted Next/React candidate on a preview hostname, use the class-level `evidence-gated-preview-deployment` skill. Treat it as an external effect: inspect the exact hostname/vhost first, because an existing `preview.*` host may serve another product; stage a unique immutable release; run a dedicated loopback-only standalone runtime behind nginx; preserve rollback; validate `nginx -t`; and verify the public edge. Do not point a static nginx `root` at a Next standalone directory: that exposes `server.js` and returns 403/404 for app routes. A copied release, `healthz`, local HTTP, or `nginx -t` is not a usable public preview. See its `skill_view(name='evidence-gated-preview-deployment', file_path='references/standalone-next-preview.md')` and `skill_view(name='evidence-gated-preview-deployment', file_path='references/preview-edge-header-matrix.md')`.

## Candidate cutover against the real backend

When the owner explicitly asks to run a frontend candidate on the real public hostname so they can test the real backend, use `references/live-candidate-cutover.md`. Treat this as an external production effect, not a harmless local preview: pin the candidate, preflight the exact backend origin/CORS contract, snapshot the live `dist/`, swap only the generated static root, verify the public marker and browser path, and retain the rollback tree until owner testing ends. A build pass or HTTP 200 alone is not backend/user-path proof.

## Verification
- `ss -lntp` shows the intended address, port and owned PID, not an unexpected all-interface listener.
- The advertised URL and every required asset return the exact pinned candidate bytes; a fresh browser renders the page and its controls.
- When a separately authorized firewall or public-edge route exists, verify its specific rule and test from the appropriate network independently; a request from the same host does not prove another device can reach it.
- For canonical-host candidate testing, record public HTTP, backend JSON/CORS, browser interaction, exact hashes, and backup/rollback paths separately.
- Close the port or restore the prior static tree only under the owner’s direction.

## References
- `references/cloudflared-debug.md` — transcript of the 404→530 failure chain and why the
  firewall-port method won.
- `references/owner-desktop-lan-tls.md` — the two-tier CA/leaf recipe a browser will
  actually trust, the NSS import and profile-path trap, and driving the owner's own
  desktop browser (geometry, kiosk, window-title verification).
