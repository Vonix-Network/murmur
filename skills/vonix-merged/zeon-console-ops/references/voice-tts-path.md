# The voice path: transport, and where Time-To-First-Audio actually goes

## Measure TTFA in two numbers before changing anything

`/api/voice/speak` answers **chunked** and forwards provider bytes as they arrive. Both surfaces
already read the body with a reader, not `r.blob()`. So "the transport buffers the whole file"
is the wrong hypothesis, and assuming it wastes a session. Probe the route directly:

```python
T = time.monotonic()
resp = urlopen(Request(BASE + '/api/voice/speak', data=json.dumps({'text': text}).encode(),
                       headers={'Authorization': 'Bearer ' + TEV}))
# record: headers_ms, FIRST BYTE, LAST BYTE, byte count, chunk count, largest chunk
```

Measured on this deployment, three runs per length:

| text | first byte | full |
|---|---|---|
| 26 chars | 344 / 431 ms | 551 / 628 ms |
| 36 chars | 355 / 207 ms | 684 / 545 ms |
| 212 chars | 231 / 244 ms | 1878 / 1874 ms |
| 381 chars | 467 / 229 / 258 ms | 3477 / 3187 / 3283 ms |

**First byte is roughly CONSTANT (~200–450 ms) regardless of length; total is linear in length.**
Two consequences decide the whole design:

1. ~200–450 ms is provider round-trip. It is the floor. No transport, buffering or proxy change
   beats it, so do not promise sub-300 ms with a hosted provider — a local engine is the only
   way, and that is an owner decision, not an implementation detail.
2. Waiting for the whole reply costs the ENTIRE synthesis. A 381-char answer is ~3.2 s of audio,
   and that is the silence being reported.

A chunk count ≤ 2 with a large byte count is the one signal that the route really is buffering;
90 chunks for a 365 KB reply is proof that it is not.

## The real bottleneck: speech was invoked with the WHOLE reply, once, at the end

`beginSpeaking(text)` ran after the turn completed, was handed the complete answer, and the
queue had no notion of sentences — `grep` for incremental speech found nothing. So the operator
paid full generation latency **and** full synthesis latency before one sample.

The fix is three parts, and each is independently necessary:

- **A sentence splitter that holds an unfinished tail.** Emit only COMPLETE sentences: terminal
  punctuation followed by whitespace, or a blank line. Return the remainder so the next delta
  concatenates onto it — a sentence split across two stream deltas must be spoken once, whole.
  Keep the lookahead whitespace requirement or `3.5` splits a sentence.
- **Feed it from the streaming-text handler, not from turn completion.** This is the biggest win:
  the model's first sentence exists a few hundred ms into a turn, so reply generation drops out
  of TTFA entirely. Keep a `speechPending` buffer on the draft and let the splitter consume it.
- **One AudioContext per session, primed on the first gesture.** A context created at speak-time
  starts `suspended`, and resuming then costs a round-trip that clips the first word. Resume on
  `pointerdown`/`keydown`/`touchstart`. Decode with `decodeAudioData` and play through
  `createBufferSource` — no `<audio>` element to buffer, no MediaSource handshake, no URL
  lifecycle.

Measured in a real browser against this deployment, same 299-character reply:

```
BEFORE (one request, await full body)   2656 ms to first playable audio
AFTER  (sentence pipeline as it streams) 435 ms to first playable audio   -> 6.1x
```

435 ms is at the provider's own first-byte floor, so that is the ceiling of this approach.

### Pipe in both directions, but never duplicate the utterance

The stream now speaks every sentence, so the turn-completion path must stop speaking the whole
reply again or the answer is read twice. Guard it on the stream having been armed:

```js
var streamSpoke = ZeonVoice.isSpeaking();
orb.say('agent', text, streamSpoke ? { speak: false } : { speak: true });
if (streamSpoke) ZeonVoice.finishSpeechStream(text);   // flush a tail with no final stop
```

The `speak: true` fallback is still required — a replayed transcript, a failed stream or a
missing server engine must still produce audio. And a **failed or interrupted turn must drain
its queue** (`finishSpeechStream('')` in the failure path), or speech stays armed against a
draft that no longer exists.

## Auth: `/api/voice/speak` is bearer-only, and a cookie probe measures a 24-byte 401

A cookie-authenticated request returns `401 {"error":"unauthorized"}` — 24 bytes with
`content-type: application/json`. A pipeline harness that uses a bare `fetch` therefore
"measures" every stage at 3–16 ms and decodes a 24-byte error, which reads as "all pipelines are
identical and broken". Use the page's own transport (`ZeonHudTransport.fetch`, which attaches
`Authorization` from `localStorage['zeon_token']`) and seed the token before navigating.

**A tiny byte count from an audio route is an error body, not fast audio.** Assert
`content-type` starts with `audio/` and the byte count exceeds a few KB before timing anything.

## Legacy: the two synthesis paths (still relevant if the switch looks inert)

| | legacy path | native manager path |
|---|---|---|
| config source | `VoiceConfig::from_env()` — `ZEON_*` env vars only | `~/.zeon/voice-settings.json` via `ProviderManager` |
| request builder | `voice_engine::speak` hardcodes `text-to-speech/{voice}` | `voice_providers::elevenlabs::tts_request` selects `/stream` when `stream` is true |
| knows `stream`? | no | yes |

Trace route → config source → request builder when a switch "does nothing". The break is usually
a **consumer gap**, not a missing feature: settings persist, the adapter can honour the flag, and
nothing connects them. `response.header("content-type")` returns a lowercased header, so a
case-sensitive compare against `audio/mpeg` silently falls back.

Settings save nests an **inner** `settings` object, and a body omitting it is refused with
`missing field \`settings\`` — which reads like a malformed request rather than a nesting mistake:

```json
{"expected_revision": N, "settings": {
  "direction": "tts", "provider": "eleven_labs", "enabled": true,
  "model_id": "...", "voice_id": "...", "stream": true,
  "settings": {"stability": null, "similarity_boost": null, "style": null,
               "speaker_boost": null, "speed": null},
  "credential": {"env": "ELEVENLABS_API_KEY"}}}
```

`expected_revision` must match the reported `revision`; read, save, re-read (it increments).
`stream: true` is also the serde default, so "on" can be the resting state and a real bug can
hide behind it — prove **off** persists too, then restore.
