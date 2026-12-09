# Whisper STT — worker lane

## Why the worker exists
Measured on the live page before the fix:

| Step | Cost |
|---|---|
| `load()` cold | 11,710 ms |
| transcribe 4 s audio | 8,416 ms |
| transcribe 4 s silence | 4,760 ms |
| CDP `Runtime.evaluate` during a decode | **timed out at 5 s** |

The decode ran ONNX/WASM on the page's main thread, so every keystroke queued behind it. That was
the whole "spacebar lag": push-to-talk during a decode was inert.

## Current design
- `ui/whisper-worker.js` — module worker, `@huggingface/transformers@3.7.5` (pinned CDN),
  `onnx-community/whisper-base.en`, `dtype:'q8'`. Messages `load` / `transcribe`; audio is
  transferred as a Float32Array buffer; progress posts back for the badge.
- `ui/stt-whisper.js` — job-id map; falls back to the in-page pipeline if the worker cannot start.
  Public API unchanged: `load, transcribe, captureOnce, vadLoop, onStatus, status, MODEL`.
- `ui/app.js` — warms the worker 1.5 s after boot when STT is whisper, answers the keypress
  immediately (`starting…`), then counts the decode out (`transcribing… 2.4s`).

## Evidence after the fix
Six probes during an 8 s decode returned in 3–25 ms, zero blocked. Warm load 3.7 s with the model
cached in the browser profile.

## Facts to remember
- Audio must be 16 kHz mono Float32 (`openTap` requests `{sampleRate:16000}`).
- `captureOnce` ends on 900 ms silence, on `maxMs` (22 s) or on `stop()` (key release).
- The English-only checkpoint rejects `language`/`task` options — do not pass them.
- Decode is ~2× realtime on this CPU; a faster wake lane would mean `whisper-tiny.en` for VAD
  segments only.
- Model files live in the browser cache, not `.cache/whisper` (that directory holds only a test wav).
