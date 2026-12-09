# Local visual preview workflow

Use this when the owner wants to see the current site but local app setup is not ready. Prefer the full Express + PostgreSQL preview in `docs/DEV-LOCAL.md` when the owner needs API behavior, authenticated flows, live data, or websocket features.

## Static-only preview

1. Check whether the app is already running and whether its local prerequisites are safe to use. Do not bypass setup, mutate `data/config.json`, reset credentials, or point a preview at production just to show a page.
2. If only a visual preview is appropriate, choose a free port and serve the public directory, not the repository root:

   ```bash
   python3 -m http.server 4173 --bind 127.0.0.1 --directory "$PWD/public"
   ```

   Keep the listener on `127.0.0.1`; never widen it to `0.0.0.0` to solve WSL reachability. Keep the background server alive while the owner is viewing it, retain its process handle, and stop that specific process when asked.
3. Open `/` first and inspect its title/headline. Check `/landing/` only if that is the requested surface; the SPA root may be the current redesign while `/landing/` is a separately ported page.
4. Verify in Playwright: visible title and headline, page errors, console errors, and failed network responses. A page that renders and has no `pageerror` can still have missing styles, fonts, or API data.
5. Report the preview as static-only. Python's file server does not implement Express route handling, `/api/*`, `/socket.io/`, or the app's `/vendor/*` mappings; expect dynamic data, auth, sockets, and some fonts to fail. Do not imply those behaviors were tested.

## Opening from Windows when Hermes is running in WSL

Verify host-side reachability before sharing the URL. Only start the browser after the request returns HTTP 200:

```powershell
$u = "http://127.0.0.1:4173/"
$r = Invoke-WebRequest -UseBasicParsing -Uri $u -TimeoutSec 8
if ($r.StatusCode -eq 200) { Start-Process $u }
```

Use the actual port and path chosen for this preview. WSL networking mode affects host reachability, so do not assume the URL works merely because a curl from inside WSL succeeds.