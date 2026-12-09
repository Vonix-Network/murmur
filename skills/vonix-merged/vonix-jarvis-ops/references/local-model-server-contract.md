# Standing up a local model server for a consumer that expects one

When a plugin or app already talks to a model server at a configured URL and that
server is absent, do not change the consumer to run in-process. Read the contract
out of the consumer's own client code and implement the smallest server that
satisfies it.

This applies to STT, TTS, embeddings, and any other "local lane" that a product
falls back from.

## Step 1 — read the contract from the client, never from a doc

The consumer's source is the specification. Find the client function and note
exactly four things:

| What | Why it matters |
|---|---|
| **URL path** | `/stt` vs `/transcribe` — a guess returns 404 forever |
| **Request body shape** | raw bytes vs multipart vs JSON with a base64 field |
| **Content-Type** | servers commonly branch on it; wrong type can 415 or misparse |
| **Response key(s)** | the consumer reads one field (`text`) and treats absence as failure |

```bash
grep -rn 'sttUrl\|ttsUrl\|/health' --include='*.py' engine/ | head
sed -n '<client fn start>,<end>p' engine/voice.py   # read it in full
```

Also read the **health probe** separately. It usually checks less than the real
call — a probe that only parses JSON as a dict means `{"ok": true}` suffices for
"up", which is why a green probe proves nothing about transcription.

## Step 2 — match the transport the consumer uses

If the client is `urllib.request` or `requests` with a short timeout, the server
must answer that shape; nothing exotic is needed. Prefer **stdlib only**
(`http.server.ThreadingHTTPServer`) when the heavy dependency (the model library)
is already installed in the target interpreter but a web framework is not.

`ThreadingHTTPServer` over `HTTPServer`: the model load is guarded by a lock, but
transcription must not serialise behind the health poll. Single-threaded handlers
make the UI show the lane as down while it is busy transcribing.

## Step 3 — preload the model, then prove it with a real payload

Load at startup so the first request is not several seconds of dead air, and fail
fast if the model cannot load. Then verify in two stages, because they prove
different things:

1. **Pipeline** — POST a real audio file and check a transcript comes back.
   Generate one with `espeak -w out.wav "<known sentence>"`, then normalise it:
   `ffmpeg -i out.wav -ar 16000 -ac 1 -sample_fmt s16 test.wav`.
2. **Accuracy** — compare the transcript to what was said. A small model will
   mishear synthetic speech ("brown" → "round"); that is model quality, not a
   wiring defect. Do not "fix" the server over it, and do not claim the lane is
   correct without stating which model produced the text.

**A `/health` 200 is not proof the lane works.** Post a payload and read the
returned text before reporting success.

## Step 4 — decode defensively

Do not trust a declared sample rate or channel count. Read the WAV header, mix to
mono, and resample to what the model expects (16 kHz for Whisper). A stereo or
8-bit clip otherwise transcribes as noise and looks like a model bug.

Guard the request path too: reject an empty body, a body under ~1 KB (silence),
and anything above a sane cap (64 MB), and return a JSON error rather than
tearing down the server on one bad clip.

## Step 5 — run it as a unit, not a background shell

A server started with `terminal(background=true)` dies with the session. Install
it as a **user** systemd unit when the product it serves is also a user unit:

```bash
cp scripts/<name>.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now <name>.service
systemctl --user is-enabled <name>.service    # must print 'enabled' for reboot survival
```

Bind **loopback only** when the consumer is on the same host — the URL is local by
contract, and a LAN bind adds an unauthenticated endpoint for no benefit.

### Hardening that actually matters for a model server

- `ProtectHome=read-only` plus `ReadWritePaths=<model cache dir>` — the cache must
  stay writable while the rest of home stays read-only.
- `MemoryDenyWriteExecute=no` — inference runtimes (ctranslate2, some GGML builds)
  JIT and will fail under the default.
- `TimeoutStartSec` generous enough for a cold model load on a slow disk.

## Pitfalls

- **Stop the ad-hoc instance before enabling the unit**, or the unit fails to bind
  and `is-active` reads `failed` while your hand-started copy silently serves the
  port. Resolve the listener PID from the socket table and stop that, not the shell.
- **A health probe cached for a few seconds** in the consumer means a lane can read
  `down` for a moment after the server is up. Re-probe rather than concluding the
  fix failed.
- **Do not edit the consumer to "just call the library directly".** The configured
  URL is the seam that lets the server move hosts later; collapsing it to an
  in-process call loses the fallback the product is built around.
