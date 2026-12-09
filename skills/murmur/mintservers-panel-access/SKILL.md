---
name: mintservers-panel-access
description: Use for SSO-only game panels: reads, files, console, schedules.
license: MIT
author: Hermes Agent
version: 1.1.0
category: devops
---

<!-- provenance: hermes-oro:devops/mintservers-panel-access sha256:d96a89961d8bb4d7; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# MintServers / SSO-gated Pterodactyl panel access

Reach a game panel that *claims* to have no API, by keeping a logged-in browser
profile and riding its tokenised SSO handoff into the Pterodactyl client API.

## When to use

- Host support says "we don't have an API" and the panel's `/account/api` key
  page is hidden or unreachable in their rebrand.
- The panel is Pterodactyl underneath (detect: a `pterodactyl_session` cookie +
  a Laravel `csrf-token` meta tag on the login page).
- You need read access (state, RAM/disk limits, live stats) or guarded writes
  (console) without a `ptlc_` key.

## The core recipe (MintServers, generalises to any SSO-gated Pterodactyl)

1. **Detect it's Pterodactyl.** `curl -sSI https://panel.<host>/` and look for
   `set-cookie: pterodactyl_session=...` and `XSRF-TOKEN`. Then
   `curl -o /dev/null -w '%{http_code}' /api/client` — **401 (not 404) proves the
   client API exists** and only needs auth. That alone disproves "no API".
2. **Find the real panel entry point.** The panel host often 302s to a billing
   dashboard when hit cold. On the billing dashboard, find the *Open Game Panel*
   link — it is a tokenised handoff, e.g.
   `https://<billing>/pterodactyl/<SERVICE_ID>/login-panel`.
3. **Persistent browser profile.** Playwright `launch_persistent_context(user_data_dir=...)`.
   Log in **once, visibly** (`login` subcommand), and the session persists on disk.
   This handles auth stored in cookies *and* localStorage — a raw cookie alone
   fails if the panel uses localStorage.
4. **Re-issue the handoff on EVERY call.** `page.goto(SSO_URL)` then query. The
   panel session is per-handoff; a cold `panel.<host>/server/<id>` visit bounces
   back to billing. This is the single most important gotcha.
5. **Query the client API from inside the page**:
   ```js
   await fetch('/api/client/servers/<ID>', {headers:{'Accept':'application/json'}})
   ```
   Runs same-origin with the live session cookie — returns JSON, no key at all.

## Pin the target before investigating

Resolve the human target to an exact panel and server identity **before** reading
logs, configs, crash reports, or using console access:

1. Treat names such as “Mint”, “production”, or a pack name as hints, not IDs.
2. List servers from every connected panel integration when more than one panel is
   available; map the owner’s wording to the exact `panel`, server identifier,
   UUID, and displayed name.
3. Pin that tuple in the investigation notes and collect all evidence only from
   it. A finding from another server is invalid even when the symptom sounds
   identical.
4. If the owner corrects the target mid-task, stop carrying forward the old
   evidence. Re-run target resolution and fresh read-only discovery against the
   corrected server before diagnosing or proposing a fix.
5. Report the resolved server explicitly in the result so the owner can catch a
   cross-panel mix-up immediately.

Never silently fall back to the first matching server or to the server used by a
previous request; cross-panel IDs and files are not interchangeable.

## IDs are three different things (do not conflate)

| Name | Example | Where used |
|---|---|---|
| `SERVICE_ID` | `33797` | billing URL `/pterodactyl/<id>/login-panel`, `/service/<id>/manage` |
| server identifier | `0e680027` | panel API `/api/client/servers/<id>` |
| uuid | `0e680027-573b-...` | API paths also accept full uuid |

## Useful endpoints

