# Speech engines, TTS providers and voice latency

Provider facts and client-side defects for the console's speech path. Read this
when voice is slow, silent, or "randomly switches voice".

## Measure the pipeline before optimising any of it

Time each stage separately against the live route; the intuitive culprit is often
innocent.

```text
transcribe          0.32 s
model turn          1.05 s   (539 chars, 126 output tokens)
TTS of that reply   4.78 s   ← this is the delay the user feels
```

Then time the TTS on **one sentence** of the same reply (2.1 s) versus the whole
text (4.8 s): synthesis cost scales with input length, so speaking sentence by
sentence starts audio roughly twice as fast. Report the numbers, not "it feels slow".

If the reply itself is the bottleneck rather than the speech, the fix is streaming
the model output — but a tool-calling loop is not incremental, so be honest that
chunk-after-completion changes the wire format, not the latency.

## Groq: the defaults are moving targets

Verify against `/v1/models` with the real key before trusting any model name. On the
live account:

| Direction | Model | Constraint |
|---|---|---|
| transcription | `whisper-large-v3` (or `-turbo`) | generous: ~7200 audio-seconds/**day**, 2000 requests |
| speech | `canopylabs/orpheus-v1-english` | narrow: ~3600 **tokens/day** on the free tier |

- **`playai-tts` is decommissioned.** It returns a 400 on every request with the
  message naming the deprecation, so a default pointing at it is a guaranteed
  silence. Do not assume a model name you read in older docs still exists.
- **Orpheus accepts only `response_format: wav`.** mp3 is rejected outright, so the
  format must follow the engine rather than being hard-coded:
  `speech_format()` on the config returns `wav` for Groq and `mp3` elsewhere.
- **Voices are a closed set**: `autumn`, `diana`, `hannah`, `austin`, `daniel`,
  `troy`. An unknown voice is a 400, which is why the console offers a **dropdown
  fed by the server**, not a free-text field — a text field is a trap that fails on
  save.
- The 3600 tokens/day ceiling is exhausted quickly by voice use and returns HTTP
  429 with `rate_limit_exceeded`. Pin the model and the format with tests, because
  a retired default cannot come back quietly otherwise.

Expose `available_voices()` from the config and include it in the status body, so
the UI's list and the engine's accepted set cannot drift.

## A silent fallback makes failure and success indistinguishable

```js
} catch (e) {
  speakWithBrowser(text);   // quota error on this reply, fine on the next
}
```

This is what "it randomly switched from Groq TTS" means to a user: one reply 429s and
falls back to the operating system voice, the next succeeds, and the two are
indistinguishable from the listener's side. Attach the response to the thrown error,
parse the body's machine-readable `code`, and **announce the specific cause** in the
conversation ("server speech unavailable: the speech provider daily quota is used
up") before falling back. A `title` tooltip is not an announcement — it is invisible
on a phone.

Keep the fallback, lose the silence.

## Timing bug: never gate on your own request latency

The client refused short utterances with a `MIN_SPEECH_MS` guard meant to reject a
tap. On the server path it timed the **round trip**, so a fast provider (well under
the threshold) had every genuine sentence classified as "too short" and discarded —
the words arrived and were thrown away with no message.

- Carry the **spoken duration** from the recorder's commit to the transcription, not
  the elapsed request time. The recorder's `onstop` posts asynchronously, so the
  value has to outlive the frame (a module-level field set before `stop()`).
- A guard on user *input* measures the input; latency belongs to a different budget
  with its own timeout.

## Every entry point into a turn must do what the primary one does

Voice called `orb.onSend` directly, which skips the user bubble that the composer's
`send()` paints before calling `onSend`. The model received the sentence and the
conversation showed nothing — reading exactly like transcription failure.

Fix the seam, not the symptom: echo the recognised text into the transcript *before*
submitting, so the words are visible even if the model is unreachable.

## Push-to-talk is the binding people expect

A microphone key means hold-to-record. Bind `keydown` to start listening and
`keyup` to commit, ignore `event.repeat`, and bail out when the target is an
`input`/`textarea`/`select`/contentEditable so Space still types a space. Do not
substitute a handled-on-press action (e.g. "speak the last reply") for the key the
UI advertises — the mismatch reads as a dead feature.

## Local hosted STT

A stdlib HTTP server around `faster_whisper` is enough to satisfy "one model for all
users" without a third-party key:

- `POST /v1/audio/transcriptions` (multipart `file`, optional `model`/`language`) →
  `{"text": "..."}`; `GET /health` → `{ready, model, requests}` so readiness is
  observable while the model warms.
- Override `log_message(self, format, *args)` — the base-class signature, `# noqa: A002`.
- Prove it with synthesised speech, not a fixture: `espeak -w x.wav "..."` then
  `ffmpeg -i x.wav x.webm`, and check the transcript contains the words. `tiny.en`
  misspells occasionally; that is the model, not the plumbing, and it must be stated
  rather than presented as accurate.
- Point the deployment at it with `ZEON_VOICE_ENGINE=hosted` + `ZEON_STT_URL`.
