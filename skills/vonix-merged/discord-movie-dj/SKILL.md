---
name: discord-movie-dj
description: Build Discord watch-party movie-DJ voice bots.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:discord-movie-dj sha256:0911e8a69650553a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Discord Movie DJ / Watch Party

## Hard platform limits (settle these BEFORE building)

- **Bots cannot send video into a Discord voice/stage channel.** There is no API. `@discordjs/voice` is audio-only, full stop. Anyone promising "bot plays the movie" is wrong.
- **Video in a stage only happens via Go Live / screen share from a real logged-in Discord client.** Bots cannot start a Go Live.
- **Automating a Discord *user* account to Go Live violates Discord ToS** and risks a ban that takes the whole guild. Never build this, even when the user pushes.
- Therefore every legitimate design is one of:
  1. **Audio-only in stage** (bot streams audio; users see no picture)
  2. **Human clicks Go Live** on a window/screen that Hermes prepared (the workable path)
  3. **Sync-page / external player** — no Discord video needed at all

## Source policy (non-negotiable)

Aggregator sites (cinejoy.pk, 123movies-likes, etc.) host nothing — they embed outbound players for in-theatre/fresh releases. Relaying one into a stage is unlicensed public performance and the *server owner* carries the liability. Refuse the source, offer the pipeline against a legitimate one (public-domain film, user-owned file, subscribed service). Say this plainly and early; do not build it and stay quiet.

Public-domain sources that work well: archive.org `embed/<identifier>`. Verify the item is still live — many get taken down ("This item is no longer available"). Search via `https://archive.org/advancedsearch.php?q=title:(%22...%22)+AND+mediatype:movies&fl[]=identifier&output=json`. Verified live: `HisGirlFriday1940_201309` (~37k downloads).

## The WSLg share path (WSL host, no root)

Chain: **Chromium fullscreen on WSLg `:0` → window appears on the Windows desktop → user shares that window in the Discord desktop app (Go Live)**.

### 1. Chromium without root
Playwright/Chromium fails with `libnspr4.so / libnss3.so / libasound.so.2 not found` on minimal WSL. Install nothing; extract locally:
```bash
mkdir -p ~/moviedj-libs/{debs,root} && cd ~/moviedj-libs/debs
apt-get download libnspr4 libnss3 libasound2t64     # works WITHOUT root
for f in *.deb; do dpkg-deb -x "$f" ../root/; done
export LD_LIBRARY_PATH=$HOME/moviedj-libs/root/usr/lib/x86_64-linux-gnu
```
Note `libasound2t64` (not `libasound2`) on Ubuntu 26.04/resolute. Chromium binary: `~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome` (alternate: `~/.hermes/tools/chromium-*/`).

### 2. Launch kiosk fullscreen
```bash
export DISPLAY=:0 XDG_RUNTIME_DIR=/mnt/wslg/runtime-dir
"$CHROME" --no-sandbox --disable-gpu --kiosk --start-fullscreen \
  --autoplay-policy=no-user-gesture-required --window-size=1920x1080 \
  --user-data-dir=$PROFILE --no-first-run --no-default-browser-check "$URL"
```

### 3. CRITICAL pitfall: x11grab of `:0` returns a BLACK frame
There is no X window manager in WSLg, so Chromium's window is not composited into the root drawable. `ffmpeg -f x11grab -i :0` captures black **even though the window is visibly on the user's desktop**. Do not conclude the launch failed — ask the user to confirm the window is visible.

- **To capture a frame for verification, use headless instead** (reads the page surface, no WM needed):
  `chrome --headless=new --no-sandbox --disable-gpu --virtual-time-budget=12000 --screenshot=out.png --window-size=1920,1080 <url>`
- **For the actual watch party, capture is unnecessary** — Discord's Go Live captures the *window surface* directly, so the WM gap does not matter.
- `xvfb`, `x11vnc`, `openbox`, `xdotool`, `x11-utils` are NOT in minimal WSL repos. Don't plan around them.

### 4. Audio
WSLg provides PulseServer at `/mnt/wslg/PulseServer`. Bot audio does NOT need it (`@discordjs/voice` + libopus handles it); browser audio for the share comes through the user's Windows audio, not the Linux side.

## Audio-only bot: verified working recipe (Node 26)

- `@discordjs/voice` + `discord.js` + `libsodium-wrappers` + `ffmpeg-static` + `prism-media`. **Do NOT install `@discordjs/opus`** — no Node 26 prebuild, and its failure rolls back the ENTIRE npm install (leaving node_modules nearly empty, which looks like every module is missing). Use `opusscript` (pure WASM) if a binding is needed.
- opusscript encode signature is `encode(buffer, frameSize)` where frameSize = samples-per-channel (960 for 20ms @48k). Calling `encode(buf)` alone throws `Cannot convert "undefined" to int` — that is a harness bug, not a library failure.
- Pipe audio via ffmpeg OggOpus:
  `ffmpeg -re -i <src> -vn -acodec libopus -f ogg -ar 48000 -ac 2 -b:a 128k pipe:1` → `createAudioResource(stdout, {inputType: StreamType.OggOpus})`. `-re` is mandatory for realtime pacing.
- Test with `-f lavfi -i sine=frequency=440:duration=12` — proves the whole pipe.
- Verify a join by checking `connection.state.status === 'ready'`, then `AudioPlayerStatus.Playing`, then a clean `Idle`.
- **Scripts must live in the project dir**, not `/tmp` — a `/tmp` script cannot resolve `node_modules` (MODULE_NOT_FOUND on ffmpeg-static).

## Verification pattern that works

1. Bot online + slash command registered (log line).
2. Join voice, `PLAYING` event, clean `Idle` — proves audio.
3. `--headless=new` screenshot of the actual film page, read back with vision — proves content renders (not a black player, not an error page).
4. State explicitly what is NOT built (bot cannot do video) rather than implying otherwise.