- `/api/client` — all servers (owner, node, sftp_details, support_pin, uuid)
- `/api/client/servers/<id>` — full object incl. `limits` (authoritative RAM/disk/CPU) and `invocation`
- `/api/client/servers/<id>/resources` — live `current_state`, memory_bytes, cpu_absolute, disk_bytes, uptime
- `/api/client/servers/<id>/command` — POST `{command}` console write
- MintServers custom namespace seen live: `/game-switcher/facts` (trivia, not config)

**Pterodactyl `uptime` is MILLISECONDS**, not seconds — divide by 60000 for minutes.

## Writes need the panel's CSRF token, not just the session

A bare `fetch` POST from an SSO'd page returns **HTTP 419 `CSRF token mismatch`**.
Read `meta[name="csrf-token"]` from a *panel* page (not the billing SSO landing)
and send it as `X-CSRF-TOKEN`, with `credentials:'same-origin'`:

```python
call = lambda page, m, p, b=None: page.evaluate("""async ([m,p,b]) => {
    const meta=document.querySelector('meta[name="csrf-token"]');
    const opts={method:m, credentials:'same-origin',
        headers:{'Accept':'application/json','Content-Type':'application/json',
                 'X-CSRF-TOKEN':meta?meta.getAttribute('content'):''}};
    if(b!==null) opts.body=JSON.stringify(b);
    const r=await fetch(p,opts);
    return {s:r.status, b:(await r.text()).slice(0,12000)};
}""", [m,p,b])
```

**The JSON response is long — slice at 12000+, not 600.** A 600-char cap truncates
mid-string and `json.loads` raises `Unterminated string`. That failure looks like a
broken API and is really your own read buffer.

## Uploads ignore `?directory=` — files land in the container ROOT

`files/upload?directory=%2Fsome%2Fdir` returns a signed node URL and the upload
then succeeds with **HTTP 200 and an empty body**, but the file appears at `/`,
not in the requested directory. The panel's own Activity log confirms it
(`Uploaded /./name.js`). **Do not trust the upload response or a listing of the
target directory** — list `/` to find the file.

Correct sequence: upload to root, then move with `files/rename` (PUT):

```python
call(page, 'PUT', f'/api/client/servers/{SID}/files/rename',
     {'root': '/', 'files': [{'from': NAME, 'to': 'kubejs/server_scripts/' + NAME}]})
```

Returns `204` on success. Verify by hash: `files/download?file=<path>` gives a
signed URL; compare sha256 against the local file. Also clean up strays with
`files/delete` POST `{'root':'/','files':['/name']}` (204).

## Schedules: exact API shape (the UI form is NOT the API)

The panel's schedule builder sends cron fields, not the form's `every_value` /
`every_unit` / `starting_hour` names. Capture the real shape by intercepting the
panel's own submit (`page.on('request', ...)` filtering `/schedules`):

```json
{"is_active":false, "only_when_online":false, "name":"...",
 "minute":"0", "hour":"0-23/12", "day_of_month":"*",
 "month":"*", "day_of_week":"*", "timezone":"America/New_York"}
```

- `hour: "0-23/12"` = every 12 hours anchored at 00:00 → `next_run_at` proves it.
- Creating with the wrong key names returns **422 `The minute field is required.`** —
  a field-name error, not a permission error. Do not read it as "no write access".
- The tasks sub-resource is **POST-only**; `GET /schedules/<id>/tasks` returns 405.
  Read tasks from the `relationships.tasks.data` array on the schedule object itself.
- Each schedule object also carries `next_run_at`; read it back after every change
  and convert it to local time — it is the only proof the cron resolved as intended.

### `time_offset` is in **SECONDS**, is per-task, and is capped at 900

Three traps matter here, and the panel UI exposes the first one:

- **The unit is SECONDS, not minutes.** `time_offset: 15` renders as `15s later`,
  not 15 minutes. A green `200` does not validate the intended timing — read the
  rendered task list.
- **The delay is relative to the NEXT task.** The schedule cron queues the first
  task; after that task runs, Pterodactyl queues the next task with that next
  task's `time_offset`. Therefore each stored offset is a delta after the previous
  task, not an absolute offset from the cron fire.
