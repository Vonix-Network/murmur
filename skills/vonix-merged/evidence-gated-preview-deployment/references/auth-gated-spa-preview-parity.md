# Auth-gated SPA previews: why `/login` loops and how to close it

Use when a preview host serves a session-gated SPA (admin dashboards, member consoles)
and the owner reports "sign in just goes back to itself", or before you declare such a
preview usable.

## Mechanism

A preview vhost is usually minimal:

```nginx
location /api/  { proxy_pass http://<preview-upstream>; }
location /        { try_files $uri $uri/ /index.html; }
```

The SPA's sign-in control is origin-relative (`/login?next=…`) so it works on the
production host. On the preview host that path is not proxied, so `try_files` returns
`index.html` — the SPA loads, its auth gate runs again, and the button appears to point
at itself. Production hosts typically carry an auth-path rewrite that previews lack:

```nginx
location ~ ^/(login|register|forgot-password|reset-password)(/|$) {
    return 302 https://<main-site>$request_uri;
}
```

So the defect is usually **vhost parity**, not application code. Diagnose before editing
source: if the same bundle authenticates correctly on the production host, the app is not
the problem.

## Procedure

1. Compare the preview vhost against the production vhost for that same app: diff the
   `location` blocks, not just the `server_name`/`root`. Record what production has that
   the preview does not.
2. Probe with **GET**, not HEAD: `curl -s -o /dev/null -D - "https://<preview-host>/login?next=…"`.
   Require `302` plus a `location:` pointing at a real login origin (or a served login
   form). A `200` whose body is the SPA shell is the loop. `curl -I` can report a
   different status for the same URL — never close on a HEAD-only probe.
3. Probe the **final destination** too: `curl -sL -o /dev/null -w '%{url_effective} %{http_code}'`
   and check the title/form fields. A redirect that lands on another catchall page is not
   a fix.
4. Add the missing block to the preview vhost only. Back up the exact file first
   (`/root/nginx-backups/<vhost>.<ts>.bak`), keep the block inside the same server scope so
   server-level `X-Robots-Tag: noindex` and security headers still apply, then `nginx -t`
   and reload the proxy.
5. Re-verify after reload: the auth routes return `302`, the SPA root and its hashed
   assets still return `200`, and `x-robots-tag: noindex` is still present. A proxy edit is
   a separate gate from the release switch — record it separately in the effect packet.
6. Verify the user path in a browser: read the button's `href`, click it, and assert the
   landing URL, page title and presence of the identity/password fields. Curl proves the
   route; only the browser proves the control.

## Rules

- Keep auth `href`s origin-relative in the app. Adding an absolute login origin in code
  hides the vhost gap and makes preview and production diverge; parity keeps one code path.
- A cross-host `next=` may be ignored by the destination login app. Confirm whether the
  session cookie is scoped to the shared parent domain; if it is, signing in and navigating
  back authenticates even when the redirect lands on the main site. Say that plainly instead
  of claiming the round-trip is verified.
- Do not "fix" this by proxying the whole app on the preview host — that turns a static
  preview into a second runtime and changes the deployment model.

## Report shape

```text
CAUSE: preview vhost missing auth-path rewrite (production parity gap)
FIX: <vhost> + block, backup path, nginx -t, reload
EVIDENCE: GET /login -> 302 -> <login origin>; final page title + form fields; root/assets 200; noindex intact
UNVERIFIED: post-login cross-host return
ROLLBACK: restore <backup path> + reload
```
