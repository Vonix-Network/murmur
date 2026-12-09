# Running a browser on a headless/virtual display (WSL, no root)

Goal: get Chromium rendering a page fullscreen on a virtual display and
capture the pixels — the browser half of a "screenshare a web player" setup.
Verified on Ubuntu 26.04 under WSL2 with WSLg.

## Where the display lives

- WSLg provides a real X display (`:0`) and a Wayland socket, both under
  `/mnt/wslg/`. Env: `DISPLAY=:0`, `XDG_RUNTIME_DIR=/mnt/wslg/runtime-dir`.
- **A WSLg window appears on the Windows desktop.** Launching kiosk Chromium
  pops a real window over the user's screen — warn them, or they will report
  it as a bug. Useful side effect: that window is shareable by the Windows
  Discord app (the only legal route to Go Live).
- There is **no window manager** in WSLg by default. A kiosk window is not
  composited into the root window, so `ffmpeg -f x11grab -i :0` captures a
  **blank screen with only a cursor**. Do not conclude capture is broken —
  the content is simply unmapped.

## Chromium without root

Playwright/Hermes chromium fails to start on a minimal WSL image with:
`error while loading shared libraries: libnspr4.so`. Verify with
`ldd <chrome> | grep 'not found'`.

Fixes, in order of preference:

1. **Extract the .debs locally — no sudo needed.** `apt-get download` works
   without root:
   ```bash
   mkdir -p ~/libs/debs ~/libs/root && cd ~/libs/debs
   apt-get download libnspr4 libnss3 libasound2t64
   for f in *.deb; do dpkg-deb -x "$f" ~/libs/root/; done
   export LD_LIBRARY_PATH=$HOME/libs/root/usr/lib/x86_64-linux-gnu
   ```
   `ldd` should then report no missing libs and Chromium starts. This is
   faster and less invasive than interrupting the user for a sudo password.
2. `sudo apt install libnspr4 libnss3 libasound2t64` if the user is present
   and willing. `sudo -v` caches for ~15 minutes only — if the user says they
   ran it, re-check with `sudo -n true` before relying on it.

`dbus` errors about UPower/NetworkManager on stderr are noise; Chromium still
renders. Confirm success by checking the artifact, not the log:
`file /tmp/out.png` should say `PNG image data, WxH`.

## Capture

`--headless=new --screenshot=out.png --window-size=1920,1080 <url>` renders the
page and writes a real PNG of the content. This is the reliable path when
there is no WM. Verify the pixels — open the PNG and confirm the expected
content is visible; do not trust "N bytes written" alone.

For the live/windowed case (`--kiosk` on `:0`), read back the actual composited
output instead of grabbing the root window: `Page.captureScreenshot` or
`Page.startScreencast` over CDP (launch with `--remote-debugging-port`) gives
the page surface regardless of WM/compositing state.

## Gotchas

- `x11-utils`, `openbox`, `xdotool`, `x11vnc` are commonly **absent from
  minimal WSL apt sources** — don't plan a workflow around them. Check
  `apt-get install -s -y <pkg>` first; it reveals "no installation candidate"
  without changing the system.
- Chromium is heavy on a small container. Kill stray instances with
  `pkill -f <user-data-dir>` and give each run its own `--user-data-dir` so
  probes don't collide with a real session.
- Capturing a PNG and then reading it back with the vision tool is the
  cheapest way to prove the display pipeline works end to end.
- The Hermes terminal tool rejects shell-level backgrounding (`&`) and
  wrappers (`nohup`/`setsid`) in foreground commands. Launch long-lived
  processes with `terminal(background=true)` and health-check them in a
  separate call.