- **The maximum is 900 seconds (15 minutes) per task.** Exceeding it returns
  `422 The time offset may not be greater than 900.` This does **not** limit the
  total schedule duration: chain multiple tasks, each with a delay <= 900s.
- `time_offset` must also be `>= 0`; negative offsets are rejected. Put the cron
  at the first warning and express the countdown as relative positive delays.

For a restart at 00:00/12:00 with warnings 30/15/10/5/3/2/1 minutes, use one
schedule at `23,11:30` and relative offsets:
`0, 900, 300, 300, 120, 60, 60, 60` seconds. The cumulative duration is 1800s:
23:30, 23:45, 23:50, 23:55, 23:57, 23:58, 23:59, 00:00.

### Countdown warnings: one schedule with ordered tasks (required owner shape)

The owner's required shape for restart ladders is **one schedule, all tellraws as
ordered tasks, then the restart last** — not multiple schedules and not a script
mod. Insert the tasks in sequence order and use relative `time_offset` deltas.
Tasks at the same offset retain their `sequence_id` order, but normally each
warning should use a delay matching the gap to the next warning.
Do **not** reach for a KubeJS/`ServerEvents.tick` script to own countdowns. It was
tried and rejected: it puts server behavior in a script mod, duplicates timing the
panel already owns, and needs a reload to change. Panel tasks are visible in the
UI, editable by the owner, and survive mod changes. Reserve scripting for logic
the panel genuinely cannot express.

Verify a ladder before reporting it done:
1. Read every task back in `sequence_id` order.
2. Confirm each `time_offset` is seconds and matches the gap from the previous task.
3. Sum the offsets and map the cumulative timestamps to the owner's timezone.
4. Confirm the message text's stated minutes matches the wall-clock timestamp.
5. Activate, then read `next_run_at` back.

## Do the WRITE-path recon before building, not after

Read-only recon (listing files, reading a schedule back) proves only that you can
*read*. A schedule/upload can look perfect in your own scripts and still be wrong
in the UI, because the panel's custom builder and the API disagree about units,
key names, and defaults. Before declaring a panel automation done:

1. **Capture the panel's OWN request for the first one you build.** Open the real
   form, fill it out, and intercept the submit
   (`page.on('request', ...)` filtering the endpoint). MintServers' schedule form
   posts cron fields (`minute`/`hour`/`day_of_month`/) — *not* the form's visible
   field names (`every_value`, `every_unit`, `starting_hour`). Guessing the API
   shape from the form labels costs a 422 and a rebuild.
2. **Read the rendered UI, not only the API response.** Screenshots of the task
   list (`15s later`) or the cron description are the fastest confirmation that
   the panel agrees with your intent. Ask the owner for a screenshot when a value
   is ambiguous rather than re-asserting it from the API.
3. **Prefer the mechanism the owner can edit.** Panel-native schedules and
   commands over injected scripts; a change the owner can make in the UI beats one
   that needs an agent and a reload.
4. **Never report "set up and verified" from a stored config or a green write.**
   State plainly which parts are read-back-verified and which have not yet
   executed. A schedule whose first firing is hours away is *configured*, not
   *proven*.

## When the owner corrects the design mid-stream

A correction like "do it this way instead" supersedes your working design, even
if your design was technically functional. Rebuild to the stated shape; do not
defend the old one or leave both in place. Clean up superseded artifacts in the
same pass (delete the replaced schedules, remove the stray uploads) and say what
you removed — leaving an orphaned schedule armed is a live hazard.

## No MCP for MintServers — the profile lane is the only route

Do not reach for `mcp__pterodactyl__*` when the target is MintServers. In this
setup only `pterodactyl` (TheGameHosting) and `pterodactyl2` (Kinetic) are
configured; MintServers has **no** MCP integration, so every Mint read/write must
go through the persistent browser profile (`~/.hermes/mint-panel-profile`, service
`33797`, server `0e680027`). A Mint server will not appear in `list_servers`.

