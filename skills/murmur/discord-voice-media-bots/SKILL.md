---
name: discord-voice-media-bots
description: Use when streaming audio/video into Discord voice.
license: MIT
author: Hermes Agent
version: 1.0.0
category: social-media
---

<!-- provenance: hermes-oro:social-media/discord-voice-media-bots sha256:562b692687399cbd; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Discord voice & media bots

## When to Use

Load this when the user wants a bot or workflow to put **audio or video into
a Discord voice channel or stage** — music bots, radio, a "movie DJ", watch
parties, or "screenshare a site into our voice chat". Also load it when the
request is one Discord cannot satisfy: the platform facts are here so you can
say so once and redirect, instead of building toward a wall. Includes the ToS
line around unlicensed content and user-account automation.

Building a bot (or a workflow) that puts audio or video into a Discord voice
channel or stage. Covers the hard platform facts, a verified audio pipeline,
and the line between "movie night bot" and "piracy relay".

## The two hard platform facts (state these before building anything)

1. **Discord bots cannot send VIDEO into a voice channel.** There is no bot
   video API. A bot can stream *audio* into a channel/stage; it can never
   push a picture that other members see in the voice UI. Anyone promising a
   bot that "plays the movie for everyone to watch" in a voice channel is
   wrong about the platform.
2. **Video only happens via a human client's Go Live / screen share.** That
   requires a logged-in Discord **user** client on the same display as the
   content. Scripting a user-account client to auto-Go-Live is a ToS
   violation and gets the account (and the server) actioned — never build it.

So the only shapes that exist:

| Shape | Picture? | Sound? | Buildable by a bot |
|---|---|---|---|
| Bot audio-only in voice/stage | no | yes | yes |
| Human Go Live / window share | yes | yes | no (human clicks) |
| Bot announces + human Go Live | yes | yes | hybrid — bot picks/announces |
| External sync page (watch-party web app) | yes | yes | yes, outside Discord |

For "watch a film together", the honest answer is **bot picks + announces,
human starts Go Live**, or an external sync page. Say this up front — it saves
several rounds of the user asking for something the platform doesn't do.

## Audio pipeline (verified working on Node 26 / Linux)

Deps:

```bash
npm install discord.js @discordjs/voice libsodium-wrappers prism-media ffmpeg-static
```

- **Do NOT install `@discordjs/opus`** — it has no prebuilt binary for recent
  Node (26+) and its postinstall failure **rolls back the entire npm install**,
  leaving you with an empty `node_modules` and a misleading "missing module"
  error for every package. Install `libsodium-wrappers` + `opusscript` (pure
  WASM, no native compile) instead.
- `@discordjs/voice` needs an opus encoder. Check `ldconfig -p | grep libopus`
  and `node -e "require('node:opus')"` first; if neither exists, `opusscript`
  is the reliable fallback.
- Verify the encoder with a **correctly-sized** frame before blaming the lib:
  20 ms @ 48 kHz stereo = `960 samples × 2ch × 2 bytes = 3840` bytes. Encoding
  `Buffer.alloc(3840)` with `encode(pcm, 960)` returns 3 bytes for silence and
  that IS success. Passing the wrong length throws `Cannot convert "undefined"
  to int` — that is your argument shape, not a broken library.
- Probing a package's presence with `require('pkg/package.json')` gives false
  "MISSING" results when the package has an `exports` map. Use
  `require.resolve('pkg')` in a try/catch instead, or just `ls node_modules/`.

Stream a file or URL through ffmpeg into the voice connection:

```js
spawn(FFMPEG, ['-re','-i', input, '-vn','-acodec','libopus','-f','ogg',
               '-ar','48000','-ac','2','-b:a','128k','pipe:1'])
// then createAudioResource(proc.stdout, { inputType: StreamType.OggOpus })
```

- `-re` is mandatory — without it ffmpeg decodes as fast as it can and the
  stream races ahead / dies instantly.
- Encoding to **OggOpus** and declaring `StreamType.OggOpus` avoids re-encoding
  inside discord.js.
- `joinVoiceChannel({ selfDeaf: true })` then `await entersState(conn, VoiceConnectionStatus.Ready, 30_000)`
  before playing anything; subscribe the player to the connection.
- Test the pipeline with a generated tone before wiring any real content:
  `ffmpeg -f lavfi -i "sine=frequency=440:duration=12" -c:a libopus -b:a 128k out.ogg`
  then join a stage and play it. "PLAYING" in the log + an actual listener
  confirms the chain; a green log line alone does not.
- A test script must live **inside the project dir**. Running it from `/tmp`
  fails with `Cannot find module 'ffmpeg-static'` because resolution walks up
  from the script location, not the cwd.

### Bot permissions

Voice needs `Connect` + `Speak` in the target channel. Check the bot's guild
permissions via the REST API (`/users/@me/guilds` → `permissions` bitfield)
before assuming you need to reconfigure anything — Administrator covers it.
Also enumerate channels with `type` 2 (voice) and 13 (stage) to find the right
target; stages are type 13.

Reading a bot token out of `~/.hermes/.env` for a probe is fine, but **never
print it**. Load it into a variable in-process and only print derived facts.

## The source question — resolve it before writing code

A "movie DJ" that fetches from an embed-aggregator site (the kind that
indexes current theatrical releases and embeds third-party players) is a
piracy relay: the bot resolves a stream token and rebroadcasts unlicensed
content to a live audience. The **server owner** carries the consequence —
DMCA, guild action — and it lands on their whole domain/brand, not just the
guild. Do the pipeline work; refuse the source. Offer the legal equivalents
in the same message (user's own files, a service they subscribe to,
public-domain films, an external watch-party page) so the refusal comes with
a path forward rather than a dead end.

A user-account bot is not an alternative route. Automating a human Discord
account (self-bot) to share or relay is the same ToS violation as automating
Go Live, and risks the account and the guild.

Legal 1080p sources that make a good demo/test: public-domain features
(Night of the Living Dead, Nosferatu, Plan 9, Charade) and Blender open movies.

When the user restates the same request after a refusal, they are not asking
for clarification — re-offering the same three options again is the loop.
State the refusal once, plainly, with the reason; then ask ONE decision
question and stop.

## Quick reference

- Stage channel type = 13, voice = 2 (`GET /guilds/{id}/channels`).
- Slash commands: register per-guild with `PUT /applications/{app}/guilds/{guild}/commands`
  for instant availability; global commands take up to an hour.
- `AudioPlayerStatus.Idle` fires at end of track — use it to pull the next
  queue item, and clear the "now playing" pointer there.
- `/moviedj play <url|path>` streaming a local path is the fully-legal,
  fully-automated shape: content the user owns, bot-driven queue/skip.
- Rough selection brain for a DJ: TMDB `/discover/movie` sorted by
  `popularity.desc` with `vote_count.gte` + `vote_average.gte` filters, then a
  popularity-weighted random draw, with a played-history file to avoid
  repeats. `/movie/{id}/watch/providers` gives region-specific legit streaming
  links to post alongside the pick. Requires a free TMDB API key.

## Related

- `discord-voice-receive-bots` skill — the opposite direction: a Python bot
  that LISTENS to a voice channel (discord-ext-voice-recv, opus decode, VAD,
  per-speaker filtering, feeding received audio to Whisper). Load that one for
  STT/wake-word work; this one is audio-out only.
- `references/wsl-headless-display.md` — running Chromium on a virtual display
  and capturing it when you have neither root nor a window manager.
- `computer-use` skill — driving a real desktop/GUI when you need the user's
  own client (e.g. the Go Live click).
