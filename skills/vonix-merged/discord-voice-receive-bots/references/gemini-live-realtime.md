# Native speech-to-speech (Gemini Live) — verified wire contract

Depth for when a cascade (STT → text LLM → TTS) is a candidate for replacement by a
single bidirectional audio model. Everything here was confirmed against live protocol
traffic, not read off a doc page.

## First: is this even your bug?

A realtime migration is **orthogonal** to capture defects. It replaces the provider
stages; it does not touch SSRC→user mapping, endpointing, queue eviction, or the
Discord media driver. If the complaint is "it doesn't hear me sometimes", migrating
providers will preserve that bug and add a rewrite on top of it. Fix the capture
endpoint first, then migrate — the endpoint fix survives the migration either way.

What a realtime backend genuinely buys:

- Continuous input during playback and true barge-in (no turn boundary to wait for).
- Server-side VAD, so endpointing stops being local heuristics.
- One connection and one round trip for tool-free turns instead of three provider hops.

What it does not buy: driver drop recovery, speaker attribution, queue fairness, or
playback interruption policy. Those stay yours.

## Endpoint and model

```
wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key=<key>
```

- A plain HTTP `curl -H 'Connection: Upgrade'` against this returns **404** and proves
  nothing — the websocket path is not a REST endpoint. Do not conclude the route is
  unavailable from an HTTP status. Use a real websocket client.
- Enumerate capability from the REST side instead: `GET /v1beta/models/<id>` returns
  `supportedGenerationMethods`; a model listing `bidiGenerateContent` is the Live one.
  A model that returns `400` (not `404`) on a REST `generateContent` call exists but
  is not REST-callable — that is a hint to check its declared methods, not an error.
- Verify the exact id live before pinning it. Sibling names that look plausible
  (`gemini-3-flash-live`, `gemini-live-2.5-flash`) can 404 while a differently-numbered
  id works, so a working neighbour does not prove the family.

## Wire format traps

- **JSON arrives in BINARY websocket frames, not text frames.** Parsing only text
  frames yields nothing, and treating raw binary as audio inflates a byte count with
  JSON — which reads as "audio produced" when no audio exists. Parse every frame as
  JSON first, then look for `inlineData`.
- Send `setup` first and **await `setupComplete`** before any content. Setup carries
  the model, `response_modalities: ["AUDIO"]`, the voice choice, and any system
  instruction.
- Audio comes back base64 in `serverContent.modelTurn.parts[].inlineData.data`, as
  **raw 24 kHz mono signed-16 little-endian PCM** — no container, no header. Wrap it
  yourself if you need a file, and resample to Discord's 48 kHz before playback.
- Turn end is `serverContent.turnComplete == true`. Do not rely on a socket close.

## Prove it with audio, not with an exit code

A session that connects and closes cleanly proves almost nothing. Assert the render:

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 out.wav
ffmpeg -hide_banner -i out.wav -af volumedetect -f null /dev/null
```

Require a plausible duration AND a non-silent mean/max volume. A 44-byte WAV is a
zero-length render; a duration of zero with a clean exit is a parser bug, not a route
failure. This is the same class of error as accepting a model banner as proof a model
answered.

## Voice selection

Prebuilt voices are named in `setup.generation_config.speech_config.voice_config.prebuilt_voice_config.voice_name`.
Existing-voice metadata from other providers does not carry over — a voice id from
ElevenLabs is dead config after migration, so audit candidates on the target backend.
Render the SAME sentence in each candidate, check duration and level, and send the
files to the owner: a voice is chosen by ear, and asking them to choose from
adjectives is a worse experience. "Professional" as a catalogue category is not a
gender, so a voice that reads wrong despite a sensible-looking config is often just
mislabelled — check what the id actually resolves to before debugging the pipeline.

## Port checklist for a Discord bot

1. Keep songbird (or equivalent) doing Opus→PCM and per-SSRC demux; the realtime model
   replaces only the provider calls, not the Discord media layer.
2. One session per room, with speaker-labelled text turns, or one per active speaker if
   the provider's own STT is bidi and you want per-speaker VAD. Bound the count.
3. Stream model audio through ONE Discord player. Barge-in requires clearing local
   playback, which is a separate decision from receiving input.
4. Bridge tool calls through the bot's existing authorization and dispatch, returning
   results by call id — do not give the realtime model its own credentials or scope.
5. Keep the cascade selectable behind a config switch, and make an unimplemented
   backend fail LOUDLY at startup rather than silently falling back — a silent fallback
   hides a misconfiguration behind working audio.