## Diagnosing a live frozen server

A server can remain `running` while the Minecraft main thread is stalled:

- Treat `list` or other console commands that receive no in-game response, player authentication without `joined the game`, `Can't keep up!` debt, and player timeouts as **game-thread starvation**, not proof that MintServers or its websocket is down.
- Correlate `resources` with the game log: uptime/state prove process presence only; command output and completed join lines prove server-thread progress.
- Preserve the log window and classify shutdown, stall, and transport failure separately before using power actions. A panel restart may recover memory, but it does not identify the mod or worldgen cause.

## Diagnosing "won't start": the panel state LIES

MintServers can show `current_state: starting` **forever** after a boot-blocking
mod exception. Proof it is a zombie, not progress:

- `resources.uptime` climbs without bound (hours) while `Done (` never appears.
- `logs/latest.log` holds exactly **one** `ModLauncher running` line and **zero**
  `Done (` lines, and its tail ends in a stack trace.
- Memory sits at a flat plateau (`~4 GB` of a 32 GB limit) and `cpu_absolute` is
  idle-ish — the JVM is alive but parked on a dead main thread.

Never report "still starting, give it time." Count the boot and Done markers.

### Wrong-Minecraft-version jar is the usual boot blocker

The signature is a mappings-level error thrown from a specific mod's own class:

```text
java.lang.NoSuchFieldError: Class net.minecraft.core.Registry does not have member field
  'net.minecraft.resources.ResourceKey f_122885_'
  at TRANSFORMER/randomtp@6.4.0+1.18.2/com.gmail.picono435.randomtp.commands.RTPBCommand.register(...)
```

The `TRANSFORMER/<mod>@<version>` frame names the culprit and its version. Confirm
it, then prove the file is new: list `/mods` and sort by `modified_at` — a jar that
is the **only** file changed in the last 48h (and absent from the previous crash
report) is the introduced variable.

Verify the version claim against the upstream index rather than guessing from the
filename: `https://api.modrinth.com/v2/project/<slug>/version?loaders=%5B%22forge%22%5D`
and match the `game_versions` array for the entry whose `filename` equals the
loaded jar. A jar named `+1.18.2` is genuinely 1.18-only; the 1.20/1.20.1 Forge
build is a different file (e.g. `randomtp-8.0.0+1.20-forge.jar`).

Preferred fix shape: **disable, don't delete** — rename `<mod>.jar` to
`<mod>.jar.disabled` (reversible), restart, then upload the correct build.

## The invocation field is NOT the live command line

`/api/client/servers/<id>` `attributes.invocation` is the *stored config string*.
It can show `-Xmx32G` while the running JVM launched without `-Xmx` (defaulting
to ~25% of container RAM). **The crash report's `JVM Flags:` line is the
authoritative record of what actually launched.** Never tell the owner a heap
change is live from the invocation field alone — confirm with a fresh boot's
crash report or a `Done`-era log, and check `resources.uptime` has reset.

### Reading files (logs, crash reports) through the panel

