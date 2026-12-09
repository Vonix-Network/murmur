# Browser driver protocol quirks (Chrome CDP, Firefox BiDi)

## Chrome 156+ (CDP)

- `--remote-debugging-pipe` requires the JOINED `--user-data-dir=<path>` form. The split
  `--user-data-dir <path>` form makes Chrome refuse debugging: *"DevTools remote debugging
  requires a non-default data directory."*
- Pipe frames are NUL-delimited JSON, not newline-delimited. A `\n`-joined probe produces
  no reply; `{"id":1,...}\0` does.
- Launch pattern that works: `/bin/sh -c 'exec 3<&0 4>&1; exec "$@"'` with the debugger
  args on fd 3/4, then write NUL-terminated commands to fd 3 and read fd 4.
- `--headless=new --window-size=1600,950` does NOT set the layout viewport — headless
  still lays out at 780px unless `Emulation.setDeviceMetricsOverride` runs before
  `Page.navigate` (an 1180px media query then hides the very sidebar you are probing).
- Self-signed targets: send `Security.setIgnoreCertificateErrors {ignore:true}` after
  connect; CLI flags alone (`--ignore-certificate-errors --test-type`) are not enough for
  the CDP-driven session.
- On launch failure, keep Chrome stderr and inspect it before repeating the attach attempt. If `SingletonSocket` is too long on Linux, shorten the path without moving data to shared `/tmp`. In an existing `bwrap` launcher, create the owned scratch subdirectory and use `--bind "$scratch/tmp" /tmp --setenv TMPDIR /tmp`; set the launcher to preserve that value rather than replacing it with the long host path. Without a mount namespace, create `run_dir/tmp`, `os.chdir(run_dir)`, and set `os.environ['TMPDIR'] = f'/proc/{os.getpid()}/cwd/tmp'` before importing/starting the driver. Keep that launcher and cwd stable until Chrome exits. Prove recovery with CDP attach and a real page capture.
- For an isolated loopback capture using Chrome host-resolver rules, exclude the exact address in the navigation URL before the catch-all mapping (e.g. `--host-resolver-rules=EXCLUDE 127.0.0.1, EXCLUDE localhost, MAP * ~NOTFOUND`). Otherwise a working local server can render `ERR_NAME_NOT_RESOLVED` in the capture.

## Firefox 136+ (WebDriver BiDi)

- No CDP transport exists anymore; `--remote-debugging-port=<n>` starts BiDi, connected at
  `ws://127.0.0.1:<n>/session`. Add `-profile <dir>` with
  `user_pref("remote.active-protocols", 2)` and `remote.allow.origins="*"` for probes.
- Commands: `session.new` `{capabilities:{}}` → session id; `browsingContext.getTree` →
  `result.contexts[0].context`; `browsingContext.navigate` `{url, wait:"complete"}`;
  `script.evaluate` `{expression, target:{context}, awaitPromise:true,
  resultOwnership:"root"}`; `browsingContext.captureScreenshot`.
- `network.addIntercept` is silently ineffective unless `phases` is `["beforeRequestSent"]`
  with a non-empty, valid `urlPatterns` (e.g. `[{type:"string",pattern:"*"}]`).
- Firefox emits NO document-level network events, so HTTP status and redirect chains are
  unavailable from the wire. Read them from the page instead: Navigation Timing
  `performance.getEntriesByType('navigation')[0].responseStatus` (filter `> 0`) and
  `redirectCount`. Report the honest limitation rather than a fabricated chain.
- Blocking BiDi clients: read timeouts surface as `Error::Io` with `WouldBlock`/`TimedOut`
  (never a `Error::Timeout` arm in tungstenite 0.26); set the socket deadline on the
  underlying stream (`socket.get_mut().get_ref().set_read_timeout(...)`) and map that
  error to your own timeout type.
- Refusals are command-level: navigating to a blocked URL errors in `navigate` with the
  browser's own message (no `ERR_` code). Accept `ERR_` or "refused" in assertions.

## Kill discipline when probing browsers

- When a cleanup command is blocked by an approval gate, do not retry it and do not route around it with an alternate kill pattern. Record the leftover processes as harmless-but-open in the report and let the owner approve later.
- Kill only browser processes you started, by exact PID recorded at launch. A `pkill -f` whose own command line contains the pattern kills the shell running it.

Never `pkill -f <pattern>` while your own command line contains that pattern — the shell
kills itself (`exit -15`). Kill by exact process name or PID: `pkill -x google-chrome`,
`pgrep -x firefox` → `kill <pid>`.
