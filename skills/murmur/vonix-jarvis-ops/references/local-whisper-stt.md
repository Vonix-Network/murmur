# Local Whisper STT lane (:8820)

Jarvis expects a local STT server at `voice.sttUrl` (default
`http://127.0.0.1:8820`). `engine/voice.py` defines the whole contract:

- `GET /health` → any non-4xx **JSON object**. `_ping()` only checks that it
  parses as a dict; `voice_status()` then reads an optional `stt` key for the
  engine label.
- `POST /stt` → body is raw 16 kHz mono WAV bytes, `content-type: audio/wav`.
  Reply must be JSON with a `text` key; empty `text` is reported as
  "empty transcript" and the browser lane takes over.

Anything else — VAD, silence trimming, upload size limits — happens in the
plugin **before** the POST, so the server can stay a dumb decoder.

## Why a hand-written server

`faster-whisper` is already installed in the Hermes venv, and the plugin needs
nothing more than two routes. A FastAPI/uvicorn service would add a dependency
that is not in that venv, so the server uses `http.server.ThreadingHTTPServer`
and stdlib only. `ThreadingHTTPServer` matters: the model load is guarded by a
lock, but transcription itself must not serialise behind a single-threaded
handler while the UI polls `/health`.

## Traps

1. **Model load is several seconds.** Preload at startup or the first utterance
   is dead air. `JARVIS_STT_MODEL=base` loads in ~1s on CPU with `int8`; larger
   models need a real warm-up budget (`TimeoutStartSec`).
2. **Do not trust the declared sample rate.** Decode the WAV header, mix to
   mono, and resample to 16 kHz rather than assuming the upload is already
   correct — a stereo or 8-bit clip otherwise transcribes as noise.
3. **`base` is not accurate enough to prove correctness with.** A synthetic
   TTS clip of "the quick brown fox jumps over the lazy dog" comes back as "the
   quick round fox jump over the lazy dog" — that is model quality, not a
   wiring bug. Prove the *pipeline* with a round-trip, then judge accuracy
   separately.
4. **A health probe is not proof.** `up: true` only means `/health` answered.
   Post a real WAV to `/stt` and check the returned `text` before reporting the
   lane working.
5. **Bind loopback only.** The plugin calls it on the same host; exposing it on
   the LAN adds an unauthenticated endpoint for no benefit.

## Service unit

Runs as a **user** unit (the Hermes gateway is a user unit too, and linger is
enabled), so it starts at boot without root:

```bash
cp scripts/jarvis-stt.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now jarvis-stt.service
```

`ProtectHome=read-only` plus `ReadWritePaths=/home/pargon/.cache/huggingface`
keeps the model cache writable while the rest of the home directory stays read
only. `MemoryDenyWriteExecute=no` is required — ctranslate2 JITs.