`files/list?directory=%2F<dir>` gives name/size/modified_at/mimetype — filter by
`modified_at` to find the last-24h artifacts. To read a file's contents, the
`files/download` endpoint returns a **signed URL** (`attributes.url`, host is the
node's `:8443`), not bytes — fetch it separately:

```python
url = page.evaluate("""async ([sid,f]) => {
    const r = await fetch('/api/client/servers/'+sid+'/files/download?file='+encodeURIComponent(f),
        {headers:{'Accept':'application/json'}});
    return (await r.json()).attributes.url;
}""", [SID, "/logs/latest.log"])
data = urllib.request.urlopen(url, timeout=60).read()
```

Two failure signatures: a path that does **not** exist returns a transport-level
**HTTP 500**, not a clean 404 — do not read 500 as "server broken"; re-issue
against a known-absent path as a control. And the boot banner you want
(`ModLauncher running: args [...]`, `Done (Ns)`) is at the **head** of a rotated
log; a `latest.log` may be a rolling tail with no version line, so prefer a
rotated `.log.gz` or read the head explicitly.

**Pick the archive by coverage, not by filename date.** After a crash the live
`latest.log` usually begins *after* the restart and contains none of the incident.
The rotated file to fetch is the one whose `modified_at` is a few seconds **after**
the crash timestamp — that is the rotation that closed the incident window. Prove
coverage before reading it: require exactly one boot marker (`ModLauncher running`)
and one `Stopping server` for the window. A file dated today can still hold
pre-dawn lines from yesterday's session; the dates in the filename are not the
window.

Both `debug.log` and `latest.log` are live and grow while the server runs, so a
listing taken mid-read shifts under you — re-list rather than assuming a size is
stable. `files/download` on a large `debug.log` (multi-MB) is wasteful; prefer a
rotated `.log.gz` and decompress locally.

## Chromium lib problem (headless Linux, no sudo)

A bundled chromium often dies with `libnspr4.so: cannot open shared object file`.
Without root, supply the libs locally:

```bash
mkdir -p ~/.hermes/cache/scratch/chromium-libs && cd $_
for p in libnspr4 libnss3 libexpat1 libdrm2 libxkbcommon0 libxcomposite1 \
         libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 libcairo2 \
         libasound2t64 libwayland-client0; do apt-get download $p; done
for d in *.deb; do dpkg-deb -x "$d" root/; done
# then: export LD_LIBRARY_PATH=~/.hermes/cache/scratch/chromium-libs/root/usr/lib/x86_64-linux-gnu
```

`apt-get download` works **without sudo**. Set `LD_LIBRARY_PATH` *inside* the
script so callers don't need a wrapper. Harmless `dbus/UPower` warnings are not
failures — confirm success by reading back an actual page title.

Also: `python3 -m pip install --user playwright` + `python3 -m playwright install chromium`
gives a second, self-contained browser that also needs the same libs.

## Running the lane as a service account on a server (deploying it)

The lane is a **spawned Python child**, so deploying it means running it as the
service user (e.g. `venary`), not as root. Four things bite, in order:

1. **Playwright browsers live in the wrong HOME.** Browsers install to
   `~/.cache/ms-playwright` of whoever ran `playwright install` (usually root),
   and a service user whose `HOME` is the app dir looks in
   `<app-dir>/.cache/ms-playwright` and fails with *Executable doesn't exist*.
   Do **not** `chmod` root's home. Install a second copy to a shared path and
   point at it with an env var:
   ```bash
   mkdir -p /opt/ms-playwright
   PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright python3 -m playwright install chromium
   chmod -R a+rX /opt/ms-playwright          # readable, never world-writable
   # then add PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright to the service env file
   ```
2. **Profile ownership.** The profile is credential material and must be owned by
   the service user: `chown -R <user>:<user>` + `chmod 700` the dir, `600` the
   `Default/Cookies` file. Verify with `sudo -u nobody test -r <cookies>` — it must
   FAIL. A copied profile keeps working (it is a real Chrome profile dir); tar it,
   transfer, extract, chown.
3. **Env-var delivery.** Config (profile dir, service id, browsers path) goes in
   the service's EnvironmentFile; restart the unit and confirm the **running
   process** sees them: `tr '\0' '\n' < /proc/$(systemctl show <svc> -p MainPID --value)/environ | grep -c <VAR>`.
4. **Test as the service user, not as root.** `su -s /bin/bash <user> -c '...'`.
   A root test passes while the service user fails, because only the service user
   has the wrong HOME and the unreadable profile.

Kill the stray-`/tmp` trap while you are here: a leftover `/tmp/<stdlib_name>.py`
shadows the stdlib for anything run with cwd `/tmp` (`SyntaxError` in
`inspect.py`/`dataclasses.py`). Run probes from a clean cwd.

## Multiple servers on one panel account (per-server service id)

A panel account can hold several services, and the **billing `SERVICE_ID` is not
the panel server id** — you need both. Bridge them per server:

- Resolution order, always fail-closed: explicit `serviceId` → stored mapping →
  single-service env default → **error**. Never silently fall back to another
  server's service id.
- Store the mapping in whatever per-server config the host already has; do not
  invent a new table. If the app already carries `panel` + `server_id` columns per
  server, only the **service id** is new information.
- The service id must travel **with each request** into the sidecar. A single
  long-lived child process serialises requests, so a service id captured once at
  startup is a cross-server mixing bug.

## Inherited methods bypass the per-request service id (console breaks)

When you subclass a panel client and override only `_request()` to inject a
per-request credential, **every inherited method that calls `_request` without
that credential will fail.** The concrete case: `PterodactylClient._openConsoleSocket()`
fetches its websocket token via `_request('GET', '/api/client/servers/<id>/websocket')`
with no service id — so an override that *requires* one throws, the token fetch
fails, and the console silently never loads while every REST route still works.

- Resolve the credential from a **fallback chain**, not just the request path:
explicit arg → id parsed from the request path → **the client's own `serverId`** →
env default → error. The `serverId` rung is the one that fixes inherited methods,
because those pass a path but no credential.
- Test the inherited path explicitly, not just your own routes: assert that a
`.../websocket` `_request` with no credential argument still resolves one.
- Verify on the deployed host by exercising the real module, not by reading it:
```js
const C = require('<app>/server/services/<your>-client.js');
const reqs = [];
const c = new C({ serverId: '<id>', db: {get: async () => ({value: '<svc>'})}, env: {},
  requestTransport: async (m, p, b, sid) => { reqs.push(sid); return {statusCode: 200, body: {}}; } });
await c._request('GET', '/api/client/servers/<id>/websocket');
console.log(reqs[0]);   // must print the service id, not undefined
```

A green REST suite does not cover this: the console is the only consumer of that
inherited path, so it fails alone and looks like a UI bug rather than a client bug.

## Never echo raw transport errors to the caller

Browser-automation exceptions embed the **full navigation URL**, which contains the
billing service id — and those strings routinely get forwarded into HTTP error
bodies. Reproduced case: a timeout error surfaced
`navigating to "https://<billing>/pterodactyl/<SERVICE_ID>/login-panel"`.

- Allowlist your **own** raised messages and collapse everything else to one fixed
  class string (`"<Panel> panel request failed"`). Do not `str(exception)[:N]`.
- Re-throw a sanitized error at the client boundary too, so no route can leak it
  by forwarding `err.message` into a response body.
- Prove the fix is non-inert: reproduce the leak against the **pre-fix**
  implementation and assert the message is scrubbed after. A redaction test that
  also passes on the buggy code proves nothing.

## Safety

- Login credentials for the visible `login` step are typed by the OWNER in the
  browser window — never pass a password through chat or a script.
- Read commands (status/services/server/stats/api/dump) are safe.
- **Console / power actions are writes — gate them behind an explicit flag**
  (this tool uses `--allow-write`) and never fire them without owner authority.
- The persistent profile is credential material: keep it 0700, never copy it off-box
  except to the host that will run the lane, and never into a repo.
- The session **expires**. Fail loudly with a distinct error rather than looking
  logged-out; document a re-login procedure.

## Reference implementation

`scripts/mint_panel.py` (workspace copy: `~/.hermes/cache/scratch/mint_panel.py`)
— subcommands `login|status|services|server|stats|api|dump|console`, exit codes
0 ok / 2 not-logged-in / 3 profile-missing / 5 refused.

`scripts/probe_schedule_limits.py <SERVICE_ID> <SERVER_ID>` — run before building
any schedule ladder. Empirically reports this panel build's `time_offset` unit and
bounds (accepts/rejects `-1`, `900`, `901`), reads the tasks back, and deletes its
own throwaway schedule. Use it instead of assuming units from another panel.
