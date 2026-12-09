# Screenshotting an authenticated SPA candidate

Use when the owner asks for visual proof of an admin/dashboard candidate that sits behind session auth and no credential may be typed or copied into the agent.

Two facts make this hard: the app shell only renders after `/api/auth/me`, and the live host's data calls need a real session. Solve the *shell* problem locally; leave the *data* problem honest.

## Recipe

1. **Copy the built candidate** to a scratch harness directory (never edit the deployed release):
   `cp -r dist /<scratch>/admin-harness`

2. **Inject a session stub** as an inline `<script>` immediately after `<head>` in `index.html`, BEFORE the module bundle. Intercept only the two gate endpoints and pass everything else through, so every data surface still fails closed:

   ```js
   (function(){
     var PERMS = [/* copy the exact perm keys from nav.ts / the page gates */];
     var orig = window.fetch;
     window.fetch = function(input, init){
       var url = typeof input === 'string' ? input : (input && input.url) || '';
       var p = url.replace(/^https?:\/\/[^/]+/, '');
       function json(o){ return Promise.resolve(new Response(JSON.stringify(o), {status:200, headers:{'Content-Type':'application/json'}})); }
       if (p.indexOf('/api/auth/me') === 0) return json({id:'stub', username:'preview', display_name:'Preview Mode', role:'superadmin', avatar:null});
       if (p.indexOf('/api/admin/permissions/mine') === 0) return json({role:'superadmin', permissions:PERMS});
       return orig.apply(this, arguments);
     };
   })();
   ```

   Stub the session ONLY. Stubbing data endpoints produces screenshots that look populated but show numbers nobody can vouch for; the empty/error states are real UI and the owner needs to judge them.

3. **Serve with an SPA fallback.** A history-router route such as `/users` 404s under `python -m http.server`. Use a stdlib handler that rewrites unknown extension-less paths to `/index.html` and binds `127.0.0.1`.

4. **Capture one route per Chrome process**, sequentially:

   ```bash
   "$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars \
     --no-first-run --no-default-browser-check \
     --user-data-dir="C:/Users/<u>/AppData/Local/Temp/cr-shot-$i" \
     --window-size=1600,1000 --virtual-time-budget=9000 \
     --screenshot="C:/.../shots/<name>.png" "http://127.0.0.1:8899$path"
   ```

## Before a human is asked to sign in

A preview vhost that serves an SPA through `try_files $uri $uri/ /index.html;` answers `/login` with the app itself. The auth gate links to `/login?next=…`, so the sign-in button reloads the same dashboard and reads as broken — check this before blaming the app.

- Give the preview vhost the same auth-path redirect the production host already uses, so it is parity rather than new behaviour:

  ```nginx
  location ~ ^/(login|register|forgot-password|reset-password)(/|$) {
      return 302 https://<main-site>$request_uri;
  }
  ```

- Back up the vhost, `nginx -t`, reload, then verify with a **GET** (`curl -s -o /dev/null -D -`) and confirm `302` plus the preserved `?next=`. A `HEAD` probe can report `200` and hide the redirect.
- Resolve the real auth host from live config by probing candidates and keeping the one whose final page title is the login surface, not a generic SPA shell.
- Re-check afterwards that the SPA root, hashed assets and `/api` proxy still respond, and that `X-Robots-Tag: noindex` survives (server-level headers still apply to a `location` containing only `return`).

## Real session without typing a password

Stubbed sessions prove layout, never data wiring. When the owner authorizes an agent account, capture with a real session instead:

1. **Create a dedicated account, not a share of the owner's.** Read the role gate in source first: a hardcoded `ADMIN_ROLES` set rejects a custom read-only role, and permissions are usually per-role (`admin_role_permissions`) rather than per-user — so say plainly which least-privilege role actually works instead of promising read-only. Store the generated password in the profile `.env` (0644-free, never printed), shred any server-side temp copy.
2. **Mint the session server-side.** Sign the app's own JWT claim shape with its secret, then install it over CDP:

   ```python
   cdp("Network.enable")
   cdp("Network.setCookie", name="<cookie>", value=<token>, domain=".<apex>",
       path="/", secure=True, httpOnly=True, sameSite="Lax")
   ```

   Take the cookie name/domain/flags from the app's session-cookie service, not from memory. Then require `fetch('/api/auth/me')` to return **200 with the expected identity** before taking any screenshot.
3. **Prove the account is human-usable too** with one API login using the stored password: expect 200 plus `Set-Cookie` carrying `HttpOnly`/`Secure`/`Domain`. A session you minted alone can hide a broken account.
4. **Diff the render against the live payload.** Fetch the endpoint a tile/card reads and compare its keys to the fields the component references. A tile bound to a field the API never returns renders a permanent em-dash: report it as a wiring defect and give the real source (a series/time-window endpoint usually exists) rather than deleting the tile or inventing numbers.

## Pitfalls

- **Pass native Windows paths to `--screenshot` and `--user-data-dir`.** MSYS `/c/...` paths are not translated for native binaries; Chrome reports "Failed to write file ... The system cannot find the path specified" and no PNG appears.
- **Add `--no-sandbox` when driving an ms-playwright chromium binary.** Without it the process dies with `Sandbox cannot access executable ... Access is denied` and writes nothing.
- **Loop sequentially, one process per route.** Launching a batch of routes inside one driver session degrades and starts timing out; a per-route process with its own profile directory is boring and reliable.
- **`--virtual-time-budget` must exceed the app's first paint** (≈9s is safe for a heavy MUI bundle); too short yields a blank or half-painted frame.
- **Label the harness in the report.** Say plainly that the session was stubbed and that data regions show the app's honest unavailable/empty states, not the design's final density.
- **Discord caps ~10 attachments per message.** For more screenshots, build contact sheets (PIL grid, small label per cell) and send the sheets plus the strongest singles; state the directory holding the full-size files.
- **Clean up.** Kill the harness server, delete the harness tree and every `cr-shot-*` profile, and report the removal. A leftover static server on loopback is a forgotten process, not evidence.
