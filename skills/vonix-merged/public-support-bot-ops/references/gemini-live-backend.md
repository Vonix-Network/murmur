# Gemini Live voice backend (Nyx)

Proven route, protocol traps, and the flip procedure. Verified 2026-11-21 against the
live API (`gemini-3.8-live`, voice `Leda`).

## Protocol traps that cost real time

- **JSON arrives in BINARY websocket frames, not text.** Parsing binary as raw audio
  produces ZERO audio but a large byte count that looks like success. Parse every
  binary frame as UTF-8 JSON first; audio is base64 inside
  `serverContent.modelTurn.parts[].inlineData.data`.
- **`setup` must be sent first and `setupComplete` awaited** before any content. A
  client that starts sending audio into an unconfirmed session gets silence and blames
  its own audio path.
- **The model id needs the `models/` prefix** in `setup`; a bare id is rejected. Do
  not double-prefix.
- **Output is raw 24 kHz mono s16le.** Discord wants 48 kHz: exactly 2x. Upsampled
  sample count equals raw byte count - if you get half, playback runs at half speed.
- A `curl` websocket handshake returns 404 and proves nothing. Probe with a real
  websocket client.

## Verified cost/behaviour

- Text turn to audio: ~5 s wall for a sentence or two, 79k-186k bytes of PCM.
- `supportedGenerationMethods: ["countTokens", "bidiGenerateContent"]` on
  `gemini-3.8-live`; the key `GOOGLE_AI_STUDIO_API_KEY` has access.
- Female presets rendered to WAV for audition: Aoede, Kore, Leda, Zephyr, Callirrhoe,
  Autonoe.

## Architecture choice: transcribe locally for attribution

One Live session cannot say which of six speakers asked what. Keep local STT for
ATTRIBUTION (speaker-labelled turns), then send the whole batch to one Live session
per round. That preserves group attribution and one conversation history. Per-speaker
Live sessions multiply cost and fragment memory.

The Live path makes **zero `/chat` calls** - it generates and speaks natively. This is
why cascading SSE work on `/chat` is wasted effort once Live is the active backend.

## Flipping to Live (an effect - needs owner authority)

`voice.backend` is the kill-switch: cascade is the default, both paths are always
compiled in, and rollback is a restart rather than a rebuild.

```yaml
voice:
  backend: live            # cascade (default) | live
  live:
    endpoint: wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent
    model: gemini-3.8-live
    voice: Leda            # owner's pick
    key_env: GOOGLE_AI_STUDIO_API_KEY
```

Because `deny_unknown_fields` is set on the voice block, write `backend` and a `live:`
sub-block explicitly - omitting them is safe (defaults apply), misspelling them is not.

### Apply the flip with a validating script, not `sed`

Write the change as a small script that **parses the result and asserts every expected value
before writing**, then backs up and writes once. A config that half-applies or writes an
unparseable block takes voice down, and the failure surfaces as a service that will not
start rather than as a bad edit.

Minimum assertions before the write: the target key equals its intended value; every key
you are NOT changing still parses to its old value (channels, `pool_interval_s`, enable
flags, speaker caps); and any sub-block's fields match. Refuse rather than write when
the anchor line cannot be found — a config with an unexpected shape is a reason to look,
not to guess.

Put `backend` and the whole `live:` block in a single edit, because each restart drops voice
and re-announces.

Restoring a pre-image is the rollback of LAST resort: a backup captured before an unrelated
later change reverts that change too. Re-apply any post-backup edits immediately, and prefer
changing the single key (`backend: cascade`) over restoring a whole file when that is enough.

## Playback: one track per TURN, never per chunk

The costliest defect in this backend was not in the protocol at all. Live streams a turn as
many `serverContent` audio frames (~30 for a 12-second reply). Queueing each frame as its
own playback track, with no wait between calls, makes the mixer play all of them
**simultaneously** — the user hears screaming distortion, no error is raised, and the
round still reports `failures=0` with a healthy byte count.

The cascade path never hit this because it awaits `wait_idle()` between pieces. A Live round
had no such wait, and `preallocated_tracks: 1` plus `use_softclip: true` turns the pile-up
into compressed noise rather than a failure.

Fix: accumulate the turn into ONE buffer and enqueue exactly once, after the receive loop.
A Live turn is one utterance — nothing to interleave, and a single track cannot overlap
itself.

Measured triage, run before touching any format code: the provider PCM was clean
(peak 25840, RMS 3729 = -18.7 dBFS, 0% clipped, zcr 0.148) and the 24k->48k conversion was
arithmetically correct. Summing that same audio into 30 concurrent chunks raised RMS to
15692 — a ~12.5 dB jump. That single comparison identified the mechanism; reading the
resampler could not have, because there was no format defect.

Trade made deliberately: buffering the whole turn delays the first word until generation
finishes. Sequencing chunks as they arrive would need a player that queues while playing
without mixing; state the latency cost openly rather than shipping it silently.

## Provenance check: is the backend actually running?

`voice.backend` is read once at worker start. Editing the config and restarting only the
gateway leaves the worker answering with the previous backend, and the rounds still log the
cascade's fields (`chat_calls=1`, `round complete`) instead of `live round complete`. When a
backend flip "does nothing", check the worker's `ActiveEnterTimestamp` against the config
file mtime before debugging the client.

## Prove a build before claiming it works

Unit tests only prove the shapes you BELIEVE the API sends. Run the integration test
with credentials, or you have not tested the transport:

```bash
NYX_LIVE_IT=1 GOOGLE_AI_STUDIO_API_KEY=<from /etc/nyx.env> \
  NYX_LIVE_MODEL=gemini-3.8-live NYX_LIVE_VOICE=Leda \
  cargo test -p nyx-voice --test live_api -- --nocapture
```

Expect two passes and byte counts printed. The gate asserts the round path produces
one 48 kHz sample per raw byte; my first version asserted the comparison backwards and
the test caught it.
